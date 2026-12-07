"""Built-in L4 DiagnosisGuidedRewriter: targeted single-round skill optimization from dev diagnosis."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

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


class DiagnosisGuidedRewriter:
    """Built-in L4 SkillOptimizerStrategy consuming `dev` diagnosis.json for targeted edits."""

    name = "builtin-diagnosis-rewriter"

    def __init__(
        self,
        *,
        reflect_model: str = "deepseek-reasoner",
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
        failed_tasks = list(ability.get("failed_tasks") or [])
        spike_warnings = list(tokens.get("spike_warnings") or [])

        editable_files = list_editable_files(src_dir)
        refs_section = format_editable_references(src_dir)
        refs_block = f"\n=== 可编辑参考文档（references/*.md） ===\n{refs_section}\n" if refs_section else ""
        fm_guard = "、保留原有 YAML frontmatter 块（严禁改动 name 与 description）" if lock_fm else ""
        char_cap = eff_budget if eff_budget is not None else (base_chars if goal_mode == "prune" else src_chars)
        min_red = float((diag_doc.get("goal") or {}).get("min_token_reduction_pct") or 5.0)
        pass_rate_val = float(ability.get("overall_pass_rate") or 0.0)
        prune_hint = ""
        if goal_mode == "prune":
            prune_hint = (
                f"\n精简目标（重要）：要求总物理 Token 净降幅 >= {min_red:.1f}% 且总字符数严格低于 {char_cap}。"
                f"当前通过率={'100%' if pass_rate_val >= 0.999 else f'{pass_rate_val:.1%}'}，"
                "请勿只做微调：优先删除冗余 Mermaid 流程图、合并重复说明段落与啰嗦示例表、"
                "简化导致低效 `--help`/`--version` 探测的繁琐前置指令，建议将总字符数实质性压低 15%–30%（同时保留全部必留词条与禁止越界硬规则）。"
            )

        user_prompt = (
            f"技能名称：{skill}\n"
            f"目标模式：{goal_mode} | 路由建议：{routing_hint}\n"
            f"当前版本字符数：{src_chars}（原版字符数：{base_chars}，本次上限：{char_cap}）{prune_hint}\n"
            f"单轮编辑预算：优先输出 `edits` 局部补丁列表（最多 {max_edits} 处），"
            f"可编辑文件：{json.dumps(editable_files, ensure_ascii=False)}{fm_guard}；\n"
            f"必留词条（必须全部保留）：{json.dumps(anchors, ensure_ascii=False)}\n\n"
            f"=== 开发集诊断摘要 ===\n"
            f"- 通过率：{ability.get('overall_pass_rate')}\n"
            f"- 失败任务：{json.dumps(failed_tasks, ensure_ascii=False)}\n"
            f"- 物理 Token 变化：delta_total_pct={tokens.get('delta_total_pct')}, "
            f"delta_task_avg_pct={tokens.get('delta_task_avg_pct')}\n"
            f"- 高开销告警：{json.dumps(spike_warnings, ensure_ascii=False)}\n"
            f"- 低效工具调用：{json.dumps(te.get('wasted_by_rule') or {}, ensure_ascii=False)}\n\n"
            f"=== 当前 SKILL.md ===\n{read_skill_md(src_dir)}\n"
            f"{refs_block}"
        )

        ref_out, ref_tok = reflect_fn(base_url, api_key, reflect_model, REFLECT_SYSTEM_PROMPT, user_prompt)
        locked_fm = extract_frontmatter(read_skill_md(src_dir)) if lock_fm else None

        with tempfile.TemporaryDirectory() as tmp:
            stage_dir = Path(tmp) / revision
            edits_list = ref_out.get("edits")
            if edits_list:
                ok, modified_files, patch_err = apply_bounded_edits(src_dir, stage_dir, edits_list, max_edits=max_edits)
                if not ok:
                    raise ValueError(f"定向补丁应用失败：{patch_err}")
                edit_mode = "patch"
            elif ref_out.get("skill_md"):
                materialize_candidate(src_dir, stage_dir, str(ref_out["skill_md"]))
                modified_files = ["SKILL.md"]
                edit_mode = "full"
            else:
                raise ValueError("反思模型未返回有效 edits 或 skill_md")

            sg_ok, cand_chars, _, missing, sg_reason = validate_candidate_static_gate(
                stage_dir,
                orig_dir,
                anchors,
                locked_frontmatter=locked_fm,
                goal_mode=goal_mode,
                max_chars_budget=eff_budget,
            )
            if not sg_ok:
                raise ValueError(f"定向改写未通过静态门：{sg_reason}")

            if out_cand_dir.exists():
                shutil.rmtree(out_cand_dir)
            shutil.copytree(stage_dir, out_cand_dir)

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
        (out_cand_dir / "CHANGELOG.md").write_text("\n".join(changelog) + "\n", encoding="utf-8")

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
            },
        )
