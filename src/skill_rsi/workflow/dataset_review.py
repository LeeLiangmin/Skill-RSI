"""L5 dataset preparation, targeted rechecks, and review approval."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
from contextlib import nullcontext, suppress
from functools import partial
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.config_schema import ConfigError
from skill_rsi.core.errors import ExecutionEnvironmentError, PreconditionError
from skill_rsi.core.evidence import compute_dir_tree_sha256, file_fingerprint
from skill_rsi.core.layout import SkillLayout, skill_layout
from skill_rsi.core.models import PackConfig
from skill_rsi.evaluation.dataset_assessment import (
    assess_dataset,
    evaluation_environment,
    probe_inputs,
    validate_review_evidence,
)
from skill_rsi.evaluation.gate import LEGACY_GATE_PROTOCOL
from skill_rsi.runtime.executor import make_executor, meta_secrets_source_cmd, sync_pack_workspace
from skill_rsi.strategies.draft_generator import DraftTaskGenerator, call_draft_llm
from skill_rsi.strategies.scaffold_generator import init_pack_workspace, upstream_path_var
from skill_rsi.workflow.admin_flow import load_pack_from_args
from skill_rsi.workflow.budget import (
    BudgetExhausted,
    Usage,
    UsageBudget,
    current_budget,
    measured,
    plan_from_args,
    reported_usage,
    use_budget,
)
from skill_rsi.workflow.checkpoints import (
    progress,
    review_dir,
    run_task,
    save_progress,
    workflow_lock,
)
from skill_rsi.workflow.ledger import generate_run_id
from skill_rsi.workflow.run_flow import run_bounded_probe_self_repair
from skill_rsi.workflow.stages import new_step_id, record_transition, run_contract_command
from skill_rsi.workflow.state import load_skill_state, lock_skill_dataset, reviewed_gate_protocol, verify_holdout_lock

_SELECTOR = re.compile(r"(dev|holdout)/(execution|trigger)/([a-zA-Z0-9_-]+)\Z")
_REVIEW = "review.json"
_REVIEW_MD = "DATASET_REVIEW.md"


def _author(
    request: dict[str, Any], source: Path, output: Path, base_url: str, api_key: str,
    usage_path: Path | None = None,
) -> None:
    if not api_key or not base_url:
        raise ConfigError("出题需要已配置的 meta_llm 凭据与 API 地址。")
    def llm(*args: str) -> dict[str, Any]:
        receipt: dict[str, Any] = {}

        def observe(data: dict[str, Any]) -> None:
            receipt.update(data)
            if usage_path is not None:
                usage = reported_usage(data)
                fio.append_jsonl(usage_path, {"tokens": usage.tokens, "cost_usd": usage.cost_usd})

        return measured("exploration", "author-model", partial(call_draft_llm, *args, on_usage=observe),
                        usage=lambda _: reported_usage(receipt), failed_usage=lambda: reported_usage(receipt))

    generator = DraftTaskGenerator(reflect_model=request["model"], base_url=base_url, api_key=api_key)
    if current_budget() or usage_path is not None:
        generator.llm_fn = llm
    if request.get("selector"):
        split, track, task = request["selector"].split("/")
        generator.revise(
            skill=request["skill"], split=split, track=track, task_id=task,
            dataset=source, output=output, note=request["note"], siblings=request["siblings"],
        )
    else:
        generator.generate(
            pack_name=request["pack"], skill=request["skill"], upstream_skill_dir=source,
            datasets_dir=output, profile=request["profile"], skill_type=request["skill_type"],
            extra={"sibling_skills": request["siblings"], "failure_example": request["example"],
                   "goal_mode": request["goal_mode"], "min_token_reduction_pct": request["min_token_reduction_pct"]},
        )


def author_dataset(
    pack: PackConfig, skill: str, source: Path, output: Path, request: dict[str, Any],
) -> None:
    meta = pack.meta_llm
    key = os.environ.get(meta.api_key_env) or os.environ.get("OPENAI_API_KEY", "")
    base = os.environ.get(meta.api_base_env) or meta.default_api_base
    if key or pack.host.resolved_backend() != "wsl":
        try:
            _author(request, source, output, base, key)
        except (BudgetExhausted, ConfigError):
            raise
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            raise ExecutionEnvironmentError(
                f"出题模型调用或草案解析失败（{type(exc).__name__}），可重新执行 prepare。"
            ) from exc
        return

    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, include_upstream_skills=False)
    rel = skill_layout(pack, skill).remote_checkpoint_rel(generate_run_id("author"))
    remote = f"{ex.remote_root}/{rel}"
    request_file = output.parent / "author-request.json"
    fio.write_json(request_file, {**request, "api_key_env": meta.api_key_env,
                                 "api_base_env": meta.api_base_env, "default_api_base": meta.default_api_base})
    command = [f"{pack.host.venv_dir}/bin/python", "-m", "skill_rsi.workflow.dataset_review",
               f"{remote}/author-request.json", f"{remote}/input", f"{remote}/output"]
    def execute() -> Usage:
        ex.push_trees([(source, f"{rel}/input"), (request_file, f"{rel}/author-request.json")])
        if current_budget():
            command.extend(["--usage", f"{remote}/author-usage.jsonl"])
        ex.run_bash(f"{meta_secrets_source_cmd(pack)}PYTHONPATH={shlex.quote(ex.remote_root)} {shlex.join(command)}")
        if not ex.pull_dir(f"{remote}/output", output):
            raise ExecutionEnvironmentError("无法从执行环境拉回出题产物。")
        if not current_budget():
            return Usage()
        receipt = output.parent / "author-usage.jsonl"
        with suppress(OSError, ValueError, ExecutionEnvironmentError):
            ex.pull_file(f"{remote}/author-usage.jsonl", receipt)
            if receipt.is_file():
                rows = [json.loads(line) for line in receipt.read_text(encoding="utf-8").splitlines() if line]
                totals = {
                    key: sum(row[key] for row in rows) if rows and all(row.get(key) is not None for row in rows) else None
                    for key in ("tokens", "cost_usd")
                }
                return Usage(**totals)
        return Usage()

    try:
        measured("exploration", "remote-author-model", execute, usage=lambda usage: usage)
    finally:
        with suppress(ExecutionEnvironmentError, OSError):
            ex.remove_path(rel)


def _remote_main() -> None:
    parser = argparse.ArgumentParser()
    for arg in ("request", "source", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--usage", type=Path)
    args = parser.parse_args()
    request = fio.read_json(args.request)
    _author(
        request, args.source, args.output,
        os.environ.get(request["api_base_env"]) or request["default_api_base"],
        os.environ.get(request["api_key_env"]) or os.environ.get("OPENAI_API_KEY", ""),
        args.usage,
    )


def _draft(
    layout: SkillLayout, folder: Path, parent: str, selector: str, note: str, example: str, skill_type: str,
) -> Path:
    pack, skill = layout.pack, layout.skill
    output = folder / "dataset"
    staging = folder / "build"
    if staging.exists():
        fio.remove_tree(staging)
    staging.mkdir(parents=True)
    request = {
        "skill": skill, "pack": pack.name, "profile": pack.eval_profile, "skill_type": skill_type,
        "model": pack.meta_llm.reflect_model, "selector": selector, "note": note, "example": example,
        "siblings": sorted(set(pack.discover_upstream_skills()) - {skill}),
        "goal_mode": pack.goal.goal_mode, "min_token_reduction_pct": pack.goal.min_token_reduction_pct,
    }
    if selector:
        old = review_dir(layout, parent) / "dataset"
        new = staging / "dataset"
        fio.copy_tree(old, new)
        split, track, task = selector.split("/")
        source = staging / "input"
        source_track = source / split / track
        if track == "trigger":
            old_doc = fio.read_json(old / split / track / "evals.json")
            selected = [entry for entry in old_doc["evals"] if entry.get("id") == task]
            if len(selected) != 1:
                raise PreconditionError(f"审题单里找不到唯一题目 {selector}")
            fio.write_json(source_track / "evals.json", {**old_doc, "evals": selected})
        else:
            old_task = old / split / track / task
            if not (old_task / "task.toml").is_file():
                raise PreconditionError(f"审题单里找不到执行题 {selector}")
            fio.copy_tree(old_task, source_track / task)
        replacement = staging / "replacement"
        author_dataset(pack, skill, source, replacement, request)
        if track == "trigger":
            replacement_doc = fio.read_json(replacement / "evals.json")
            [updated] = replacement_doc["evals"]
            if updated.get("id") != task:
                raise PreconditionError("定向修订返回了意外的题号。")
            fio.write_json(
                new / split / track / "evals.json",
                {**old_doc, "evals": [updated if item.get("id") == task else item for item in old_doc["evals"]]},
            )
        else:
            target = new / split / track / task
            fio.remove_tree(target)
            fio.move_tree(replacement, target)
    elif parent:
        new = staging / "dataset"
        fio.copy_tree(review_dir(layout, parent) / "dataset", new)
    elif (layout.dataset_dir / "manifest.json").is_file():
        new = staging / "dataset"
        fio.copy_tree(layout.dataset_dir, new)
        holdout = new / "holdout"
        rotated = load_skill_state(pack, skill).get("holdout_rotations")
        trigger = holdout / "trigger" / "evals.json"
        if rotated and trigger.is_file() and not fio.read_json(trigger).get("evals") and not list(
            (holdout / "execution").glob("*/task.toml")
        ):
            manifest = fio.read_json(new / "manifest.json")
            request["skill_type"] = manifest.get("skill_type", skill_type)
            request["profile"] = manifest.get("eval_profile", pack.eval_profile)
            request["example"] = (
                f"{example}\n补充新的独立留出题。不得沿用以下开发题题面或任务族。\n"
                f"{_dev_inventory(new)}"
            )
            generated = staging / "generated"
            author_dataset(pack, skill, pack.resolve_upstream_skill_dir(skill), generated, request)
            fio.remove_tree(holdout)
            fio.move_tree(generated / skill / "holdout", holdout)
    else:
        generated = staging / "generated"
        author_dataset(pack, skill, pack.resolve_upstream_skill_dir(skill), generated, request)
        new = generated / skill
    fio.move_tree(new, output)
    fio.remove_tree(staging)
    return output


def _dev_inventory(dataset: Path) -> str:
    rows = [fio.read_text(dataset / "dev" / "trigger" / "evals.json")]
    for task in sorted((dataset / "dev" / "execution").glob("*/task.toml")):
        lines = fio.read_text(task).splitlines()
        rows.extend(line for line in lines if line.lstrip().startswith("task_family"))
        if (task.parent / "instruction.md").is_file():
            rows.append(fio.read_text(task.parent / "instruction.md")[:400])
    return "\n".join(rows)[:24000]


def _assess(layout: SkillLayout, folder: Path, parent: str, selector: str, note: str) -> dict[str, Any]:
    dataset = folder / "dataset"
    gate_protocol = reviewed_gate_protocol(dataset)
    old_path = review_dir(layout, parent) / _REVIEW if parent else None
    old = fio.read_record(old_path, "dataset-review") if old_path and old_path.is_file() else {}

    def schedule(name, inputs, operation, *, valid):
        return run_task(layout, folder.name, name, inputs, operation, valid=valid)

    assessment = assess_dataset(layout.pack, layout.skill, dataset, folder / "probe-results.json", old, schedule)
    review = {"id": folder.name, "parent": parent, "changed_task": selector, "feedback": note, "gate_protocol": gate_protocol, **assessment}
    fio.write_text(folder / _REVIEW_MD, _format_review(review, dataset))
    return fio.write_record(folder / _REVIEW, review, "dataset-review")


def _format_review(review: dict[str, Any], dataset: Path) -> str:
    lines = ["# 题集审题单", "", f"版本 `{review['id']}`",
             f"状态 **{'可审题锁版' if review['ready'] else '待修题'}**", ""]
    lines.extend([f"判定协议 `{review.get('gate_protocol', LEGACY_GATE_PROTOCOL)}`", ""])
    if review["changed_task"]:
        lines.extend([f"本轮修订 `{review['changed_task']}`", "", review["feedback"], "",
                      f"[查看上一版]({review_dir_link(review['parent'])})", ""])
    issues = review["errors"] + [str(msg) for msg in review["preflight"].get("warnings", [])]
    if issues:
        lines.extend(["## 待核对", "", *[f"- {issue}" for issue in issues], ""])
    lines.extend(["## 条款与覆盖", "", "[查看条款及题号](dataset/clauses.md)", "",
                  "| 分组 | 触发题 | 执行题 |", "| --- | --- | --- |"])
    for split in ("dev", "holdout"):
        trig = dataset / split / "trigger" / "evals.json"
        try:
            trigger_count = len(fio.read_json(trig).get("evals", [])) if trig.is_file() else 0
        except (ValueError, AttributeError, TypeError):
            trigger_count = "?"
        count = len(list((dataset / split / "execution").glob("*/task.toml")))
        lines.append(f"| {split} | [{trigger_count}](dataset/{split}/trigger/evals.json) | {count} |")
    lines.extend(["", "## 执行题与证据", ""])
    for item in review["probes"].get("tasks", []):
        split, task = item["split"], item["task"]
        href = f"dataset/{split}/execution/{task}"
        status = "通过" if item["passed"] else "失败"
        lines.append(f"- `{split}/{task}` {status} · [题面]({href}/instruction.md) · [判据]({href}/tests/test.sh)")
        noop = item["noop"]
        oracle_status = {"passed": "通过", "failed": "失败", "skipped": "未提供"}[item["oracle"]["status"]]
        lines.append(f"  - 空跑总分 `{noop['overall']}` · 合理解 {oracle_status}")
        for key, label in (("equivalent_samples", "等价合理解"), ("flawed_samples", "错误解")):
            samples = item.get(key) or []
            if not samples:
                lines.append(f"  - {label} 未提供")
            for sample in samples:
                result = "通过" if sample["passed"] else "失败"
                detail = " · " + "；".join(sample["errors"]) if sample["errors"] else ""
                lines.append(f"  - {label} `{sample['case']}` {result}{detail}")
    lines.extend(["", "[查看逐题探针结果、分项分数及错误解预期](review.json)", ""])
    return "\n".join(lines)


def review_dir_link(parent: str) -> str:
    return f"../{parent}/{_REVIEW_MD}"


def prepare(pack: PackConfig, args: argparse.Namespace) -> int:
    layout = skill_layout(pack, args.skill)
    if load_skill_state(pack, args.skill).get("dataset_lock"):
        raise PreconditionError("题集已锁版。须先按流程轮转留出集，才能准备新题集。")
    state = progress(layout)
    selector = args.revise
    if selector and (not _SELECTOR.fullmatch(selector) or not args.note.strip()):
        raise ConfigError("--revise 需要 <dev|holdout>/<execution|trigger>/<题号> 和非空 --note。")
    if args.note and not selector:
        raise ConfigError("--note 需要和 --revise 一起使用。")
    if selector and (not state.get("review") or state.get("phase") == "dataset_locked"):
        raise PreconditionError("请先执行 prepare 生成审题单，再退回指定题目。")
    refresh = False
    if not state.get("pending") and state.get("review") and not selector and state["phase"] != "dataset_locked":
        folder = review_dir(layout, state["review"])
        report = fio.read_record(folder / _REVIEW, "dataset-review")
        dataset = folder / "dataset"
        refresh = report["dataset_sha256"] != compute_dir_tree_sha256(dataset) or (
            bool(report["probe_inputs"]) and report["probe_inputs"] != probe_inputs(dataset, evaluation_environment(pack))
        )
        if not refresh:
            print(f"[DATASET_REVIEW] {report['id']} {(folder / _REVIEW_MD).resolve()}")
            return 0 if report["ready"] else 1
    if state.get("pending"):
        pending = state["pending"]
        if selector and (selector, args.note) != (pending["selector"], pending["note"]):
            raise PreconditionError("有未完成的审题任务，请先执行 prepare 续跑。")
    else:
        if selector:
            _require_task(review_dir(layout, state["review"]) / "dataset", selector)
        example = fio.read_text(Path(args.failure_example))[:24000] if args.failure_example else ""
        pending = {
            "id": generate_run_id("review"), "parent": state.get("review", "") if selector or refresh else "",
            "selector": selector, "note": args.note, "example": example, "type": args.type,
            "source_sha256": state.get("source_sha256", "") if selector or refresh else compute_dir_tree_sha256(layout.dataset_dir),
        }
        parent = pending["parent"]
        save_progress(layout, phase="awaiting_dataset_review" if parent else "preparing", review=parent, pending=pending)
    folder = review_dir(layout, pending["id"])
    dataset = folder / "dataset"
    if not dataset.is_dir():
        run_task(
            layout, pending["id"], "draft", pending,
            lambda: str(_draft(layout, folder, pending["parent"], pending["selector"],
                               pending["note"], pending["example"], pending["type"])),
            valid=lambda _: dataset.is_dir(),
        )
    try:
        review = _assess(layout, folder, pending["parent"], pending["selector"], pending["note"])
    except (ExecutionEnvironmentError, OSError) as exc:
        save_progress(layout, **{**progress(layout), "task": "dataset-probes", "blocker": type(exc).__name__})
        raise
    save_progress(layout, phase="awaiting_dataset_review", review=review["id"],
                  source_sha256=pending["source_sha256"], blocker="" if review["ready"] else "dataset_review")
    max_repair = int(getattr(args, "max_repair_rounds", 0) or 0)
    if max_repair > 0 and not review["ready"] and not selector:
        def _repair_once(sel: str, note_text: str) -> dict[str, Any]:
            rep_args = argparse.Namespace(**vars(args))
            rep_args.revise = sel
            rep_args.note = note_text
            rep_args.max_repair_rounds = 0
            prepare(pack, rep_args)
            latest_id = progress(layout).get("review", "")
            return fio.read_record(review_dir(layout, latest_id) / _REVIEW, "dataset-review")

        repaired = run_bounded_probe_self_repair(
            prepare_fn=_repair_once,
            initial_review=review,
            max_repair_rounds=max_repair,
        )
        review = repaired["review"]
        folder = review_dir(layout, review["id"])
    print(f"[DATASET_REVIEW] {review['id']} {(folder / _REVIEW_MD).resolve()}")
    return 0 if review["ready"] else 1


def _require_task(dataset: Path, selector: str) -> None:
    split, track, task = selector.split("/")
    folder = dataset / split / track
    if track == "execution":
        exists = (folder / task / "task.toml").is_file()
    else:
        path = folder / "evals.json"
        exists = path.is_file() and sum(item.get("id") == task for item in fio.read_json(path)["evals"]) == 1
    if not exists:
        raise PreconditionError(f"审题单里找不到唯一题目 {selector}")


def approve(layout: SkillLayout, review_id: str) -> dict[str, Any]:
    state = progress(layout)
    if review_id != state.get("review") or state.get("pending"):
        raise PreconditionError("审题单已失效或有修订尚未完成。")
    folder = review_dir(layout, review_id)
    review = fio.read_record(folder / _REVIEW, "dataset-review")
    dataset = folder / "dataset"
    expected = review["dataset_sha256"]
    protocol = review.get("gate_protocol", LEGACY_GATE_PROTOCOL)
    if protocol != reviewed_gate_protocol(dataset):
        raise PreconditionError("题集判定协议与审题单不一致。")
    if not review["ready"] or compute_dir_tree_sha256(dataset) != expected:
        raise PreconditionError("草案缺少完整通过的验题证据，或审阅后内容已变化。")
    locked = load_skill_state(layout.pack, layout.skill).get("dataset_lock")
    if locked:
        intact, message = verify_holdout_lock(layout.pack, layout.skill)
        if (
            not intact or locked.get("review_id") != review_id
            or locked.get("probe_sha256") != file_fingerprint(folder / _REVIEW)
        ):
            raise PreconditionError(f"现有锁版与本次审阅不一致。{message}")
        return locked
    validate_review_evidence(layout.pack, layout.skill, dataset, review)
    existing = compute_dir_tree_sha256(layout.dataset_dir)
    if existing != expected:
        if existing and existing != state.get("source_sha256"):
            raise PreconditionError("现有工作区题集已变化，拒绝覆盖。")
        # Keep the review snapshot intact for audit.
        staging = folder / "publish"
        fio.remove_tree(staging, ignore_errors=True)
        fio.copy_tree(dataset, staging)
        if compute_dir_tree_sha256(staging) != expected:
            raise PreconditionError("准备发布的题集与审阅内容不一致。")
        if existing:
            fio.move_tree(layout.dataset_dir, folder / "previous-dataset")
        fio.move_tree(staging, layout.dataset_dir)
    return lock_skill_dataset(
        layout.pack, layout.skill, smoke_passed=True,
        review_id=review_id, dataset_sha256=expected, probe_sha256=file_fingerprint(folder / _REVIEW),
        gate_protocol=protocol,
    )


def _ensure_workspace_for_skill_path(args: argparse.Namespace) -> None:
    """When `--skill-path` is given, infer `--skill` and auto-initialize a minimal workspace if needed."""
    raw_sp = str(getattr(args, "skill_path", "") or "").strip()
    if not raw_sp:
        if not str(getattr(args, "skill", "") or "").strip():
            raise ConfigError("请提供 --skill（或直接传 --skill-path <技能目录>）。")
        return

    skill_dir = Path(raw_sp).resolve()
    if not (skill_dir / "SKILL.md").is_file():
        raise ConfigError(f"--skill-path 目录缺少 SKILL.md: {skill_dir}")
    skill_name = str(getattr(args, "skill", "") or "").strip() or skill_dir.name
    args.skill = skill_name

    ws_raw = str(getattr(args, "workspace", "") or "").strip()
    ws_dir = Path(ws_raw).resolve() if ws_raw else (Path.cwd() / "workspaces" / f"{skill_name}-ws").resolve()
    args.workspace = str(ws_dir)
    pack_toml = ws_dir / "pack.toml" if ws_dir.suffix != ".toml" else ws_dir
    if not pack_toml.is_file():
        pack_name = ws_dir.name
        init_pack_workspace(
            name=pack_name,
            upstream_roots=[str(skill_dir.parent)],
            out_dir=ws_dir,
            description=f"{skill_name} 自动接入工作区",
        )
        var_name = upstream_path_var(pack_name, 0)
        os.environ.setdefault(var_name, str(skill_dir.parent))
        print(f"[ONBOARD] 已自动初始化最小工作区: {ws_dir} (upstream={skill_dir.parent})")


def _review_layout(args: argparse.Namespace) -> SkillLayout:
    _ensure_workspace_for_skill_path(args)
    pack = load_pack_from_args(args)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.skill):
        raise ConfigError("技能名只能包含字母、数字、连字符和下划线。")
    pack.resolve_upstream_skill_dir(args.skill)
    return skill_layout(pack, args.skill)


def cmd_prepare(args: argparse.Namespace) -> int:
    layout = _review_layout(args)
    with workflow_lock(layout):
        plan = plan_from_args(args, layout.runs_dir)
        budget = None
        if plan is not None:
            run_id = getattr(args, "resume", "") or generate_run_id("run")
            budget = UsageBudget(layout.runs_dir, run_id, plan)
            print(f"[RUN_BUDGET] run_id={run_id}，额度按步骤启动前检查，单步实际用量可能超出估算。")
        with use_budget(budget) if budget is not None else nullcontext():
            try:
                result = prepare(layout.pack, args)
            except BudgetExhausted as exc:
                print(f"[RUN_BUDGET] {exc}")
                return 4
            finally:
                if budget is not None:
                    print(f"[RUN_BUDGET] {budget.report()}")
        state = load_skill_state(layout.pack, layout.skill)
        before = str(state.get("stage") or "uninitialized")
        if before != "drafted":
            record_transition(layout.pack, layout.skill, before=before, to="drafted",
                              command="prepare", step_id=new_step_id(), fields={})
        return result


def cmd_review_lock(args: argparse.Namespace) -> int:
    layout = _review_layout(args)

    def lock(_args: argparse.Namespace) -> int:
        binding = approve(layout, args.review)
        save_progress(layout, phase="dataset_locked", review=args.review, task="", blocker="")
        print(f"[DATASET_LOCKED] {layout.skill} review={args.review} sha256={binding['dataset_sha256'][:12]}")
        return 0

    with workflow_lock(layout):
        state = load_skill_state(layout.pack, layout.skill)
        if state.get("dataset_lock"):
            result = lock(args)
            if state.get("stage") == "drafted":
                record_transition(layout.pack, layout.skill, before="drafted", to="dataset_locked",
                                  command="dataset lock", step_id=new_step_id(), fields={})
            return result
        return run_contract_command("dataset lock", args, lock)


def workflow_status(layout: SkillLayout) -> dict[str, Any]:
    state = progress(layout)
    if not state:
        return {}
    selector = f"--workspace {shlex.quote(str(layout.pack.pack_dir))} --skill {shlex.quote(layout.skill)}"
    review_id = state.get("review", "")
    phase = state["phase"]
    skill_state = load_skill_state(layout.pack, layout.skill)
    if skill_state.get("dataset_lock"):
        phase = str(skill_state.get("stage") or "dataset_locked")
        command = f"skill-rsi dev iterate {selector} --auto-verify" if skill_state.get("stage") == "dataset_locked" else ""
        if phase == "dev_verified":
            command = f"skill-rsi release freeze {selector} --revision {skill_state['revision']} --version <版本>"
    elif phase == "dataset_locked":
        phase = "preparing"
        review_id = ""
        command = f"skill-rsi prepare {selector}"
    elif phase == "awaiting_dataset_review" and not state.get("blocker") and not state.get("pending"):
        command = f"skill-rsi dataset lock {selector} --review {review_id}"
    elif phase == "awaiting_dataset_review" and state.get("blocker") == "dataset_review":
        command = f"skill-rsi prepare {selector} --revise <split/track/题号> --note <反馈>"
    else:
        command = f"skill-rsi prepare {selector}"
    path = str((review_dir(layout, review_id) / _REVIEW_MD).resolve()) if review_id else ""
    return {"phase": phase, "task": state.get("task", ""), "blocker": state.get("blocker", ""),
            "review_path": path, "next_command": command}


if __name__ == "__main__":
    _remote_main()
