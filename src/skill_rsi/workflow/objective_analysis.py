"""Offline objective creation and optional, bounded assessment planning."""

import os
import time
from functools import partial
from pathlib import Path

from skill_rsi.core import io as fio
from skill_rsi.core.errors import ConfigError, ExecutionEnvironmentError
from skill_rsi.core.evidence import fingerprint
from skill_rsi.core.layout import skill_layout
from skill_rsi.core.optimization_contract import OBJECTIVE, build_objective, validate_objective, validate_plan
from skill_rsi.core.semantic_model import source_snapshot
from skill_rsi.strategies.analysis_catalog import analysis_catalog
from skill_rsi.strategies.assessment_planner import plan_assessment, strategy_catalog
from skill_rsi.strategies.draft_generator import call_draft_llm

from .admin_flow import load_pack_from_args
from .budget import reported_usage
from .ledger import generate_run_id


def load_analysis_views(output: Path):
    try:
        run = fio.read_json(output / "run.json")
        if run.get("objective_version") != OBJECTIVE or run["status"] != "draft":
            raise ConfigError("需要新版初始目标批次")
        snapshot = fio.read_json(output / "sources.json")
        doc = fio.read_json(output / "objective.json")
        validate_objective(doc, snapshot, run["skill"])
        if (
            fingerprint(doc) != run["objective_id"]
            or fingerprint(snapshot) != run["snapshot_id"]
            or run["source_digest"] != doc["source_ref"]
        ):
            raise ConfigError("目标或原文版本不匹配")
        plan = None
        if run["planning_status"] == "draft":
            plan = fio.read_json(output / "assessment-plan.json")
            if (
                fingerprint(plan) != run["assessment_id"]
                or plan["execution"]["budget"]["max_tasks"] != run["max_tasks"]
            ):
                raise ConfigError("规划版本或题量预算不匹配")
            validate_plan(plan, doc, snapshot, run["strategies"])
            if plan["execution"]["capabilities"] != run["capabilities"]:
                raise ConfigError("规划能力目录版本不符")
        return doc, snapshot, plan, run
    except ConfigError:
        raise
    except (OSError, KeyError, AttributeError, TypeError, ValueError) as exc:
        raise ConfigError("目标批次不完整或格式错误") from exc


def render_report(doc, snapshot, plan, run):
    lines = ["# 正文精简目标", "", doc["skill"], doc["goal"], "仅允许调整 SKILL.md 正文，未锁版。"]
    if doc["min_saving_pct"] is not None:
        lines.append(f"最低降幅 {doc['min_saving_pct']}%")
    lines.extend("- " + v for v in doc["user_requirements"])
    if plan:
        lines.extend(["", "## 评测意图", ""])
        for r in plan["intents"]:
            lines.extend(
                [f"- {r['id']} {r['objective']}（{r['priority']}）", r["focus"], r["risk"], "、".join(r["evidence"])]
            )
        lines.extend(["阻塞原因：" + v for v in plan["blockers"]])
        lines.append(plan["execution"]["adaptation"])
        lines.extend(f"待构建证据 {g['intent_id']}：" + "、".join(g["missing"]) for g in plan["execution"]["gaps"])
    elif run["planning_status"] == "failed":
        lines.append("规划失败，初始目标仍有效。")
    lines.append(
        f"目标解析 0 Token，规划 {len(run['calls'])} 次调用，Token 用量 {run['tokens'] if run['tokens'] is not None else '未知'}。"
    )
    return "\n".join(lines) + "\n"


