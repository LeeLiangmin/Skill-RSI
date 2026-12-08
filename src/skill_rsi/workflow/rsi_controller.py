"""L5 Controlled Recursive Self-Improvement (`skill-rsi dev iterate`) loop controller."""

from __future__ import annotations

import argparse
import os
import shlex
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_rsi.core.errors import ExecutionEnvironmentError
from skill_rsi.core.layout import SUMMARY_FILE, attempts_tag, skill_layout
from skill_rsi.evaluation.static_gate import evaluate_static_gate
from skill_rsi.execution.suite_runner import (
    job_name,
    meta_secrets_source_cmd,
    run_single_suite,
    runner_execution_eval_fn,
)
from skill_rsi.runtime.agents import resolve_harbor_agent_invocation
from skill_rsi.runtime.assets import get_default_price_file, get_runners_dir
from skill_rsi.runtime.config import PackConfig, resolve_skill_goal
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.strategies.cli_plugins import ExternalOptimizerPlugin
from skill_rsi.strategies.diagnosis_rewriter import DiagnosisGuidedRewriter
from skill_rsi.strategies.gepa import GepaSkillOptimizer
from skill_rsi.workflow.admin_flow import load_json
from skill_rsi.workflow.dev_flow import cmd_dev, cmd_evolve
from skill_rsi.workflow.ledger import append_ledger_entry, generate_run_id, ledger_path, load_latest_checkpoint
from skill_rsi.workflow.state import load_skill_state, verify_holdout_lock


@dataclass
class IterateConfig:
    """Budget, early-stopping, and strategy configuration for `skill-rsi dev iterate`."""

    max_rounds: int = 4
    max_tokens: int | None = None
    max_cost_usd: float | None = None
    patience: int = 2
    auto_verify: bool = False
    plugin_cmd: str = ""
    seed_revision: str = ""
    resume_run_id: str = ""
    revision_prefix: str = "v1-rc"
    lock_frontmatter: bool = True
    reflect_model: str = ""
    attempts: int = 1


@dataclass
class IterateOutcome:
    """Final outcome summary returned by `run_rsi_iterate`."""

    run_id: str
    status: str  # converged | stopped_early | budget_exhausted
    exit_reason: str
    rounds_executed: int
    best_revision: str
    best_diagnosis_path: Path | None
    total_tokens_used: int
    total_cost_usd: float
    ledger_file: Path


def _extract_diag_usage(diag_doc: dict[str, Any], runs_dir: Path, rev: str, attempts: int = 1) -> tuple[int, float]:
    """Estimate physical tokens & optional USD cost consumed by evaluating `rev`."""
    sum_p = runs_dir / job_name("dev", "execution", rev, attempts_tag(attempts)) / SUMMARY_FILE
    if sum_p.is_file():
        sdoc = load_json(sum_p)
        tok = int(sdoc.get("total_physical_tokens") or 0)
        if tok <= 0:
            avg_t = float(sdoc.get("avg_physical_tokens") or 0.0)
            trials = int(sdoc.get("total_trials") or 0)
            tok = round(avg_t * trials)
        cost = float(sdoc.get("total_cost_usd") or 0.0)
        return tok, cost
    tokens_blk = diag_doc.get("tokens") or {}
    cand_tot = int(tokens_blk.get("cand_total_physical_tokens") or 0)
    return cand_tot, 0.0


def _ensure_dev_diagnosis_doc(diag_path: Path) -> dict[str, Any]:
    if not diag_path.is_file():
        raise FileNotFoundError(f"未找到开发集诊断文件: {diag_path}")
    doc = load_json(diag_path)
    if doc.get("split") != "dev":
        raise PermissionError(f"安全拦截：iterate 控制器仅允许读取 split='dev' 诊断，实际为 {doc.get('split')!r}")
    return doc


