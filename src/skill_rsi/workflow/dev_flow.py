"""L5 Development-split loop commands (`dev`, `diagnose`, `evolve`, `freeze`)."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import sys
from pathlib import Path
from typing import Any, Callable

from skill_rsi.evaluation.diagnosis import build_dev_diagnosis_payload, render_dev_diagnosis
from skill_rsi.evaluation.gate import evaluate_six_rule_gate
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.strategies.cli_plugins import ExternalOptimizerPlugin
from skill_rsi.workflow.state import verify_holdout_lock

from skill_rsi.core.defaults import DEFAULT_API_BASE, DEFAULT_META_MODEL, DEFAULT_SUBJECT_MODEL
from skill_rsi.evaluation.judge import judge_holdout_pair
from skill_rsi.evaluation.static_gate import has_frontmatter_changed, measure_skill_text
from skill_rsi.evaluation.static_gate import main as static_gate_cli_main
from skill_rsi.execution.suite_runner import (
    find_best_local_job,
    job_name,
    local_skill_runs_dir,
    meta_secrets_source_cmd,
    run_single_suite,
    runner_execution_eval_fn,
    skill_runs_rel,
)
from skill_rsi.runtime.agents import resolve_harbor_agent_invocation
from skill_rsi.runtime.config import resolve_skill_goal
from skill_rsi.strategies.diagnosis_rewriter import DiagnosisGuidedRewriter
from skill_rsi.strategies.gepa import call_reflector_llm, run_gepa_evolution
from skill_rsi.workflow.admin_flow import load_json, load_pack_from_args, resolve_rev_arg, run_preflight_local


def cmd_freeze(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    rev = resolve_rev_arg(args, required=True)
    lock_ok, lock_msg = verify_holdout_lock(pack, args.skill)
    if not lock_ok:
        print(f"ERROR: {lock_msg}", file=sys.stderr)
        return 1

    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    cand_dir = pack.resolve_candidate_dir(args.skill, rev)
    goal = resolve_skill_goal(pack, args.skill)
    manifest_p = pack.datasets_dir / args.skill / "manifest.json"
    anchor_args: list[str] = []
    if manifest_p.is_file():
        for a in json.loads(manifest_p.read_text(encoding="utf-8-sig")).get("required_anchors") or []:
            anchor_args.extend(["--anchor", str(a)])
    argv = [str(cand_dir), "--baseline", str(orig_dir), "--goal-mode", goal.goal_mode, *anchor_args]
    if goal.max_chars_budget is not None:
        argv.extend(["--max-chars-budget", str(goal.max_chars_budget)])
    rc = static_gate_cli_main(argv)
    if rc != 0:
        print("ERROR: 静态门未通过，禁止冻结。", file=sys.stderr)
        return rc
    if (cand_dir / "scripts").exists():
        print("ERROR: 候选目录包含 scripts/，禁止冻结。", file=sys.stderr)
        return 1

    if not getattr(args, "allow_unverified", False):
        runs_dir = local_skill_runs_dir(pack, args.skill)
        dev_gate_p = runs_dir / f"dev-gate-{cand_dir.name}.json"
        if not dev_gate_p.is_file():
            print(
                f"ERROR: 缺少开发集 3x 复核结果 {dev_gate_p}，禁止冻结（请先运行 `dev verify` 或显式传 --allow-unverified）。",
                file=sys.stderr,
            )
            return 1
        dev_gate_doc = load_json(dev_gate_p)
        verdict_code = ((dev_gate_doc.get("gate") or {}).get("verdict_code")) or ""
        if verdict_code != "adopt":
            print(
                f"ERROR: 开发集门禁判定为 {verdict_code!r}（非 'adopt'），硬阻断冻结（见 {dev_gate_p}）。",
                file=sys.stderr,
            )
            return 1
        dev_judge_p = runs_dir / f"dev-judge-{cand_dir.name}.json"
        if dev_judge_p.is_file():
            dev_judge_doc = load_json(dev_judge_p)
            regs = list(dev_judge_doc.get("reproducible_regressions") or [])
            if regs:
                print(
                    f"ERROR: 冻结前匿名产物对照发现可复现退化任务 {regs}，硬阻断冻结（见 {dev_judge_p}）。",
                    file=sys.stderr,
                )
                return 1

    dst = pack.releases_dir / args.skill / args.version
    if dst.exists():
        if not args.force:
            print(f"ERROR: 冻结目录已存在 ({dst})，如需覆盖请显式传 --force。", file=sys.stderr)
            return 1
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(cand_dir, dst)
    changelog_in_rel = dst / "CHANGELOG.md"
    if changelog_in_rel.is_file() and not (orig_dir / "CHANGELOG.md").is_file():
        changelog_in_rel.unlink()
    print(f"[FREEZE] pack={pack.name} revision={cand_dir.name} 已锁定冻结版本: {dst}")
    return 0


def cmd_dev(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    run_suite_fn: Callable[..., Path] = run_single_suite,
) -> int:
    pack = load_pack_from_args(args)
    skill = args.skill

    if args.dev_action == "baseline":
        rc = run_preflight_local(pack, skill)
        if rc != 0:
            return rc
        tag = f"{args.attempts}x" if args.attempts > 1 else ""
        exec_sum_p = run_suite_fn(
            pack, skill, split="dev", track="execution", arm="original", attempts=args.attempts, tag=tag, sync_first=True
        )
        trig_sum_p = None
        if not args.skip_trigger:
            trig_sum_p = run_suite_fn(
                pack, skill, split="dev", track="trigger", arm="original", attempts=args.attempts, tag=tag, sync_first=False
            )

        manifest_p = pack.datasets_dir / skill / "manifest.json"
        is_knowledge = False
        if manifest_p.is_file():
            is_knowledge = str(load_json(manifest_p).get("skill_type") or "") == "knowledge"
        no_skill_sum = None
        if args.include_no_skill or is_knowledge:
            ns_p = run_suite_fn(
                pack, skill, split="dev", track="execution", arm="no-skill", attempts=args.attempts, tag=tag, sync_first=False
            )
            no_skill_sum = load_json(ns_p)

        exec_sum = load_json(exec_sum_p)
        goal = resolve_skill_goal(pack, skill)
        orig_dir = pack.resolve_upstream_skill_dir(skill)
        base_chars = int(measure_skill_text(orig_dir)["total_chars"])
        runs_dir = local_skill_runs_dir(pack, skill)
        diag_payload = build_dev_diagnosis_payload(
            pack=pack.name,
            skill=skill,
            revision="original",
            cand_summary=exec_sum,
            no_skill_summary=no_skill_sum,
            trig_summary=load_json(trig_sum_p) if trig_sum_p else None,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
            cand_chars=base_chars,
            base_chars=base_chars,
            is_baseline_run=True,
        )
        diag_out = runs_dir / "diagnosis-original.json"
        diag_out.parent.mkdir(parents=True, exist_ok=True)
        diag_out.write_text(json.dumps(diag_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print()
        print(render_dev_diagnosis(exec_sum, base_summary=no_skill_sum, label="original", base_label="no-skill"))
        print(f"[DIAGNOSIS] {diag_out} (hint={diag_payload['routing_hint']})")
        return 0

    if args.dev_action == "check":
        rev = resolve_rev_arg(args, required=True)
        rc = run_preflight_local(pack, skill, rev)
        if rc != 0:
            return rc
        tag = f"{args.attempts}x" if args.attempts > 1 else ""
        orig_dir = pack.resolve_upstream_skill_dir(skill)
        cand_dir = pack.resolve_candidate_dir(skill, rev)
        cand_sum_p = run_suite_fn(
            pack, skill, split="dev", track="execution", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=True
        )
        cand_trig_p = None
        fm_changed = has_frontmatter_changed(orig_dir, cand_dir)
        should_run_trigger = (not args.skip_trigger) and (bool(getattr(args, "with_trigger", False)) or fm_changed)
        if should_run_trigger:
            cand_trig_p = run_suite_fn(
                pack, skill, split="dev", track="trigger", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=False
            )
        elif not args.skip_trigger:
            print("[SCHEDULE] frontmatter 未变更，跳过 dev/trigger（如需强制触发评测请传 --with-trigger）")
        runs_dir = local_skill_runs_dir(pack, skill)
        same_attempts = job_name("dev", "execution", "original", tag)
        base_sum_p = find_best_local_job(
            runs_dir,
            list(dict.fromkeys([same_attempts, "dev-execution-original", "dev-execution-original-1x", "dev-execution-original-3x"])),
        )
        base_sum = load_json(base_sum_p) if base_sum_p else None
        if base_sum_p is not None:
            note = "" if base_sum_p.parent.name == same_attempts else "（attempts 与本次不同，对比仅供参考）"
            print(f"[BASELINE] 对比原版运行：{base_sum_p.parent.name}{note}")
        cand_sum = load_json(cand_sum_p)
        goal = resolve_skill_goal(pack, skill)
        base_chars = int(measure_skill_text(orig_dir)["total_chars"])
        cand_chars = int(measure_skill_text(cand_dir)["total_chars"])
        diag_payload = build_dev_diagnosis_payload(
            pack=pack.name,
            skill=skill,
            revision=rev,
            cand_summary=cand_sum,
            base_summary=base_sum,
            trig_summary=load_json(cand_trig_p) if cand_trig_p else None,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
            cand_chars=cand_chars,
            base_chars=base_chars,
        )
        diag_out = runs_dir / f"diagnosis-{rev}.json"
        diag_out.parent.mkdir(parents=True, exist_ok=True)
        diag_out.write_text(json.dumps(diag_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print()
        print(render_dev_diagnosis(cand_sum, base_summary=base_sum, label=rev, base_label="original"))
        print(f"[DIAGNOSIS] {diag_out} (hint={diag_payload['routing_hint']})")
        return 0

    if args.dev_action == "verify":
        rev = resolve_rev_arg(args, required=True)
        rc = run_preflight_local(pack, skill, rev)
        if rc != 0:
            return rc

        orig_dir = pack.resolve_upstream_skill_dir(skill)
        cand_dir = pack.resolve_candidate_dir(skill, rev)
        goal = resolve_skill_goal(pack, skill)
        base_chars = int(measure_skill_text(orig_dir)["total_chars"])
        cand_chars = int(measure_skill_text(cand_dir)["total_chars"])

        runs_dir = local_skill_runs_dir(pack, skill)
        tag = f"{args.attempts}x"
        orig_exec_p = runs_dir / job_name("dev", "execution", "original", tag) / "summary.json"
        orig_trig_p = runs_dir / job_name("dev", "trigger", "original", tag) / "summary.json"

        synced = False
        if args.rerun_original or not orig_exec_p.is_file():
            orig_exec_p = run_suite_fn(
                pack, skill, split="dev", track="execution", arm="original", attempts=args.attempts, tag=tag, sync_first=True
            )
            synced = True
        if args.rerun_original or not orig_trig_p.is_file():
            orig_trig_p = run_suite_fn(
                pack, skill, split="dev", track="trigger", arm="original", attempts=args.attempts, tag=tag, sync_first=not synced
            )
            synced = True

        cand_exec_p = run_suite_fn(
            pack, skill, split="dev", track="execution", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=not synced
        )
        cand_trig_p = run_suite_fn(
            pack, skill, split="dev", track="trigger", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=False
        )

        orig_exec = load_json(orig_exec_p)
        cand_exec = load_json(cand_exec_p)
        orig_trig = load_json(orig_trig_p)
        cand_trig = load_json(cand_trig_p)
        gate = evaluate_six_rule_gate(
            cand_exec,
            orig_exec,
            cand_chars,
            base_chars,
            cand_trig,
            orig_trig,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
        )
        gate_out = runs_dir / f"dev-gate-{rev}.json"
        payload = {"skill": skill, "revision": rev, "attempts": args.attempts, "gate": gate}
        gate_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        diag_payload = build_dev_diagnosis_payload(
            pack=pack.name,
            skill=skill,
            revision=rev,
            cand_summary=cand_exec,
            base_summary=orig_exec,
            trig_summary=cand_trig,
            gate=gate,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
            cand_chars=cand_chars,
            base_chars=base_chars,
        )
        # verify 的诊断带 attempts 后缀，不覆盖 dev check 写的 diagnosis-<rev>.json
        diag_out = runs_dir / f"diagnosis-{rev}-{tag}.json"
        diag_out.write_text(json.dumps(diag_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print()
        print(render_dev_diagnosis(cand_exec, base_summary=orig_exec, label=rev, base_label="original"))
        print(f"[DIAGNOSIS] {diag_out} (hint={diag_payload['routing_hint']})")
        print(f"\n[DEV_GATE] {rev}: {gate['verdict']} ({gate['verdict_code']}) [mode={gate['goal_mode']}] -> {gate_out}")
        for w in gate.get("warnings") or []:
            print(f"  [WARN] {w}")
        for r in gate["reasons_reject"]:
            print(f"  [REJECT] {r}")
        for r in gate["reasons_insufficient"]:
            print(f"  [INSUFFICIENT] {r}")

        judge_ok = True
        manifest_p = pack.datasets_dir / skill / "manifest.json"
        key_tasks: list[str] = []
        if manifest_p.is_file():
            try:
                key_tasks = [str(t) for t in (load_json(manifest_p).get("key_review_tasks") or []) if str(t).strip()]
            except Exception:
                key_tasks = []
        if key_tasks and not getattr(args, "skip_dev_judge", False):
            meta_base = os.environ.get(pack.meta_llm.api_base_env, "").strip() or pack.meta_llm.default_api_base
            meta_key = os.environ.get(pack.meta_llm.api_key_env, "").strip() or os.environ.get("OPENAI_API_KEY", "").strip()
            jmodel = str(getattr(args, "judge_model", "") or "") or pack.meta_llm.judge_model
            dev_judge_out = runs_dir / f"dev-judge-{rev}.json"
            dev_judge: dict[str, Any] | None = None
            if meta_key:
                price_book = load_json(pack.host.price_file) if pack.host.price_file.is_file() else None
                dev_judge = judge_holdout_pair(
                    orig_summary_path=orig_exec_p,
                    rel_summary_path=cand_exec_p,
                    suite_dir=pack.datasets_dir / skill / "dev" / "execution",
                    model=jmodel,
                    base_url=meta_base,
                    api_key=meta_key,
                    max_attempts=args.attempts,
                    price_book=price_book,
                    tasks=key_tasks,
                )
                dev_judge_out.write_text(json.dumps(dev_judge, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            elif pack.host.resolved_backend() == "wsl":
                ex = executor_factory(pack.host)
                r_root = ex.remote_root
                r_runs = f"{r_root}/{skill_runs_rel(pack, skill)}"
                r_orig = f"{r_runs}/{orig_exec_p.parent.name}/summary.json"
                r_cand = f"{r_runs}/{cand_exec_p.parent.name}/summary.json"
                r_suite = f"{r_root}/packs/{pack.name}/datasets/{skill}/dev/execution"
                r_out = f"{r_runs}/dev-judge-{rev}.json"
                cmd_parts = [
                    f"{pack.host.venv_dir}/bin/python",
                    "-m",
                    "skill_rsi.evaluation.judge",
                    "--holdout-exec-orig",
                    r_orig,
                    "--holdout-exec-rel",
                    r_cand,
                    "--suite-dir",
                    r_suite,
                    "--model",
                    jmodel,
                    "--max-attempts",
                    str(args.attempts),
                    "--price-file",
                    f"{r_root}/configs/model-prices.json",
                    "--api-base-env",
                    pack.meta_llm.api_base_env,
                    "--api-key-env",
                    pack.meta_llm.api_key_env,
                    "--default-api-base",
                    pack.meta_llm.default_api_base,
                    "--tasks",
                    ",".join(key_tasks),
                    "--out",
                    r_out,
                ]
                ex.run_bash(f"{meta_secrets_source_cmd(pack)}PYTHONPATH={r_root} {shlex.join(cmd_parts)}")
                ex.pull_file(r_out, dev_judge_out)
                dev_judge = load_json(dev_judge_out)
            else:
                print(f"[DEV_JUDGE] 跳过关键产物匿名对照（缺少环境变量 {pack.meta_llm.api_key_env}）")

            if dev_judge is not None:
                regs = [str(r) for r in (dev_judge.get("reproducible_regressions") or [])]
                print(
                    f"[DEV_JUDGE] {rev}: pairs={dev_judge['total_pairs']} score={dev_judge['quality_score']} "
                    f"regressions={regs} -> {dev_judge_out}"
                )
                reg_reasons: dict[str, list[str]] = {}
                for pair in dev_judge.get("pairs") or []:
                    if not isinstance(pair, dict) or pair.get("winner") != "original":
                        continue
                    tname = str(pair.get("task") or "")
                    rtxt = str(pair.get("reason") or "").strip()
                    if tname in regs and rtxt:
                        reg_reasons.setdefault(tname, [])
                        if len(reg_reasons[tname]) < 3:
                            reg_reasons[tname].append(rtxt[:200])
                diag_payload["dev_judge"] = {
                    "quality_score": dev_judge.get("quality_score"),
                    "reproducible_regressions": regs,
                    "regression_reasons": reg_reasons,
                }
                if regs:
                    diag_payload["routing_hint"] = "linear_fix"
                    judge_ok = False
                diag_out.write_text(json.dumps(diag_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        return 0 if (gate["verdict_code"] == "adopt" and judge_ok) else 1

    if args.dev_action == "optimize":
        rev = resolve_rev_arg(args, required=True)
        orig_dir = pack.resolve_upstream_skill_dir(skill)
        out_cand_dir = pack.candidates_dir / skill / rev
        runs_dir = local_skill_runs_dir(pack, skill)
        seed_rev = str(getattr(args, "seed_revision", "") or "").strip()
        seed_dir = pack.resolve_candidate_dir(skill, seed_rev) if seed_rev else None
        diag_arg = str(getattr(args, "diagnosis", "") or "").strip()
        if diag_arg:
            diag_p = Path(diag_arg) if Path(diag_arg).is_file() else (runs_dir / diag_arg)
        else:
            cand_diag = runs_dir / f"diagnosis-{seed_rev or rev}.json"
            diag_p = cand_diag if cand_diag.is_file() else None

        manifest_p = pack.datasets_dir / skill / "manifest.json"
        anchors = list(load_json(manifest_p).get("required_anchors") or []) if manifest_p.is_file() else []
        goal = resolve_skill_goal(pack, skill)

        plugin_cmd = str(getattr(args, "plugin_cmd", "") or "").strip()
        if plugin_cmd:
            plugin = ExternalOptimizerPlugin(plugin_cmd)
            res = plugin.optimize(
                skill=skill,
                orig_dir=orig_dir,
                out_cand_dir=out_cand_dir,
                revision=rev,
                diagnosis_path=diag_p,
                seed_cand_dir=seed_dir,
                extra={
                    "required_anchors": anchors,
                    "goal_mode": goal.goal_mode,
                    "max_chars_budget": goal.max_chars_budget,
                },
            )
            print(f"[DEV_OPTIMIZE] strategy={res.strategy_name} candidate={res.candidate_dir}")
            return 0
        print(
            "内置 L4 改写默认采用 `skill-rsi iterate`、`skill-rsi evolve` 或传入 `--plugin-cmd` 调用外部改写器。"
        )
        return 0

    raise ValueError(f"未知 dev 子命令: {args.dev_action}")


def cmd_diagnose(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    runs_dir = local_skill_runs_dir(pack, args.skill)
    job_p = runs_dir / args.job / "summary.json"
    if not job_p.is_file():
        raise FileNotFoundError(f"未找到诊断目标 summary.json: {job_p}")
    base_sum = None
    if args.baseline_job:
        bp = runs_dir / args.baseline_job / "summary.json"
        if not bp.is_file():
            raise FileNotFoundError(f"未找到基线 summary.json: {bp}")
        base_sum = load_json(bp)
    print(render_dev_diagnosis(load_json(job_p), base_summary=base_sum, label=args.job, base_label=args.baseline_job or "original"))
    return 0


def cmd_evolve(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> int:
    pack = load_pack_from_args(args)
    pack.resolve_upstream_skill_dir(args.skill)
    seed_rev = str(getattr(args, "seed_revision", "") or getattr(args, "seed_candidate", "") or "").strip()
    seed_cand_name = ""
    if seed_rev:
        seed_cand_local = pack.resolve_candidate_dir(args.skill, seed_rev)
        seed_cand_name = seed_cand_local.name
        if seed_cand_name == args.run_id:
            raise ValueError(f"--run-id ({args.run_id}) 不能与输入种子候选名 ({seed_cand_name}) 相同")

    ex = executor_factory(pack.host)
    sync_fn(ex, pack, skill=args.skill, include_holdout=False)

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    r_runs_base = f"{r_root}/{skill_runs_rel(pack, args.skill)}"
    r_work = f"{r_runs_base}/evolve-{args.run_id}"
    r_out_cand = f"{r_pack}/candidates/{args.skill}/{args.run_id}"

    inv = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    reflect_model = args.reflect_model or pack.meta_llm.reflect_model
    meta_api_base_env = args.meta_api_base_env or pack.meta_llm.api_base_env
    meta_api_key_env = args.meta_api_key_env or pack.meta_llm.api_key_env
    meta_default_base = args.meta_default_api_base or pack.meta_llm.default_api_base

    cmd_parts = [
        f"{pack.host.venv_dir}/bin/python",
        "-m",
        "skill_rsi.workflow.orchestrator",
        "--remote-evolve",
        "--runners-root",
        f"{r_root}/runners",
        "--skill",
        args.skill,
        "--orig-dir",
        f"{r_pack}/upstream-skills/{args.skill}",
        "--dev-exec-suite",
        f"{r_pack}/datasets/{args.skill}/dev/execution",
        "--manifest",
        f"{r_pack}/datasets/{args.skill}/manifest.json",
        "--work-dir",
        r_work,
        "--out-cand-dir",
        r_out_cand,
        "--run-id",
        args.run_id,
        "--reflect-model",
        reflect_model,
        "--meta-api-base-env",
        meta_api_base_env,
        "--meta-api-key-env",
        meta_api_key_env,
        "--meta-default-api-base",
        meta_default_base,
        "--max-rounds",
        str(args.max_rounds),
        "--minibatch-size",
        str(args.minibatch_size),
        "--concurrent",
        str(args.concurrent),
        "--base-image",
        pack.base_image,
        "--container-ro-root",
        pack.container_readonly_root,
        "--preserve-ro-subdirs",
        ",".join(pack.preserve_readonly_subdirs),
        "--agent-spec",
        inv["agent_spec"],
        "--eval-model",
        inv["model"],
        "--api-base-env",
        inv["api_base_env"],
        "--api-key-env",
        inv["api_key_env"],
        "--default-api-base",
        str(inv.get("default_api_base") or pack.target.default_api_base or ""),
        "--secrets-file",
        pack.host.secrets_env_file,
        "--venv-dir",
        pack.host.venv_dir,
        "--price-file",
        f"{r_root}/configs/model-prices.json",
        "--container-uid",
        str(pack.host.container_uid),
    ]
    if args.no_lock_frontmatter:
        cmd_parts.append("--no-lock-frontmatter")
    for ak in inv["ak_flags"]:
        cmd_parts.extend(["--ak", ak])
    if seed_cand_name:
        cmd_parts.extend(["--seed-cand-dir", f"{r_pack}/candidates/{args.skill}/{seed_cand_name}"])
    if args.reuse_seed_job:
        cmd_parts.extend(["--seed-summary", f"{r_runs_base}/{args.reuse_seed_job}/summary.json"])
    diag_arg = str(getattr(args, "diagnosis", "") or "").strip()
    if diag_arg:
        local_diag = Path(diag_arg)
        if not local_diag.is_file():
            local_diag = local_skill_runs_dir(pack, args.skill) / local_diag.name
        if local_diag.is_file():
            ex.push_trees([(local_diag, f"{skill_runs_rel(pack, args.skill)}/{local_diag.name}")])
        cmd_parts.extend(["--diagnosis", f"{r_runs_base}/{Path(diag_arg).name}" if not diag_arg.startswith("/") else diag_arg])

    secrets_src = meta_secrets_source_cmd(pack)
    if getattr(args, "tasks", ""):
        cmd_parts.extend(["--tasks", args.tasks])
    ex.run_bash(f"{secrets_src}PYTHONPATH={r_root} {shlex.join(cmd_parts)}")

    local_cand = pack.candidates_dir / args.skill / args.run_id
    local_work = local_skill_runs_dir(pack, args.skill) / f"evolve-{args.run_id}"
    ex.pull_dir(r_out_cand, local_cand)
    ex.pull_file(f"{r_work}/evolution_trace.json", local_work / "evolution_trace.json")
    ex.pull_file(f"{r_work}/winner.SKILL.md.diff", local_work / "winner.SKILL.md.diff")
    print(f"[EVOLVE_PULLED] 已拉回 GEPA 胜出候选至 {local_cand}，演化记录至 {local_work}")
    return 0


def remote_evolve_entry(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Remote L5 GEPA host entry.")
    parser.add_argument("--remote-evolve", action="store_true")
    parser.add_argument("--runners-root", type=Path, required=True)
    parser.add_argument("--skill", required=True)
    parser.add_argument("--orig-dir", type=Path, required=True)
    parser.add_argument("--seed-cand-dir", type=Path, default=None)
    parser.add_argument("--dev-exec-suite", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--out-cand-dir", type=Path, required=True)
    parser.add_argument("--run-id", default="v1-gepa")
    parser.add_argument("--reflect-model", default=DEFAULT_META_MODEL)
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--minibatch-size", type=int, default=2)
    parser.add_argument("--max-edits", type=int, default=3)
    parser.add_argument("--concurrent", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--seed-summary", type=Path, default=None)
    parser.add_argument("--diagnosis", type=Path, default=None)
    parser.add_argument("--no-lock-frontmatter", action="store_true")
    parser.add_argument("--meta-api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--meta-api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--meta-default-api-base", default=DEFAULT_API_BASE)
    parser.add_argument("--base-image", default="skill-harness/base-agent:latest")
    parser.add_argument("--container-ro-root", default="")
    parser.add_argument("--preserve-ro-subdirs", default="")
    parser.add_argument("--agent-spec", default="preinstalled_opencode:PreinstalledOpenCode")
    parser.add_argument("--eval-model", default=DEFAULT_SUBJECT_MODEL)
    parser.add_argument("--ak", action="append", default=[])
    parser.add_argument("--api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--default-api-base", default=DEFAULT_API_BASE)
    parser.add_argument("--secrets-file", default="")
    parser.add_argument("--venv-dir", default="/srv/pilot/venv")
    parser.add_argument("--price-file", default="/srv/pilot/configs/model-prices.json")
    parser.add_argument("--container-uid", type=int, default=1000)
    args = parser.parse_args(argv)

    base_url = (
        os.environ.get(args.meta_api_base_env)
        or os.environ.get("OPENAI_BASE_URL")
        or args.meta_default_api_base
    )
    api_key = (
        os.environ.get(args.meta_api_key_env)
        or os.environ.get("OPENAI_API_KEY")
        or ""
    )
    if not base_url or not api_key:
        print(f"错误：缺少反思模型 {args.meta_api_base_env} / {args.meta_api_key_env} 环境变量。", file=sys.stderr)
        return 2

    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    anchors = list(manifest.get("required_anchors") or [])
    run_gepa_evolution(
        skill_name=args.skill,
        orig_dir=args.orig_dir,
        seed_cand_dir=args.seed_cand_dir,
        dev_exec_suite=args.dev_exec_suite,
        required_anchors=anchors,
        work_dir=args.work_dir,
        out_cand_dir=args.out_cand_dir,
        run_id=args.run_id,
        reflect_model=args.reflect_model,
        base_url=base_url,
        api_key=api_key,
        max_rounds=args.max_rounds,
        minibatch_size=args.minibatch_size,
        max_edits=args.max_edits,
        concurrent=args.concurrent,
        seed=args.seed,
        seed_summary_path=args.seed_summary,
        diagnosis_path=args.diagnosis,
        lock_frontmatter=not args.no_lock_frontmatter,
        eval_kwargs={
            "runners_root": args.runners_root,
            "base_image": args.base_image,
            "container_ro_root": args.container_ro_root,
            "preserve_ro_subdirs": args.preserve_ro_subdirs,
            "agent_spec": args.agent_spec,
            "model_name": args.eval_model,
            "agent_aks": args.ak,
            "api_base_env": args.api_base_env,
            "api_key_env": args.api_key_env,
            "default_api_base": args.default_api_base,
            "secrets_file": args.secrets_file,
            "venv_dir": args.venv_dir,
            "price_file": args.price_file,
            "container_uid": args.container_uid,
        },
        eval_fn=runner_execution_eval_fn,
        reflect_fn=call_reflector_llm,
    )
    return 0


def remote_rewrite_entry(argv: list[str] | None = None) -> int:
    """Remote L5 entry for DiagnosisGuidedRewriter running inside execution host (e.g., WSL2)."""
    parser = argparse.ArgumentParser(description="Remote L5 DiagnosisGuidedRewriter host entry.")
    parser.add_argument("--remote-rewrite", action="store_true")
    parser.add_argument("--skill", required=True)
    parser.add_argument("--orig-dir", type=Path, required=True)
    parser.add_argument("--seed-cand-dir", type=Path, default=None)
    parser.add_argument("--diagnosis", type=Path, required=True)
    parser.add_argument("--dev-judge", type=Path, default=None)
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--out-cand-dir", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--reflect-model", default=DEFAULT_META_MODEL)
    parser.add_argument("--meta-api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--meta-api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--meta-default-api-base", default=DEFAULT_API_BASE)
    parser.add_argument("--no-lock-frontmatter", action="store_true")
    parser.add_argument("--goal-mode", default="prune")
    parser.add_argument("--max-chars-budget", type=int, default=None)
    args = parser.parse_args(argv)

    base_url = (
        os.environ.get(args.meta_api_base_env)
        or os.environ.get("OPENAI_BASE_URL")
        or args.meta_default_api_base
    )
    api_key = (
        os.environ.get(args.meta_api_key_env)
        or os.environ.get("OPENAI_API_KEY")
        or ""
    )
    if not base_url or not api_key:
        print(f"错误：缺少反思模型 {args.meta_api_base_env} / {args.meta_api_key_env} 环境变量。", file=sys.stderr)
        return 2

    anchors: list[str] = []
    if args.manifest is not None and args.manifest.is_file():
        manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
        anchors = [str(a) for a in (manifest.get("required_anchors") or [])]

    rewriter = DiagnosisGuidedRewriter(
        reflect_model=args.reflect_model,
        base_url=base_url,
        api_key=api_key,
        lock_frontmatter=not args.no_lock_frontmatter,
    )
    rewriter.optimize(
        skill=args.skill,
        orig_dir=args.orig_dir,
        out_cand_dir=args.out_cand_dir,
        revision=args.revision,
        diagnosis_path=args.diagnosis,
        seed_cand_dir=args.seed_cand_dir,
        extra={
            "required_anchors": anchors,
            "goal_mode": args.goal_mode,
            "max_chars_budget": args.max_chars_budget,
            "lock_frontmatter": not args.no_lock_frontmatter,
            "dev_judge_path": args.dev_judge,
        },
    )
    return 0
