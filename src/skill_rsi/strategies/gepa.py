#!/usr/bin/env python3
"""GEPA (Genetic-Pareto Reflective Evolution) optimizer orchestrator."""

from __future__ import annotations

import difflib
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from skill_rsi.core.defaults import DEFAULT_META_MODEL
from skill_rsi.evaluation.static_gate import measure_skill_text

from .pareto import (
    CandidateNode,
    compute_pareto_frontier,
    extract_avg_physical_tokens,
    find_complementary_merge_pair,
    pick_best_candidate,
    sample_pareto_parent,
    select_minibatch,
)
from .patcher import (
    EXCLUDED_DIRS,
    apply_bounded_edits,
    copy_skill_tree,
    extract_frontmatter,
    is_allowed_edit_path,
    list_editable_files,
    materialize_candidate,
    normalize_edit_path,
    read_skill_md,
    validate_candidate_static_gate,
)
from .protocol import OptimizedCandidateResult
from .reflector import (
    MERGE_SYSTEM_PROMPT,
    REFLECT_SYSTEM_PROMPT,
    build_diagnostic_feedback,
    call_reflector_llm,
    format_editable_references,
    format_replies_summary,
    parse_llm_json,
    read_task_instruction,
)

# Backwards-compatible internal aliases for existing tests and callers
_read_skill_md = read_skill_md
_copy_skill_tree = copy_skill_tree
_materialize_candidate = materialize_candidate
_list_editable_files = list_editable_files
_is_allowed_edit_path = is_allowed_edit_path
_normalize_edit_path = normalize_edit_path
_read_task_instruction = read_task_instruction
_format_replies_summary = format_replies_summary
_extract_avg_physical_tokens = extract_avg_physical_tokens
_format_editable_references = format_editable_references

__all__ = [
    "EXCLUDED_DIRS",
    "REFLECT_SYSTEM_PROMPT",
    "MERGE_SYSTEM_PROMPT",
    "CandidateNode",
    "extract_frontmatter",
    "apply_bounded_edits",
    "validate_candidate_static_gate",
    "compute_pareto_frontier",
    "sample_pareto_parent",
    "select_minibatch",
    "find_complementary_merge_pair",
    "parse_llm_json",
    "call_reflector_llm",
    "build_diagnostic_feedback",
    "pick_best_candidate",
    "run_gepa_evolution",
    "GepaSkillOptimizer",
]