def _default_baseline_fn(
    pack: PackConfig,
    skill: str,
    attempts: int,
    run_suite_fn: Callable[..., Path],
) -> Path:
    import argparse

    args = argparse.Namespace(
        workspace=str(pack.pack_toml_path),
        pack=str(pack.pack_toml_path),
        host_config="",
        agent="",
        model="",
        api_base="",
        secrets_file="",
        dev_action="baseline",
        skill=skill,
        attempts=attempts,
        include_no_skill=False,
        skip_trigger=False,
    )
    rc = cmd_dev(args, run_suite_fn=run_suite_fn)
    if rc != 0:
        raise RuntimeError(f"dev baseline 运行失败 (rc={rc})")
    return skill_layout(pack, skill).diagnosis_file("original")


def _default_check_fn(
    pack: PackConfig,
    skill: str,
    revision: str,
    attempts: int,
    run_suite_fn: Callable[..., Path],
) -> Path:
    import argparse

    args = argparse.Namespace(
        workspace=str(pack.pack_toml_path),
        pack=str(pack.pack_toml_path),
        host_config="",
        agent="",
        model="",
        api_base="",
        secrets_file="",
        dev_action="check",
        skill=skill,
        revision=revision,
        attempts=attempts,
        skip_trigger=False,
        with_trigger=False,
    )
    rc = cmd_dev(args, run_suite_fn=run_suite_fn)
    if rc != 0:
        raise RuntimeError(f"dev check 运行失败 (revision={revision}, rc={rc})")
    return skill_layout(pack, skill).diagnosis_file(revision)


def _default_verify_fn(
    pack: PackConfig,
    skill: str,
    revision: str,
    run_suite_fn: Callable[..., Path],
) -> int:
    import argparse

    args = argparse.Namespace(
        workspace=str(pack.pack_toml_path),
        pack=str(pack.pack_toml_path),
        host_config="",
        agent="",
        model="",
        api_base="",
        secrets_file="",
        dev_action="verify",
        skill=skill,
        revision=revision,
        attempts=3,
        rerun_original=False,
        skip_dev_judge=False,
        judge_model="",
    )
    return cmd_dev(args, run_suite_fn=run_suite_fn)


def _next_available_revision(cands_dir: Path, prefix: str, start_idx: int) -> str:
    idx = max(1, start_idx)
    while (cands_dir / f"{prefix}{idx}").exists():
        idx += 1
    return f"{prefix}{idx}"


def _run_remote_rewrite_wsl(
    *,
    pack: PackConfig,
    skill: str,
    rev: str,
    out_cand_dir: Path,
    current_diag_path: Path,
    dev_judge_path: Path | None,
    seed_dir: Path | None,
    reflect_model: str,
    goal_mode: str,
    max_chars_budget: int | None,
    lock_frontmatter: bool,
    executor_factory: Callable[..., Any],
    sync_fn: Callable[..., int],
) -> None:
    """Run DiagnosisGuidedRewriter inside WSL so meta-LLM secrets stay isolated in WSL."""
    ex = executor_factory(pack.host)
    sync_fn(ex, pack, skill=skill, include_holdout=False)

    lay = skill_layout(pack, skill)
    r_root = ex.remote_root
    diag_rel = f"{lay.remote_runs_rel}/{current_diag_path.name}"
    push_items: list[tuple[Path, str]] = [(current_diag_path, diag_rel)]
    r_judge = ""
    if dev_judge_path is not None and dev_judge_path.is_file():
        judge_rel = f"{lay.remote_runs_rel}/{dev_judge_path.name}"
        push_items.append((dev_judge_path, judge_rel))
        r_judge = f"{r_root}/{judge_rel}"
    ex.push_trees(push_items)

    r_out_cand = f"{r_root}/{lay.remote_candidate_rel(rev)}"
    cmd_parts = [
        f"{pack.host.venv_dir}/bin/python",
        "-m",
        "skill_rsi.workflow.orchestrator",
        "--remote-rewrite",
        "--skill",
        skill,
        "--orig-dir",
        f"{r_root}/{lay.remote_upstream_rel}",
        "--diagnosis",
        f"{r_root}/{diag_rel}",
        "--manifest",
        f"{r_root}/{lay.remote_dataset_rel()}/manifest.json",
        "--out-cand-dir",
        r_out_cand,
        "--revision",
        rev,
        "--reflect-model",
        reflect_model,
        "--meta-api-base-env",
        pack.meta_llm.api_base_env,
        "--meta-api-key-env",
        pack.meta_llm.api_key_env,
        "--meta-default-api-base",
        pack.meta_llm.default_api_base,
        "--goal-mode",
        goal_mode,
    ]
    if r_judge:
        cmd_parts.extend(["--dev-judge", r_judge])
    if seed_dir is not None and seed_dir.is_dir():
        cmd_parts.extend(["--seed-cand-dir", f"{r_root}/{lay.remote_candidate_rel(seed_dir.name)}"])
    if not lock_frontmatter:
        cmd_parts.append("--no-lock-frontmatter")
    if max_chars_budget is not None:
        cmd_parts.extend(["--max-chars-budget", str(max_chars_budget)])

    secrets_src = meta_secrets_source_cmd(pack)
    ex.run_bash(f"{secrets_src}PYTHONPATH={r_root} {shlex.join(cmd_parts)}")
    if not ex.pull_dir(r_out_cand, out_cand_dir):
        raise RuntimeError(f"无法从执行环境拉回定向改写候选目录: {r_out_cand}")


