"""Built-in L4 DiagnosisGuidedRewriter: targeted single-round skill optimization from dev diagnosis."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.defaults import DEFAULT_META_MODEL
from skill_rsi.evaluation.static_gate import measure_skill_text

from .patcher import (
    apply_bounded_edits,
    extract_frontmatter,
    list_editable_files,
    materialize_candidate,
    read_skill_md,
    validate_candidate_static_gate,
)
from .protocol import OptimizedCandidateResult
from .reflector import REFLECT_SYSTEM_PROMPT, call_reflector_llm, format_editable_references


def _extract_dev_judge_feedback(diag_doc: dict[str, Any], dev_judge_path: Path | None) -> list[dict[str, Any]]:
    """Extract dev-only anonymous judge regression reasons, blocking any holdout reference."""
    judge_doc: dict[str, Any] = {}
    if dev_judge_path is not None and dev_judge_path.is_file():
        judge_doc = json.loads(dev_judge_path.read_text(encoding="utf-8-sig"))
    elif isinstance(diag_doc.get("dev_judge"), dict):
        judge_doc = dict(diag_doc.get("dev_judge") or {})
    if not judge_doc:
        return []

    check_ids: list[str] = [
        *[str(t) for t in (judge_doc.get("tasks_filter") or [])],
        *[str(t) for t in (judge_doc.get("reproducible_regressions") or [])],
        *[str(p.get("task") or "") for p in (judge_doc.get("pairs") or []) if isinstance(p, dict)],
    ]
    for tid in check_ids:
        if tid.lower().startswith("holdout"):
            raise PermissionError(f"安全拦截：改写器严禁消费含留出集任务 ({tid!r}) 的评审结果")

    regs = [str(r) for r in (judge_doc.get("reproducible_regressions") or []) if str(r).strip()]
    if not regs:
        return []

    reasons_by_task: dict[str, list[str]] = {}
    pre_reasons = judge_doc.get("regression_reasons")
    if isinstance(pre_reasons, dict):
        for tname, rlist in pre_reasons.items():
            if isinstance(rlist, list):
                reasons_by_task[str(tname)] = [str(x)[:200] for x in rlist[:3] if str(x).strip()]

    for pair in judge_doc.get("pairs") or []:
        if not isinstance(pair, dict) or pair.get("winner") != "original":
            continue
        tname = str(pair.get("task") or "")
        reason = str(pair.get("reason") or "").strip()
        if tname in regs and reason:
            reasons_by_task.setdefault(tname, [])
            if len(reasons_by_task[tname]) < 3:
                reasons_by_task[tname].append(reason[:200])

    return [{"task": tname, "reasons": reasons_by_task.get(tname, [])} for tname in regs]


class DiagnosisGuidedRewriter:
    """Built-in L4 SkillOptimizerStrategy consuming `dev` diagnosis.json for targeted edits."""

    name = "builtin-diagnosis-rewriter"

    def __init__(
        self,
        *,
        reflect_model: str = DEFAULT_META_MODEL,
        base_url: str = "",
        api_key: str = "",
        max_edits: int = 5,
        lock_frontmatter: bool = True,
        reflect_fn: Any = call_reflector_llm,
    ) -> None:
        self.reflect_model = reflect_model
        self.base_url = base_url
        self.api_key = api_key
        self.max_edits = max_edits
        self.lock_frontmatter = lock_frontmatter
        self.reflect_fn = reflect_fn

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
        diag_doc: dict[str, Any] = {}
        if diagnosis_path is not None:
            if not diagnosis_path.is_file():
                raise FileNotFoundError(f"未找到诊断文件: {diagnosis_path}")
            diag_doc = json.loads(diagnosis_path.read_text(encoding="utf-8-sig"))
            if diag_doc.get("split") != "dev":
                raise PermissionError(
                    f"安全拦截：诊断驱动改写器仅允许消费开发集诊断 (split='dev')，实际为 {diag_doc.get('split')!r}"
                )

        src_dir = seed_cand_dir if (seed_cand_dir is not None and seed_cand_dir.is_dir()) else orig_dir
        base_stats = measure_skill_text(orig_dir)
        base_chars = int(base_stats["total_chars"])
        src_stats = measure_skill_text(src_dir)
        src_chars = int(src_stats["total_chars"])

        goal_mode = str(opts.get("goal_mode") or (diag_doc.get("goal") or {}).get("goal_mode") or "prune")
        max_chars_budget = opts.get("max_chars_budget")
        if max_chars_budget is None:
            max_chars_budget = (diag_doc.get("goal") or {}).get("max_chars_budget")
        eff_budget = int(max_chars_budget) if max_chars_budget is not None else None
        anchors = list(opts.get("required_anchors") or [])
        lock_fm = bool(opts.get("lock_frontmatter", self.lock_frontmatter))
        max_edits = int(opts.get("max_edits", self.max_edits))
        reflect_fn = opts.get("reflect_fn") or self.reflect_fn
        reflect_model = str(opts.get("reflect_model") or self.reflect_model)
        base_url = str(opts.get("base_url") or self.base_url)
        api_key = str(opts.get("api_key") or self.api_key)

        ability = diag_doc.get("ability") or {}
        tokens = diag_doc.get("tokens") or {}
        te = diag_doc.get("tool_efficiency") or {}
        routing_hint = str(diag_doc.get("routing_hint") or "linear_fix")
        # Forward only known diagnostic fields; raw file/reply previews remain local.
        failed_tasks = [
            {
                **{key: row[key] for key in ("task", "passed", "attempts", "failed_contracts") if key in row},
                "contract_observations": [
                    {key: item[key] for key in ("attempt", "contract", "actual_score", "expected_score") if key in item}
                    for item in (row.get("contract_observations") or []) if isinstance(item, dict)
                ],
            }
            for row in (ability.get("failed_tasks") or [])
            if isinstance(row, dict) and not str(row.get("task") or "").lower().startswith("holdout")
        ]
        spike_warnings = list(tokens.get("spike_warnings") or [])

        raw_dj = opts.get("dev_judge_path")
        dev_judge_path = Path(raw_dj) if raw_dj else None
        dev_judge_feedback = _extract_dev_judge_feedback(diag_doc, dev_judge_path)

        editable_files = list_editable_files(src_dir)
        refs_section = format_editable_references(src_dir)
        refs_block = f"\n=== 可编辑参考文档（references/*.md） ===\n{refs_section}\n" if refs_section else ""
        fm_guard = "、保留原有 YAML frontmatter 块（严禁改动 name 与 description）" if lock_fm else ""
        char_cap = eff_budget if eff_budget is not None else (base_chars if goal_mode == "prune" else src_chars)
        min_red = float((diag_doc.get("goal") or {}).get("min_token_reduction_pct") or 5.0)
        pass_rate_val = float(ability.get("overall_pass_rate") or 0.0)
        prune_hint = ""
        if goal_mode == "prune":
            if dev_judge_feedback and src_chars < int(base_chars * 0.9):
                prune_hint = (
                    f"\n精简与质量平衡目标（关键）：当前版本已比原版缩短至 {src_chars}/{base_chars} 字符"
                    f"（净降 Token 阈值 >= {min_red:.1f}%），但冻结前匿名质量对照（dev-judge）发现定性退化。"
                    f"请优先精准修复下述 dev-judge 退化原因（如补充必需交付/边界约束或避免未确认计划阶段的冗余空字段），"
                    f"总字符数只需继续严格保持低于 {char_cap}（尽量精炼，切勿为再砍字数而删掉关键约束）。"
                )
            else:
                prune_hint = (
                    f"\n精简目标（重要）：要求总物理 Token 净降幅 >= {min_red:.1f}% 且总字符数严格低于 {char_cap}。"
                    f"当前通过率={'100%' if pass_rate_val >= 0.999 else f'{pass_rate_val:.1%}'}，"
                    "请勿只做微调：优先删除冗余 Mermaid 流程图、合并重复说明段落与啰嗦示例表、"
                    "明确引导 Agent 在收到确认后用单条紧凑的 `python3 -c` 命令一次性完成全部解析、脱敏并写出所有目标产物文件（避免先探索目录、反复读写文件或拆分多次脚本调用导致对话轮次膨胀），"
                    "并保持产物结构精炼（仅输出任务/规范必需字段，严禁发明原版未要求的嵌套明细数组或额外字段）；"
                    "建议将总字符数实质性压低 25%–45%（保留全部必留词条与禁止越界硬规则）。"
                )

        judge_block = ""
        if dev_judge_feedback:
            judge_block = (
                "\n=== 冻结前匿名对照退化反馈（dev-judge，必须优先逐条修复） ===\n"
                + json.dumps(dev_judge_feedback, ensure_ascii=False, indent=2)
                + "\n"
            )
        rejected_prompt = str(opts.get("rejected_edits_prompt") or "").strip()
        rejected_block = f"\n{rejected_prompt}\n" if rejected_prompt else ""
        failure_layer = str(opts.get("failure_layer") or "").strip()
        layer_line = f" | 优先失效层：{failure_layer}" if failure_layer else ""

        user_prompt = (
            f"技能名称：{skill}\n"
            f"目标模式：{goal_mode} | 路由建议：{routing_hint}{layer_line}\n"
            f"当前版本字符数：{src_chars}（原版字符数：{base_chars}，本次上限：{char_cap}）{prune_hint}\n"
            f"单轮编辑预算：优先输出 `edits` 局部补丁列表（最多 {max_edits} 处），严禁破坏已通过任务的行为，仅针对失败检查项做最小增量修补；\n"
            f"可编辑文件：{json.dumps(editable_files, ensure_ascii=False)}{fm_guard}；\n"
            f"必留词条（必须全部保留）：{json.dumps(anchors, ensure_ascii=False)}\n\n"
            f"=== 开发集诊断摘要 ===\n"
            f"- 通过率：{ability.get('overall_pass_rate')}\n"
            f"- 失败任务：{json.dumps(failed_tasks, ensure_ascii=False)}\n"
            f"- 物理 Token 变化：delta_total_pct={tokens.get('delta_total_pct')}, "
            f"delta_task_avg_pct={tokens.get('delta_task_avg_pct')}\n"
            f"- 高开销告警：{json.dumps(spike_warnings, ensure_ascii=False)}\n"
            f"- 低效工具调用：{json.dumps(te.get('wasted_by_rule') or {}, ensure_ascii=False)}\n"
            f"{judge_block}{rejected_block}\n"
            f"=== 当前 SKILL.md ===\n{read_skill_md(src_dir)}\n"
            f"{refs_block}"
        )

        ref_out, ref_tok = reflect_fn(base_url, api_key, reflect_model, REFLECT_SYSTEM_PROMPT, user_prompt)
        locked_fm = extract_frontmatter(read_skill_md(src_dir)) if lock_fm else None

        with tempfile.TemporaryDirectory() as tmp:
            stage_dir = Path(tmp) / revision
            last_err = ""
            for attempt_idx in range(2):
                if stage_dir.exists():
                    fio.remove_tree(stage_dir)
                edits_list = ref_out.get("edits")
                if edits_list:
                    ok, modified_files, patch_err = apply_bounded_edits(src_dir, stage_dir, edits_list, max_edits=max_edits)
                    if not ok:
                        last_err = f"定向补丁应用失败：{patch_err}"
                    else:
                        edit_mode = "patch"
                        last_err = ""
                elif ref_out.get("skill_md"):
                    materialize_candidate(src_dir, stage_dir, str(ref_out["skill_md"]))
                    modified_files = ["SKILL.md"]
                    edit_mode = "full"
                    last_err = ""
                else:
                    last_err = "反思模型未返回有效 edits 或 skill_md"

                if not last_err:
                    sg_ok, cand_chars, _, missing, sg_reason = validate_candidate_static_gate(
                        stage_dir,
                        orig_dir,
                        anchors,
                        locked_frontmatter=locked_fm,
                        goal_mode=goal_mode,
                        max_chars_budget=eff_budget,
                    )
                    if sg_ok:
                        break
                    last_err = f"定向改写未通过静态门：{sg_reason}"

                if attempt_idx == 0:
                    retry_prompt = (
                        f"{user_prompt}\n\n"
                        f"=== 上一次提案被静态门拒绝，请立刻修正后重新输出合法 JSON ===\n"
                        f"拒绝原因：{last_err}\n"
                        f"注意：所有必留词条必须逐字出现在 SKILL.md 正文中：{json.dumps(anchors, ensure_ascii=False)}；"
                        f"且总字符数不得超过 {char_cap}。"
                    )
                    ref_out, retry_tok = reflect_fn(base_url, api_key, reflect_model, REFLECT_SYSTEM_PROMPT, retry_prompt)
                    ref_tok = {
                        "prompt_tokens": int(ref_tok.get("prompt_tokens") or 0) + int(retry_tok.get("prompt_tokens") or 0),
                        "completion_tokens": int(ref_tok.get("completion_tokens") or 0) + int(retry_tok.get("completion_tokens") or 0),
                    }
                else:
                    raise ValueError(last_err)

            fio.remove_tree(out_cand_dir)
            fio.copy_tree(stage_dir, out_cand_dir)

        summary_txt = str(ref_out.get("changes_summary") or ref_out.get("diagnosis") or "诊断驱动定向改写")
        changelog = [
            f"# Diagnosis-Guided Revision (`{revision}`)",
            "",
            f"- 技能：`{skill}` (`{goal_mode}`)",
            f"- 诊断结论：{ref_out.get('diagnosis') or '-'}",
            f"- 改动摘要：{summary_txt}",
            f"- 修改文件：{', '.join(modified_files)}（模式：{edit_mode}）",
            f"- 字符数：`{src_chars}` → `{cand_chars}`（原版 `{base_chars}`）",
        ]
        fio.write_text(out_cand_dir / "CHANGELOG.md", "\n".join(changelog) + "\n")

        return OptimizedCandidateResult(
            skill=skill,
            revision=revision,
            candidate_dir=out_cand_dir,
            strategy_name=self.name,
            changes_summary=summary_txt,
            metadata={
                "edit_mode": edit_mode,
                "modified_files": modified_files,
                "cand_chars": cand_chars,
                "base_chars": base_chars,
                "missing_anchors": missing,
                "reflector_usage": ref_tok,
                "dev_judge_regressions": len(dev_judge_feedback),
            },
        )