def run_gepa_evolution(
    skill_name: str,
    orig_dir: Path,
    dev_exec_suite: Path,
    required_anchors: list[str],
    work_dir: Path,
    out_cand_dir: Path,
    run_id: str,
    reflect_model: str,
    base_url: str,
    api_key: str,
    seed_cand_dir: Path | None = None,
    max_rounds: int = 4,
    minibatch_size: int = 2,
    concurrent: int = 4,
    seed: int = 42,
    seed_summary_path: Path | None = None,
    diagnosis_path: Path | None = None,
    lock_frontmatter: bool = True,
    max_edits: int = 3,
    eval_kwargs: dict[str, Any] | None = None,
    eval_fn: Any = None,
    reflect_fn: Any = call_reflector_llm,
) -> dict[str, Any]:
    if eval_fn is None:
        raise ValueError("必须由上层编排器通过 eval_fn 注入开发集执行评测回调（L4 策略层禁止直接调起容器）")

    if diagnosis_path is not None and diagnosis_path.is_file():
        diag_doc = json.loads(diagnosis_path.read_text(encoding="utf-8-sig"))
        if diag_doc.get("split") != "dev":
            raise PermissionError(
                f"禁止使用非开发集诊断文件运行 GEPA: split={diag_doc.get('split')!r} ({diagnosis_path})"
            )

    rng = random.Random(seed)
    all_tasks = sorted(p.name for p in dev_exec_suite.iterdir() if p.is_dir() and (p / "task.toml").is_file())
    if not all_tasks:
        raise RuntimeError(f"开发集执行目录中未找到任务: {dev_exec_suite}")

    work_dir.mkdir(parents=True, exist_ok=True)
    jobs_dir = work_dir / "jobs"
    cands_dir = work_dir / "candidates"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    cands_dir.mkdir(parents=True, exist_ok=True)

    base_stats = measure_skill_text(orig_dir)
    base_chars = int(base_stats["total_chars"])

    seed_src_dir = seed_cand_dir if (seed_cand_dir is not None and seed_cand_dir.is_dir()) else orig_dir
    is_custom_seed = seed_src_dir != orig_dir
    seed_label = f"seed-{seed_src_dir.name}" if is_custom_seed else "seed-original"
    seed_dir = cands_dir / seed_label
    materialize_candidate(seed_src_dir, seed_dir, read_skill_md(seed_src_dir))

    locked_fm = extract_frontmatter(read_skill_md(seed_dir)) if lock_frontmatter else None
    sg_seed_ok, seed_chars, _, _, sg_seed_reason = validate_candidate_static_gate(
        seed_dir, orig_dir, required_anchors, locked_frontmatter=locked_fm
    )
    if not sg_seed_ok:
        raise RuntimeError(f"初始种子候选 ({seed_src_dir}) 未通过静态门：{sg_seed_reason}")

    extra_eval_kw = dict(eval_kwargs or {})
    if seed_summary_path is not None and seed_summary_path.is_file():
        seed_sum = json.loads(seed_summary_path.read_text(encoding="utf-8-sig"))
        seed_sum_path = seed_summary_path
    else:
        seed_sum = eval_fn(
            skill_name,
            orig_dir,
            dev_exec_suite,
            seed_dir if is_custom_seed else None,
            f"{run_id}-{seed_label}",
            jobs_dir,
            None,
            concurrent,
            **extra_eval_kw,
        )
        seed_sum_path = Path(seed_sum["_summary_path"])

    seed_node = CandidateNode(
        cand_id=seed_label,
        skill_dir=seed_dir,
        parent_id=None,
        generation=0,
        total_chars=seed_chars,
        task_scores={t: float((seed_sum.get("tasks") or {}).get(t, {}).get("pass_rate", 0.0)) for t in all_tasks},
        overall_pass_rate=float(seed_sum.get("overall_pass_rate", 0.0)),
        avg_cost_usd=seed_sum.get("avg_cost_usd"),
        avg_physical_tokens=extract_avg_physical_tokens(seed_sum),
        tool_efficiency_score=(seed_sum.get("tool_efficiency") or {}).get("score"),
        summary_path=seed_sum_path,
        diagnosis=f"初始种子（{seed_label}）",
        changes_summary="未修改",
    )

    population: list[CandidateNode] = [seed_node]
    history_log: list[dict[str, Any]] = []
    failed_hypotheses: list[str] = []
    tot_ref_prompt = 0
    tot_ref_comp = 0

    print(
        f"[GEPA_INIT] skill={skill_name} seed={seed_label} tasks={len(all_tasks)} "
        f"seed_pass={seed_node.overall_pass_rate:.1%} seed_chars={seed_chars}/{base_chars} "
        f"max_rounds={max_rounds} minibatch={minibatch_size}"
    )

    for r in range(1, max_rounds + 1):
        frontier = compute_pareto_frontier(population, all_tasks)
        cand_id = f"gen-{r:02d}"
        cand_dir = cands_dir / cand_id

        merge_pair = find_complementary_merge_pair(frontier, all_tasks) if (r >= 2 and r % 2 == 0) else None
        is_merge = merge_pair is not None

        if is_merge:
            a, b = merge_pair
            minibatch = all_tasks[:]
            parent_ref = a if a.overall_pass_rate >= b.overall_pass_rate else b
            other_seed_chars = seed_chars - len(read_skill_md(seed_dir))
            user_prompt = (
                f"技能名称：{skill_name}\n"
                f"字符数硬上限（含配套文件，对比上游原版）：{base_chars} 字符（当前种子总字符数 {seed_chars}，其中非 SKILL.md 配套文件占 {other_seed_chars} 字符）\n"
                f"必留词条（必须全部保留）：{json.dumps(required_anchors, ensure_ascii=False)}\n\n"
                f"=== 共同祖先（{seed_node.cand_id}，通过率 {seed_node.overall_pass_rate:.1%}，总字数 {seed_node.total_chars}） ===\n"
                f"{read_skill_md(seed_dir)}\n\n"
                f"=== 分支 A（{a.cand_id}，通过率 {a.overall_pass_rate:.1%}，总字数 {a.total_chars}，各题 {a.task_scores}） ===\n"
                f"{read_skill_md(a.skill_dir)}\n\n"
                f"=== 分支 B（{b.cand_id}，通过率 {b.overall_pass_rate:.1%}，总字数 {b.total_chars}，各题 {b.task_scores}） ===\n"
                f"{read_skill_md(b.skill_dir)}\n"
            )
            sys_prompt = MERGE_SYSTEM_PROMPT
            parent_ids = [a.cand_id, b.cand_id]
        else:
            parent_ref = sample_pareto_parent(frontier, all_tasks, rng)
            minibatch = select_minibatch(parent_ref, all_tasks, min(minibatch_size, len(all_tasks)), rng)
            assert parent_ref.summary_path is not None
            diag_fb = build_diagnostic_feedback(parent_ref.summary_path, minibatch, dev_exec_suite)
            prior_fail_txt = "\n".join(f"- {h}" for h in failed_hypotheses[-5:]) if failed_hypotheses else "无"
            other_chars = parent_ref.total_chars - len(read_skill_md(parent_ref.skill_dir))
            soft_cap_total = min(int(base_chars * 0.85), max(seed_chars, int(base_chars * 0.55)))
            target_chars_hint = max(1200, soft_cap_total - other_chars)
            fm_guard = "、保留原有 YAML frontmatter 块（严禁改动 name 与 description）" if locked_fm else ""
            editable_files = list_editable_files(parent_ref.skill_dir)
            refs_section = format_editable_references(parent_ref.skill_dir)
            refs_block = (
                f"\n=== 可编辑参考文档（references/*.md） ===\n{refs_section}\n"
                if refs_section
                else ""
            )
            user_prompt = (
                f"技能名称：{skill_name}\n"
                f"当前父代：{parent_ref.cand_id}（全量 dev 通过率 {parent_ref.overall_pass_rate:.1%}，总字符数 {parent_ref.total_chars}，原版上限 {base_chars}）\n"
                f"硬性限制：改写后总字符数不得超过 {base_chars}（当前配套非 SKILL.md 文件占 {other_chars} 字符，建议 SKILL.md 控制在 {target_chars_hint} 字符以内，保留已有的按需加载条件{fm_guard}并精准修好错题）；\n"
                f"单轮编辑预算：优先输出 `edits` 局部补丁列表（最多 {max_edits} 处），可编辑文件：{json.dumps(editable_files, ensure_ascii=False)}；\n"
                f"必留词条（必须全部出现在文本中）：{json.dumps(required_anchors, ensure_ascii=False)}\n\n"
                f"=== 既往失败教训（避免重复犯错） ===\n{prior_fail_txt}\n\n"
                f"=== 当前父代 SKILL.md ===\n{read_skill_md(parent_ref.skill_dir)}\n"
                f"{refs_block}\n"
                f"=== 本轮抽样 Minibatch 诊断反馈（{minibatch}） ===\n{diag_fb}\n"
            )
            sys_prompt = REFLECT_SYSTEM_PROMPT
            parent_ids = [parent_ref.cand_id]

        try:
            ref_out, ref_tok = reflect_fn(base_url, api_key, reflect_model, sys_prompt, user_prompt)
            tot_ref_prompt += ref_tok["prompt_tokens"]
            tot_ref_comp += ref_tok["completion_tokens"]
        except Exception as exc:
            msg = f"轮次 {r} 反思生成异常：{exc}"
            failed_hypotheses.append(msg)
            history_log.append({"round": r, "cand_id": cand_id, "status": "reflect_error", "reason": str(exc)})
            print(f"[GEPA_R{r}] REFLECT_ERROR: {exc}")
            continue

        edits_list = ref_out.get("edits")
        edit_mode = "patch" if edits_list else "full"
        modified_files: list[str] = ["SKILL.md"]
        if edits_list:
            patch_ok, modified_files, patch_reason = apply_bounded_edits(
                parent_ref.skill_dir, cand_dir, edits_list, max_edits=max_edits
            )
            if not patch_ok:
                failed_hypotheses.append(f"{cand_id} 局部补丁应用失败：{patch_reason}")
                history_log.append({
                    "round": r,
                    "cand_id": cand_id,
                    "parent": parent_ids,
                    "mode": "merge" if is_merge else "mutate",
                    "edit_mode": edit_mode,
                    "status": "rejected_patch_error",
                    "reason": patch_reason,
                    "diagnosis": ref_out["diagnosis"],
                    "changes_summary": ref_out["changes_summary"],
                })
                print(f"[GEPA_R{r}] REJECTED_PATCH_ERROR ({cand_id}): {patch_reason}")
                continue
        else:
            materialize_candidate(parent_ref.skill_dir, cand_dir, str(ref_out["skill_md"]))

        sg_ok, c_chars, _, _, sg_reason = validate_candidate_static_gate(
            cand_dir, orig_dir, required_anchors, locked_frontmatter=locked_fm
        )
        if not sg_ok:
            failed_hypotheses.append(f"{cand_id} 未过静态门：{sg_reason}")
            history_log.append({
                "round": r,
                "cand_id": cand_id,
                "parent": parent_ids,
                "mode": "merge" if is_merge else "mutate",
                "edit_mode": edit_mode,
                "modified_files": modified_files,
                "status": "rejected_static_gate",
                "chars": c_chars,
                "reason": sg_reason,
                "diagnosis": ref_out["diagnosis"],
                "changes_summary": ref_out["changes_summary"],
            })
            print(f"[GEPA_R{r}] REJECTED_STATIC_GATE ({cand_id}): {sg_reason}")
            continue

        if not is_merge and len(minibatch) < len(all_tasks):
            mb_sum = eval_fn(
                skill_name,
                orig_dir,
                dev_exec_suite,
                cand_dir,
                f"{run_id}-{cand_id}-mb",
                jobs_dir,
                minibatch,
                min(concurrent, len(minibatch)),
                **extra_eval_kw,
            )
            parent_mb_score = sum(parent_ref.task_scores.get(t, 0.0) for t in minibatch) / len(minibatch)
            cand_mb_score = float(mb_sum.get("overall_pass_rate", 0.0))
            improved = cand_mb_score > parent_mb_score + 1e-9
            shorter_at_perfect = cand_mb_score >= 1.0 and parent_mb_score >= 1.0 and c_chars < parent_ref.total_chars
            if not (improved or shorter_at_perfect):
                msg = (
                    f"{cand_id} 在 minibatch {minibatch} 未提升（{parent_mb_score:.1%} -> {cand_mb_score:.1%}，"
                    f"字数 {parent_ref.total_chars} -> {c_chars}）；改动：{ref_out['changes_summary']}"
                )
                failed_hypotheses.append(msg)
                history_log.append({
                    "round": r,
                    "cand_id": cand_id,
                    "parent": parent_ids,
                    "mode": "mutate",
                    "edit_mode": edit_mode,
                    "modified_files": modified_files,
                    "minibatch": minibatch,
                    "status": "rejected_minibatch",
                    "parent_mb_rate": round(parent_mb_score, 4),
                    "cand_mb_rate": round(cand_mb_score, 4),
                    "chars": c_chars,
                    "diagnosis": ref_out["diagnosis"],
                    "changes_summary": ref_out["changes_summary"],
                })
                print(f"[GEPA_R{r}] REJECTED_MINIBATCH ({cand_id}): {parent_mb_score:.1%} -> {cand_mb_score:.1%}")
                continue
            print(f"[GEPA_R{r}] MINIBATCH_PASS ({cand_id}): {parent_mb_score:.1%} -> {cand_mb_score:.1%}, 晋级全量 dev")

        full_sum = eval_fn(
            skill_name,
            orig_dir,
            dev_exec_suite,
            cand_dir,
            f"{run_id}-{cand_id}-full",
            jobs_dir,
            None,
            concurrent,
            **extra_eval_kw,
        )
        full_sum_path = Path(full_sum["_summary_path"])
        node = CandidateNode(
            cand_id=cand_id,
            skill_dir=cand_dir,
            parent_id=parent_ref.cand_id,
            merged_from=parent_ids if is_merge else [],
            generation=r,
            total_chars=c_chars,
            task_scores={t: float((full_sum.get("tasks") or {}).get(t, {}).get("pass_rate", 0.0)) for t in all_tasks},
            overall_pass_rate=float(full_sum.get("overall_pass_rate", 0.0)),
            avg_cost_usd=full_sum.get("avg_cost_usd"),
            avg_physical_tokens=extract_avg_physical_tokens(full_sum),
            tool_efficiency_score=(full_sum.get("tool_efficiency") or {}).get("score"),
            summary_path=full_sum_path,
            diagnosis=ref_out["diagnosis"],
            changes_summary=ref_out["changes_summary"],
        )
        population.append(node)

        if is_merge:
            a, b = merge_pair
            ref_scores = {t: max(a.task_scores.get(t, 0.0), b.task_scores.get(t, 0.0)) for t in all_tasks}
        else:
            ref_scores = parent_ref.task_scores
        regressed_tasks = [t for t in all_tasks if node.task_scores.get(t, 0.0) < ref_scores.get(t, 0.0) - 1e-9]
        improved_tasks = [t for t in all_tasks if node.task_scores.get(t, 0.0) > ref_scores.get(t, 0.0) + 1e-9]

        if regressed_tasks:
            reg_details: list[str] = []
            for rt in regressed_tasks:
                rt_trials = ((full_sum.get("tasks") or {}).get(rt) or {}).get("trials") or []
                rt_contracts = (rt_trials[0].get("contracts") or {}) if rt_trials else {}
                bad_c = [k for k, v in sorted(rt_contracts.items()) if float(v) < 1.0]
                reg_details.append(f"{rt}(失败项:{bad_c})" if bad_c else rt)
            failed_hypotheses.append(
                f"{cand_id} 在全量 dev 引发回归（通过率 {parent_ref.overall_pass_rate:.1%} -> {node.overall_pass_rate:.1%}；"
                f"退化题：{', '.join(reg_details)}；改进题：{improved_tasks or '无'}）；改动：{node.changes_summary}"
            )
        elif (
            not is_merge
            and node.overall_pass_rate <= parent_ref.overall_pass_rate + 1e-9
            and node.total_chars >= parent_ref.total_chars
        ):
            failed_hypotheses.append(
                f"{cand_id} 在全量 dev 无净收益（通过率 {parent_ref.overall_pass_rate:.1%} -> {node.overall_pass_rate:.1%}，"
                f"字数 {parent_ref.total_chars} -> {node.total_chars}）；改动：{node.changes_summary}"
            )

        history_log.append({
            "round": r,
            "cand_id": cand_id,
            "parent": parent_ids,
            "mode": "merge" if is_merge else "mutate",
            "edit_mode": edit_mode,
            "modified_files": modified_files,
            "minibatch": minibatch,
            "status": "evaluated_full",
            "overall_pass_rate": node.overall_pass_rate,
            "chars": node.total_chars,
            "avg_cost_usd": node.avg_cost_usd,
            "tool_efficiency_score": node.tool_efficiency_score,
            "task_scores": node.task_scores,
            "regressed_tasks": regressed_tasks,
            "improved_tasks": improved_tasks,
            "diagnosis": node.diagnosis,
            "changes_summary": node.changes_summary,
        })
        print(
            f"[GEPA_R{r}] FULL_DEV ({cand_id}): pass={node.overall_pass_rate:.1%} "
            f"chars={node.total_chars}/{base_chars} cost=${node.avg_cost_usd or 0:.5f} "
            f"tool_eff={node.tool_efficiency_score}"
        )

    final_frontier = compute_pareto_frontier(population, all_tasks)
    winner = pick_best_candidate(final_frontier)

    copy_skill_tree(winner.skill_dir, out_cand_dir)
    changelog = [
        f"# GEPA Evolution Summary (`{run_id}`)",
        "",
        f"- 目标技能：`{skill_name}`",
        f"- 初始种子：`{seed_node.cand_id}`（总字数 `{seed_chars}`，原版总字数 `{base_chars}`）",
        f"- 反思模型：`{reflect_model}`",
        f"- 胜出候选：`{winner.cand_id}`（种子通过率 `{seed_node.overall_pass_rate:.1%}` → 胜出通过率 `{winner.overall_pass_rate:.1%}`）",
        f"- 字符数：原版 `{base_chars}` / 种子 `{seed_chars}` → 胜出 `{winner.total_chars}`（相对原版 `{(winner.total_chars - base_chars) / base_chars * 100.0:+.1f}%`）",
        f"- 诊断与改动：{winner.diagnosis} / {winner.changes_summary}",
    ]
    (out_cand_dir / "CHANGELOG.md").write_text("\n".join(changelog) + "\n", encoding="utf-8")

    diff_chunks: list[str] = []
    all_editable = sorted(set(list_editable_files(seed_dir)) | set(list_editable_files(out_cand_dir)))
    for rel in all_editable:
        seed_f = seed_dir / rel
        win_f = out_cand_dir / rel
        old_lines = seed_f.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True) if seed_f.is_file() else []
        new_lines = win_f.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True) if win_f.is_file() else []
        file_diff = "".join(
            difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile=f"{seed_node.cand_id}/{skill_name}/{rel}",
                tofile=f"{run_id}/{skill_name}/{rel}",
            )
        )
        if file_diff:
            diff_chunks.append(file_diff)
    (work_dir / "winner.SKILL.md.diff").write_text("".join(diff_chunks), encoding="utf-8")

    trace_doc = {
        "run_id": run_id,
        "skill": skill_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "reflect_model": reflect_model,
        "max_rounds": max_rounds,
        "minibatch_size": minibatch_size,
        "max_edits": max_edits,
        "original_chars": base_chars,
        "seed": {
            "cand_id": seed_node.cand_id,
            "overall_pass_rate": seed_node.overall_pass_rate,
            "total_chars": seed_node.total_chars,
            "avg_physical_tokens": seed_node.avg_physical_tokens,
            "avg_cost_usd": seed_node.avg_cost_usd,
            "tool_efficiency_score": seed_node.tool_efficiency_score,
            "task_scores": seed_node.task_scores,
        },
        "winner": {
            "cand_id": winner.cand_id,
            "overall_pass_rate": winner.overall_pass_rate,
            "total_chars": winner.total_chars,
            "delta_chars_pct": round((winner.total_chars - base_chars) / base_chars * 100.0, 1),
            "avg_physical_tokens": winner.avg_physical_tokens,
            "avg_cost_usd": winner.avg_cost_usd,
            "tool_efficiency_score": winner.tool_efficiency_score,
            "task_scores": winner.task_scores,
            "diagnosis": winner.diagnosis,
            "changes_summary": winner.changes_summary,
        },
        "pareto_frontier": [
            {
                "cand_id": n.cand_id,
                "overall_pass_rate": n.overall_pass_rate,
                "total_chars": n.total_chars,
                "avg_physical_tokens": n.avg_physical_tokens,
                "avg_cost_usd": n.avg_cost_usd,
                "tool_efficiency_score": n.tool_efficiency_score,
            }
            for n in final_frontier
        ],
        "reflector_usage": {
            "prompt_tokens": tot_ref_prompt,
            "completion_tokens": tot_ref_comp,
        },
        "failed_hypotheses": list(failed_hypotheses),
        "history": history_log,
    }
    (work_dir / "evolution_trace.json").write_text(json.dumps(trace_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[GEPA_DONE] winner={winner.cand_id} pass={seed_node.overall_pass_rate:.1%}->{winner.overall_pass_rate:.1%} "
        f"chars={base_chars}->{winner.total_chars} out={out_cand_dir}"
    )
    return trace_doc


class GepaSkillOptimizer:
    """Built-in L4 SkillOptimizerStrategy wrapping `run_gepa_evolution`."""

    name = "builtin-gepa"

    def optimize(
        self,
        *,
        skill: str,
        orig_dir: Path,
        out_cand_dir: Path,
        revision: str,
        diagnosis_path: Path | None = None,
        seed_cand_dir: Path | None = None,
        extra: dict[str, Any] | None = None,
    ) -> OptimizedCandidateResult:
        opts = dict(extra or {})
        if diagnosis_path is not None and diagnosis_path.is_file():
            diag_doc = json.loads(diagnosis_path.read_text(encoding="utf-8-sig"))
            if diag_doc.get("split") != "dev":
                raise PermissionError(
                    f"禁止使用非开发集诊断产物优化候选技能: split={diag_doc.get('split')!r} ({diagnosis_path})"
                )
        trace = run_gepa_evolution(
            skill_name=skill,
            orig_dir=orig_dir,
            dev_exec_suite=Path(opts["dev_exec_suite"]),
            required_anchors=list(opts.get("required_anchors") or []),
            work_dir=Path(opts["work_dir"]),
            out_cand_dir=out_cand_dir,
            run_id=revision,
            reflect_model=str(opts.get("reflect_model") or DEFAULT_META_MODEL),
            base_url=str(opts["base_url"]),
            api_key=str(opts["api_key"]),
            seed_cand_dir=seed_cand_dir,
            max_rounds=int(opts.get("max_rounds", 4)),
            minibatch_size=int(opts.get("minibatch_size", 2)),
            concurrent=int(opts.get("concurrent", 4)),
            seed=int(opts.get("seed", 42)),
            seed_summary_path=opts.get("seed_summary_path"),
            diagnosis_path=diagnosis_path,
            lock_frontmatter=bool(opts.get("lock_frontmatter", True)),
            max_edits=int(opts.get("max_edits", 3)),
            eval_kwargs=opts.get("eval_kwargs"),
            eval_fn=opts.get("eval_fn"),
            reflect_fn=opts.get("reflect_fn") or call_reflector_llm,
        )
        return OptimizedCandidateResult(
            skill=skill,
            revision=revision,
            candidate_dir=out_cand_dir,
            strategy_name=self.name,
            changes_summary=str((trace.get("winner") or {}).get("changes_summary") or ""),
            metadata=trace,
        )