def _run_remote_gepa_wsl(
    *,
    pack: PackConfig,
    skill: str,
    rev: str,
    current_diag_path: Path,
    seed_rev: str,
    reflect_model: str,
    lock_frontmatter: bool,
    executor_factory: Callable[..., Any],
    sync_fn: Callable[..., int],
) -> None:
    """Delegate GEPA evolution to `cmd_evolve` on WSL2 backend."""
    ns = argparse.Namespace(
        workspace=str(pack.pack_toml_path),
        pack=str(pack.pack_toml_path),
        host_config="",
        agent="",
        model="",
        api_base="",
        secrets_file="",
        skill=skill,
        seed_revision=seed_rev,
        run_id=rev,
        reflect_model=reflect_model,
        meta_api_base_env="",
        meta_api_key_env="",
        meta_default_api_base="",
        no_lock_frontmatter=not lock_frontmatter,
        max_rounds=2,
        minibatch_size=2,
        concurrent=4,
        reuse_seed_job="",
        diagnosis=str(current_diag_path),
    )
    rc = cmd_evolve(ns, executor_factory=executor_factory, sync_fn=sync_fn)
    if rc != 0:
        raise RuntimeError(f"远程 GEPA 演化失败 (revision={rev}, rc={rc})")


def run_rsi_iterate(
    pack: PackConfig,
    skill: str,
    config: IterateConfig | None = None,
    *,
    run_suite_fn: Callable[..., Path] = run_single_suite,
    baseline_fn: Callable[[PackConfig, str, int], Path] | None = None,
    check_fn: Callable[[PackConfig, str, str, int], Path] | None = None,
    verify_fn: Callable[[PackConfig, str, str], int] | None = None,
    rewrite_strategy: Any = None,
    gepa_strategy: Any = None,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> IterateOutcome:
    """Execute bounded, dev-only RSI closed-loop iteration with structured ledger checkpoints."""
    cfg = config or IterateConfig()
    state = load_skill_state(pack, skill)
    lock_info = state.get("dataset_lock")
    if not isinstance(lock_info, dict) or not lock_info.get("holdout_sha256"):
        raise PermissionError(
            f"安全拦截：技能 {skill!r} 尚未锁版，请先完成人工审题并运行 `skill-rsi dataset lock --workspace {pack.pack_dir} --skill {skill}`。"
        )
    lock_ok, lock_msg = verify_holdout_lock(pack, skill)
    if not lock_ok:
        raise PermissionError(f"安全拦截：{lock_msg}")

    orig_dir = pack.resolve_upstream_skill_dir(skill)
    goal = resolve_skill_goal(pack, skill)
    lay = skill_layout(pack, skill)
    runs_dir = lay.runs_dir
    manifest_p = pack.datasets_dir / skill / "manifest.json"
    required_anchors: list[str] = []
    if manifest_p.is_file():
        required_anchors = [str(a) for a in (load_json(manifest_p).get("required_anchors") or [])]

    do_baseline = baseline_fn or (lambda p, s, a: _default_baseline_fn(p, s, a, run_suite_fn))
    do_check = check_fn or (lambda p, s, r, a: _default_check_fn(p, s, r, a, run_suite_fn))
    do_verify = verify_fn or (lambda p, s, r: _default_verify_fn(p, s, r, run_suite_fn))

    reflect_model = cfg.reflect_model or pack.meta_llm.reflect_model
    meta_base = os.environ.get(pack.meta_llm.api_base_env, "").strip() or pack.meta_llm.default_api_base
    meta_key = os.environ.get(pack.meta_llm.api_key_env, "").strip() or os.environ.get("OPENAI_API_KEY", "").strip()

    if cfg.resume_run_id:
        ckpt = load_latest_checkpoint(runs_dir, cfg.resume_run_id)
        if ckpt is None:
            raise FileNotFoundError(f"未在 {ledger_path(runs_dir)} 中找到 run_id={cfg.resume_run_id!r} 的检查点")
        run_id = cfg.resume_run_id
        rounds_executed = int(ckpt["rounds_executed"])
        total_tokens_used = int(ckpt["total_tokens_used"])
        total_cost_usd = float(ckpt["total_cost_usd"])
        best_revision = str(ckpt["best_revision"] or "")
        best_pass_rate = float(ckpt["best_pass_rate"])
        best_avg_tokens = float(ckpt["best_avg_tokens"])
        current_seed_revision = str(ckpt["current_seed_revision"] or best_revision)
        no_improve_rounds = int(ckpt["no_improve_rounds"])
        diag_str = str(ckpt["current_diagnosis_path"] or "")
        current_diag_path = pack.abspath(diag_str) if diag_str else lay.diagnosis_file("original")
        append_ledger_entry(
            runs_dir,
            {
                "run_id": run_id,
                "pack": pack.name,
                "skill": skill,
                "target_fingerprint": pack.target.fingerprint,
                "goal_mode": goal.goal_mode,
                "event": "resumed",
                "rounds_executed": rounds_executed,
                "total_tokens_used": total_tokens_used,
                "total_cost_usd": round(total_cost_usd, 6),
                "best_revision": best_revision,
            },
        )
    else:
        run_id = generate_run_id("iter")
        rounds_executed = 0
        total_tokens_used = 0
        total_cost_usd = 0.0
        best_revision = ""
        best_pass_rate = -1.0
        best_avg_tokens = float("inf")
        current_seed_revision = ""
        no_improve_rounds = 0

        seed_arg = str(cfg.seed_revision or "").strip()
        if seed_arg:
            seed_cand_dir = pack.resolve_candidate_dir(skill, seed_arg)
            seed_diag_p = lay.diagnosis_file(seed_cand_dir.name)
            b_doc = _ensure_dev_diagnosis_doc(seed_diag_p)
            current_diag_path = seed_diag_p
            best_revision = seed_cand_dir.name
            current_seed_revision = seed_cand_dir.name
        else:
            orig_diag_p = lay.diagnosis_file("original")
            if not orig_diag_p.is_file():
                orig_diag_p = do_baseline(pack, skill, cfg.attempts)
                b_doc = _ensure_dev_diagnosis_doc(orig_diag_p)
                btok, bcost = _extract_diag_usage(b_doc, runs_dir, "original", cfg.attempts)
                total_tokens_used += btok
                total_cost_usd += bcost
            else:
                b_doc = _ensure_dev_diagnosis_doc(orig_diag_p)
            current_diag_path = orig_diag_p

        b_ability = b_doc.get("ability") or {}
        b_tokens = b_doc.get("tokens") or {}
        best_pass_rate = float(b_ability.get("overall_pass_rate") or 0.0)
        b_avg = b_tokens.get("cand_avg_physical_tokens")
        best_avg_tokens = float(b_avg) if b_avg is not None else float("inf")
        b_hint = str(b_doc.get("routing_hint") or "linear_fix")

        append_ledger_entry(
            runs_dir,
            {
                "run_id": run_id,
                "pack": pack.name,
                "skill": skill,
                "target_fingerprint": pack.target.fingerprint,
                "goal_mode": goal.goal_mode,
                "event": "started",
                "routing_hint": b_hint,
                "rounds_executed": 0,
                "total_tokens_used": total_tokens_used,
                "total_cost_usd": round(total_cost_usd, 6),
                "best_revision": best_revision,
                "best_pass_rate": best_pass_rate,
                "best_avg_tokens": best_avg_tokens if best_avg_tokens != float("inf") else None,
                "current_diagnosis_path": pack.rel(current_diag_path),
                "current_seed_revision": "",
                "no_improve_rounds": 0,
            },
        )
        if b_hint in {"consider_deprecate", "switch_to_enhance"}:
            reason = f"基线诊断路由建议终止闭环: {b_hint}"
            append_ledger_entry(
                runs_dir,
                {
                    "run_id": run_id,
                    "event": "stopped_early",
                    "status": "stopped_early",
                    "exit_reason": reason,
                    "rounds_executed": 0,
                    "total_tokens_used": total_tokens_used,
                    "total_cost_usd": round(total_cost_usd, 6),
                    "best_revision": "",
                },
            )
            return IterateOutcome(
                run_id=run_id,
                status="stopped_early",
                exit_reason=reason,
                rounds_executed=0,
                best_revision="",
                best_diagnosis_path=current_diag_path,
                total_tokens_used=total_tokens_used,
                total_cost_usd=round(total_cost_usd, 6),
                ledger_file=ledger_path(runs_dir),
            )

    seed_judge_blocking = False
    if cfg.seed_revision:
        dj_seed_p = lay.dev_judge_file(Path(current_seed_revision).name)
        if dj_seed_p.is_file():
            try:
                seed_judge_blocking = bool(load_json(dj_seed_p).get("reproducible_regressions"))
            except (OSError, ValueError, AttributeError):
                seed_judge_blocking = False

    best_diag_path: Path | None = current_diag_path
    while True:
        diag_doc = _ensure_dev_diagnosis_doc(current_diag_path)
        hint = str(diag_doc.get("routing_hint") or "linear_fix")
        if rounds_executed == 0 and seed_judge_blocking and hint == "ready_to_verify":
            hint = "linear_fix"

        if hint == "ready_to_verify" and best_revision:
            if cfg.auto_verify:
                do_verify(pack, skill, best_revision)
            reason = "已达目标收敛条件 (ready_to_verify)"
            append_ledger_entry(
                runs_dir,
                {
                    "run_id": run_id,
                    "event": "converged",
                    "status": "converged",
                    "exit_reason": reason,
                    "rounds_executed": rounds_executed,
                    "best_revision": best_revision,
                    "total_tokens_used": total_tokens_used,
                    "total_cost_usd": round(total_cost_usd, 6),
                    "current_diagnosis_path": pack.rel(best_diag_path or current_diag_path),
                },
            )
            return IterateOutcome(
                run_id=run_id,
                status="converged",
                exit_reason=reason,
                rounds_executed=rounds_executed,
                best_revision=best_revision,
                best_diagnosis_path=best_diag_path or current_diag_path,
                total_tokens_used=total_tokens_used,
                total_cost_usd=round(total_cost_usd, 6),
                ledger_file=ledger_path(runs_dir),
            )

        if hint in {"consider_deprecate", "switch_to_enhance"}:
            reason = f"诊断路由建议止损或切档: {hint}"
            append_ledger_entry(
                runs_dir,
                {
                    "run_id": run_id,
                    "event": "stopped_early",
                    "status": "stopped_early",
                    "exit_reason": reason,
                    "rounds_executed": rounds_executed,
                    "best_revision": best_revision,
                    "total_tokens_used": total_tokens_used,
                    "total_cost_usd": round(total_cost_usd, 6),
                },
            )
            return IterateOutcome(
                run_id=run_id,
                status="stopped_early",
                exit_reason=reason,
                rounds_executed=rounds_executed,
                best_revision=best_revision,
                best_diagnosis_path=best_diag_path,
                total_tokens_used=total_tokens_used,
                total_cost_usd=round(total_cost_usd, 6),
                ledger_file=ledger_path(runs_dir),
            )

        stop_status = ""
        stop_reason = ""
        if rounds_executed >= cfg.max_rounds:
            stop_status = "budget_exhausted"
            stop_reason = f"已达最大迭代轮次上限 ({cfg.max_rounds})"
        elif cfg.max_tokens is not None and total_tokens_used >= cfg.max_tokens:
            stop_status = "budget_exhausted"
            stop_reason = f"已达物理总 Token 预算上限 ({total_tokens_used} >= {cfg.max_tokens})"
        elif cfg.max_cost_usd is not None and total_cost_usd >= cfg.max_cost_usd:
            stop_status = "budget_exhausted"
            stop_reason = f"已达费用预算上限 (${total_cost_usd:.4f} >= ${cfg.max_cost_usd:.4f})"
        elif no_improve_rounds >= cfg.patience:
            stop_status = "stopped_early"
            stop_reason = f"连续 {no_improve_rounds} 轮未取得有效改进，触发早停 (patience={cfg.patience})"

        if stop_status:
            append_ledger_entry(
                runs_dir,
                {
                    "run_id": run_id,
                    "event": stop_status,
                    "status": stop_status,
                    "exit_reason": stop_reason,
                    "rounds_executed": rounds_executed,
                    "best_revision": best_revision,
                    "total_tokens_used": total_tokens_used,
                    "total_cost_usd": round(total_cost_usd, 6),
                },
            )
            return IterateOutcome(
                run_id=run_id,
                status=stop_status,
                exit_reason=stop_reason,
                rounds_executed=rounds_executed,
                best_revision=best_revision,
                best_diagnosis_path=best_diag_path,
                total_tokens_used=total_tokens_used,
                total_cost_usd=round(total_cost_usd, 6),
                ledger_file=ledger_path(runs_dir),
            )

        next_round = rounds_executed + 1
        cands_skill_dir = lay.candidates_dir
        rev = (
            f"v1-gepa-r{next_round}"
            if hint == "run_gepa"
            else _next_available_revision(cands_skill_dir, cfg.revision_prefix, next_round)
        )
        out_cand_dir = cands_skill_dir / rev
        seed_rev = current_seed_revision or best_revision
        seed_dir = (cands_skill_dir / seed_rev) if seed_rev else None
        if seed_dir is not None and not seed_dir.is_dir():
            seed_dir = None
        seed_dev_judge = lay.dev_judge_file(seed_rev) if seed_rev else None
        if seed_dev_judge is not None and not seed_dev_judge.is_file():
            seed_dev_judge = None

        try:
            if cfg.plugin_cmd:
                strategy = ExternalOptimizerPlugin(cfg.plugin_cmd)
                strategy.optimize(
                    skill=skill,
                    orig_dir=orig_dir,
                    out_cand_dir=out_cand_dir,
                    revision=rev,
                    diagnosis_path=current_diag_path,
                    seed_cand_dir=seed_dir,
                    extra={
                        "required_anchors": required_anchors,
                        "goal_mode": goal.goal_mode,
                        "max_chars_budget": goal.max_chars_budget,
                    },
                )
            elif hint == "run_gepa":
                if gepa_strategy is None and pack.host.resolved_backend() == "wsl":
                    _run_remote_gepa_wsl(
                        pack=pack,
                        skill=skill,
                        rev=rev,
                        current_diag_path=current_diag_path,
                        seed_rev=seed_rev,
                        reflect_model=reflect_model,
                        lock_frontmatter=cfg.lock_frontmatter,
                        executor_factory=executor_factory,
                        sync_fn=sync_fn,
                    )
                else:
                    strategy = gepa_strategy or GepaSkillOptimizer()
                    inv = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
                    strategy.optimize(
                        skill=skill,
                        orig_dir=orig_dir,
                        out_cand_dir=out_cand_dir,
                        revision=rev,
                        diagnosis_path=current_diag_path,
                        seed_cand_dir=seed_dir,
                        extra={
                            "dev_exec_suite": pack.datasets_dir / skill / "dev" / "execution",
                            "required_anchors": required_anchors,
                            "work_dir": lay.evolve_dir(rev),
                            "reflect_model": reflect_model,
                            "base_url": meta_base,
                            "api_key": meta_key,
                            "lock_frontmatter": cfg.lock_frontmatter,
                            "eval_fn": runner_execution_eval_fn,
                            "eval_kwargs": {
                                "runners_root": get_runners_dir(),
                                "base_image": pack.base_image,
                                "container_ro_root": pack.container_readonly_root,
                                "preserve_ro_subdirs": ",".join(pack.preserve_readonly_subdirs),
                                "agent_spec": inv["agent_spec"],
                                "model_name": inv["model"],
                                "agent_aks": inv["ak_flags"],
                                "api_base_env": inv["api_base_env"],
                                "api_key_env": inv["api_key_env"],
                                "default_api_base": str(inv.get("default_api_base") or pack.target.default_api_base or ""),
                                "secrets_file": pack.host.secrets_env_file,
                                "venv_dir": pack.host.venv_dir,
                                "price_file": str(pack.host.price_file or get_default_price_file()),
                                "container_uid": pack.host.container_uid,
                            },
                        },
                    )
            else:
                if rewrite_strategy is None and not meta_key and pack.host.resolved_backend() == "wsl":
                    _run_remote_rewrite_wsl(
                        pack=pack,
                        skill=skill,
                        rev=rev,
                        out_cand_dir=out_cand_dir,
                        current_diag_path=current_diag_path,
                        dev_judge_path=seed_dev_judge,
                        seed_dir=seed_dir,
                        reflect_model=reflect_model,
                        goal_mode=goal.goal_mode,
                        max_chars_budget=goal.max_chars_budget,
                        lock_frontmatter=cfg.lock_frontmatter,
                        executor_factory=executor_factory,
                        sync_fn=sync_fn,
                    )
                else:
                    strategy = rewrite_strategy or DiagnosisGuidedRewriter(
                        reflect_model=reflect_model,
                        base_url=meta_base,
                        api_key=meta_key,
                        lock_frontmatter=cfg.lock_frontmatter,
                    )
                    strategy.optimize(
                        skill=skill,
                        orig_dir=orig_dir,
                        out_cand_dir=out_cand_dir,
                        revision=rev,
                        diagnosis_path=current_diag_path,
                        seed_cand_dir=seed_dir,
                        extra={
                            "required_anchors": required_anchors,
                            "goal_mode": goal.goal_mode,
                            "max_chars_budget": goal.max_chars_budget,
                            "lock_frontmatter": cfg.lock_frontmatter,
                            "reflect_model": reflect_model,
                            "base_url": meta_base,
                            "api_key": meta_key,
                            "dev_judge_path": seed_dev_judge,
                        },
                    )
        except ExecutionEnvironmentError:
            raise
        except Exception as exc:  # noqa: BLE001 — 策略提案失败只记入台账并计一轮，不中断迭代
            rounds_executed = next_round
            no_improve_rounds += 1
            append_ledger_entry(
                runs_dir,
                {
                    "run_id": run_id,
                    "round": next_round,
                    "revision": rev,
                    "routing_hint": hint,
                    "event": "proposal_rejected",
                    "reason": str(exc),
                    "rounds_executed": rounds_executed,
                    "total_tokens_used": total_tokens_used,
                    "total_cost_usd": round(total_cost_usd, 6),
                    "best_revision": best_revision,
                    "no_improve_rounds": no_improve_rounds,
                },
            )
            continue

        # AC-10.2: enforce static gate strictly BEFORE invoking container check_fn
        has_scripts = (out_cand_dir / "scripts").exists()
        sg = evaluate_static_gate(
            candidate_dir=out_cand_dir,
            baseline_dir=orig_dir,
            anchors=required_anchors,
            goal_mode=goal.goal_mode,
            max_chars_budget=goal.max_chars_budget,
        )
        if has_scripts or not sg["passed"]:
            rounds_executed = next_round
            no_improve_rounds += 1
            reasons: list[str] = []
            if has_scripts:
                reasons.append("严禁包含 scripts/")
            reasons.extend(sg.get("static_reasons") or [])
            if sg.get("missing_anchors"):
                reasons.append(f"缺失必留词条: {sg['missing_anchors']}")
            reason_txt = "；".join(reasons) or "静态门控未通过"
            append_ledger_entry(
                runs_dir,
                {
                    "run_id": run_id,
                    "round": next_round,
                    "revision": rev,
                    "routing_hint": hint,
                    "event": "static_gate_rejected",
                    "reason": reason_txt,
                    "rounds_executed": rounds_executed,
                    "total_tokens_used": total_tokens_used,
                    "total_cost_usd": round(total_cost_usd, 6),
                    "best_revision": best_revision,
                    "no_improve_rounds": no_improve_rounds,
                },
            )
            continue

        new_diag_p = do_check(pack, skill, rev, cfg.attempts)
        new_diag_doc = _ensure_dev_diagnosis_doc(new_diag_p)
        rtok, rcost = _extract_diag_usage(new_diag_doc, runs_dir, rev, cfg.attempts)
        total_tokens_used += rtok
        total_cost_usd += rcost

        ability = new_diag_doc.get("ability") or {}
        tokens = new_diag_doc.get("tokens") or {}
        cand_rate = float(ability.get("overall_pass_rate") or 0.0)
        cand_avg_raw = tokens.get("cand_avg_physical_tokens")
        cand_avg = float(cand_avg_raw) if cand_avg_raw is not None else float("inf")

        improved = (
            not best_revision
            or cand_rate > best_pass_rate + 1e-9
            or (abs(cand_rate - best_pass_rate) <= 1e-9 and cand_avg < best_avg_tokens)
        )
        if improved:
            best_revision = rev
            best_pass_rate = cand_rate
            best_avg_tokens = cand_avg
            best_diag_path = new_diag_p
            current_seed_revision = rev
            no_improve_rounds = 0
        else:
            no_improve_rounds += 1

        current_diag_path = new_diag_p
        rounds_executed = next_round
        append_ledger_entry(
            runs_dir,
            {
                "run_id": run_id,
                "round": next_round,
                "revision": rev,
                "routing_hint": str(new_diag_doc.get("routing_hint") or ""),
                "event": "round_evaluated",
                "improved": improved,
                "pass_rate": cand_rate,
                "avg_physical_tokens": cand_avg if cand_avg != float("inf") else None,
                "round_tokens": rtok,
                "round_cost_usd": round(rcost, 6),
                "rounds_executed": rounds_executed,
                "total_tokens_used": total_tokens_used,
                "total_cost_usd": round(total_cost_usd, 6),
                "best_revision": best_revision,
                "best_pass_rate": best_pass_rate,
                "best_avg_tokens": best_avg_tokens if best_avg_tokens != float("inf") else None,
                "current_diagnosis_path": pack.rel(current_diag_path),
                "current_seed_revision": current_seed_revision,
                "no_improve_rounds": no_improve_rounds,
            },
        )