def run_analysis(
    text,
    output,
    *,
    skill,
    requirements=(),
    minimum=None,
    model=None,
    call=None,
    max_calls=2,
    max_tokens=None,
    max_tasks=None,
    assessment_catalog=None,
    debug=False,
    disable_thinking=False,
    capabilities=None,
):
    snapshot = source_snapshot({"SKILL.md": text})
    doc = build_objective(snapshot, skill, requirements, minimum)
    planning = assessment_catalog is not None
    if (planning and max_calls < 1) or any(
        v is not None and (type(v) is not int or v <= 0) for v in (max_tasks, max_tokens)
    ):
        raise ConfigError("预算无效")
    if planning and (not call or not model or not assessment_catalog):
        raise ConfigError("规划缺少模型或策略")
    output.mkdir(parents=True, exist_ok=False)
    fio.write_json(output / "sources.json", snapshot)
    fio.write_json(output / "objective.json", doc)
    start = time.monotonic()
    calls = []
    run = {
        "skill": skill,
        "objective_version": OBJECTIVE,
        "objective_id": fingerprint(doc),
        "source_digest": snapshot["digest"],
        "snapshot_id": fingerprint(snapshot),
        "status": "draft",
        "planning_status": "running" if planning else "skipped",
        "objective_tokens": 0,
        "blocking": 0,
        "model": model if planning else None,
        "calls": calls,
        "max_calls": max_calls,
        "max_tokens": max_tokens,
        "max_tasks": max_tasks,
        "disable_thinking": disable_thinking,
    }

    def save():
        for field in ("tokens", "cost_usd"):
            run[field] = sum(c[field] for c in calls) if all(c.get(field) is not None for c in calls) else None
        run["elapsed_s"] = round(time.monotonic() - start, 3)
        fio.write_json(output / "run.json", run)

    def request(system, user):
        if len(calls) >= max_calls or (
            max_tokens is not None and (run["tokens"] is None or run["tokens"] >= max_tokens)
        ):
            raise ExecutionEnvironmentError("规划预算不足或用量缺失")
        log = {
            "stage": "planning",
            "attempt": len(calls) + 1,
            "request_id": fingerprint([system, user]),
            "status": "running",
        }
        calls.append(log)
        save()
        print(f"[评测规划] 第 {len(calls)} 次调用", flush=True)
        receipt = {}
        then = time.monotonic()
        try:
            raw = call(system, user, on_usage=receipt.update)
            if debug:
                fio.write_json(
                    output / "debug" / f"planning-{len(calls)}.json", {"system": system, "input": user, "response": raw}
                )
            log["status"] = "received"
            return raw
        except (OSError, RuntimeError) as exc:
            raise ExecutionEnvironmentError(f"规划调用失败（{type(exc).__name__}）") from None
        finally:
            usage = reported_usage(receipt)
            if log["status"] == "running":
                log["status"] = "failed"
            log.update(tokens=usage.tokens, cost_usd=usage.cost_usd, elapsed_s=round(time.monotonic() - then, 3))
            save()

    save()
    if not planning:
        return run
    try:
        run["methods"] = {k: v["digest"] for k, v in analysis_catalog().items()}
        run["capabilities"] = capabilities or {}
        run["strategies"] = {k: fingerprint(v) for k, v in assessment_catalog.items() if k != "regression@1"}

        def progress(stage):
            if stage.startswith("invalid:") and calls:
                calls[-1].update(status="invalid", error=stage[8:])

        plan = plan_assessment(
            request,
            assessment_catalog,
            text,
            {
                "initial_objective": doc,
                "skill": skill,
                "has_example": False,
                "max_tasks": max_tasks,
                "capabilities": run["capabilities"],
                "retry": max_calls > 1,
            },
            on_stage=progress,
        )
        fio.write_json(output / "assessment-plan.json", plan)
        run.update(
            assessment_id=fingerprint(plan),
            planning_status="draft",
            blocking=len(plan["blockers"])
            + sum(
                g["intent_id"] in {i["id"] for i in plan["intents"] if i["priority"] == "required"}
                for g in plan["execution"]["gaps"]
            ),
        )
        return run
    finally:
        if run["planning_status"] == "running":
            run["planning_status"] = "failed"
        save()


def _analysis_call(base, key, model, system, user, *, on_usage, disable_thinking=False):
    return call_draft_llm(
        base,
        key,
        model,
        system,
        user,
        on_usage=on_usage,
        on_content=lambda text: on_usage({"_content": text}),
        disable_thinking=disable_thinking,
    )


def cmd_analyze(args):
    if args.from_run:
        if (
            args.debug
            or (args.summary and args.report)
            or args.plan
            or args.goal
            or args.requirement
            or args.min_saving_pct is not None
            or args.max_tasks is not None
        ):
            raise ConfigError("离线查看不支持重新规划或修改目标")
        views = load_analysis_views(Path(args.from_run))
        print(fio.dumps_json(views[0]) if args.summary else render_report(*views), end="")
        return 0
    pack = load_pack_from_args(args)
    options = {}
    if args.plan:
        meta = pack.meta_llm
        model = (args.analysis_model if args.analysis_model is not None else meta.reflect_model).strip()
        key = pack.host.llm_api_key or os.getenv(meta.api_key_env) or os.getenv("OPENAI_API_KEY")
        base = os.getenv(meta.api_base_env) or meta.default_api_base
        if not key or not base or not model:
            raise ConfigError("评测规划需要模型地址、凭据和模型")
        options = {
            "model": model,
            "call": partial(_analysis_call, base, key, model, disable_thinking=args.no_thinking),
            "assessment_catalog": strategy_catalog(pack.pack_dir, []),
        }
    elif args.max_tasks is not None:
        raise ConfigError("--max-tasks 需要 --plan")
    try:
        source = pack.resolve_upstream_skill_dir(args.skill) / "SKILL.md"
        if source.is_symlink():
            raise ConfigError("不读取符号链接文件")
        output = skill_layout(pack, args.skill).runs_dir / "analysis" / generate_run_id("analysis")
        print(f"[优化目标] {output}", flush=True)
        result = run_analysis(
            fio.read_text(source),
            output,
            skill=args.skill,
            requirements=([args.goal] if args.goal is not None else []) + args.requirement,
            minimum=args.min_saving_pct,
            disable_thinking=args.no_thinking,
            max_calls=args.max_calls,
            max_tokens=args.max_tokens,
            max_tasks=args.max_tasks,
            debug=args.debug,
            **options,
        )
        if args.report:
            fio.write_text(output / "analysis-report.md", render_report(*load_analysis_views(output)))
        if args.summary:
            print(fio.dumps_json(load_analysis_views(output)[0]))
    except OSError as exc:
        raise ExecutionEnvironmentError(f"分析材料或产物读写失败（{type(exc).__name__}）") from None
    if args.plan:
        print(f"[评测规划草案] {output / 'assessment-plan.json'}，{result['blocking']} 项阻塞，未锁版")
    print(f'[目标解析] 0 次模型调用。离线查看：skill-rsi analyze --from-run "{output}"')
    return 0
