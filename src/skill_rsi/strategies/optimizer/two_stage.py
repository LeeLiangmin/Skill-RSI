"""Coarse-to-fine two-stage skill optimizer and causal failure-layer attribution."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio

_FRONTMATTER_RE = re.compile(r"^---\r?\n.*?\r?\n---\r?\n?", re.DOTALL)
_HEADING_RE = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
_DISCLOSURE_KEYWORDS = (
    "example",
    "examples",
    "template",
    "templates",
    "background",
    "reference",
    "appendix",
    "示例",
    "样例",
    "模板",
    "背景",
    "参考",
    "附录",
)
_SLUG_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class BoundedEdit:
    """Single bounded local edit operation on a SKILL.md body (Stage 2)."""

    op: str  # "add" | "delete" | "replace" | "restore"
    target: str = ""
    replacement: str = ""
    hypothesis: str = ""

    def __post_init__(self) -> None:
        if self.op not in {"add", "delete", "replace", "restore"}:
            raise ValueError(f"无效编辑操作: {self.op!r}")


def split_frontmatter(text: str) -> tuple[str, str]:
    """Split YAML frontmatter header from markdown body."""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return "", text
    return match.group(0), text[match.end() :]


def _slugify_heading(title: str, idx: int) -> str:
    ascii_part = _SLUG_RE.sub("-", title.lower()).strip("-")
    return ascii_part or f"section-{idx}"


def diagnose_failure_layer(diagnosis: dict[str, Any]) -> str:
    """Classify the primary failure layer so each iteration targets one causal hypothesis."""
    trig = diagnosis.get("trigger") or {}
    if trig and float(trig.get("overall_pass_rate", 1.0)) < 1.0:
        return "trigger_description"
    ability = diagnosis.get("ability") or {}
    if ability.get("activation_rate") is not None and float(ability["activation_rate"]) < 1.0:
        return "trigger_description"
    failed_contracts = [str(c).lower() for c in (ability.get("failed_contracts") or [])]
    if any("script" in c or "exit_code" in c for c in failed_contracts):
        return "script_bug"
    if diagnosis.get("environment_error"):
        return "host_environment"
    tokens = diagnosis.get("tokens") or {}
    if float(ability.get("overall_pass_rate", 1.0)) < 1.0:
        return "body_decision"
    if tokens.get("cand_chars") and tokens.get("base_chars") and int(tokens["cand_chars"]) > 4000:
        return "missing_reference_disclosure"
    return "body_decision"


def plan_coarse_restructure(
    skill_md_text: str,
    *,
    required_anchors: list[str] | None = None,
    min_section_chars: int = 160,
) -> dict[str, Any]:
    """Stage 1 plan: keep core rules verbatim in SKILL.md and move verbose background/examples to references/."""
    frontmatter, body = split_frontmatter(skill_md_text)
    anchors = [a for a in (required_anchors or []) if a]

    sections: list[tuple[str, str, list[str]]] = []
    cur_level = ""
    cur_title = ""
    cur_lines: list[str] = []

    for line in body.splitlines():
        m = _HEADING_RE.match(line)
        if m:
            if cur_title or cur_lines:
                sections.append((cur_level, cur_title, cur_lines))
            cur_level, cur_title, cur_lines = m.group(1), m.group(2), [line]
        else:
            cur_lines.append(line)
    if cur_title or cur_lines:
        sections.append((cur_level, cur_title, cur_lines))

    kept_blocks: list[str] = []
    extracted_refs: dict[str, str] = {}
    index_rows: list[tuple[str, str]] = []

    for idx, (_lvl, title, lines) in enumerate(sections, start=1):
        block = "\n".join(lines).strip()
        if not block:
            continue
        low_title = title.lower()
        is_extractable = bool(title) and any(k in low_title for k in _DISCLOSURE_KEYWORDS)
        contains_anchor = any(a in block for a in anchors)
        if is_extractable and len(block) >= min_section_chars and not contains_anchor:
            ref_name = f"{_slugify_heading(title, idx)}.md"
            extracted_refs[ref_name] = block + "\n"
            index_rows.append((title, f"references/{ref_name}"))
        else:
            kept_blocks.append(block)

    if index_rows:
        index_lines = ["## 参考资料索引", ""]
        for title, rel_path in index_rows:
            index_lines.append(f"- 处理“{title}”相关细节时读取 `{rel_path}`。")
        kept_blocks.append("\n".join(index_lines))

    new_body = "\n\n".join(kept_blocks).strip() + "\n"
    return {
        "skill_md": frontmatter + new_body,
        "references": extracted_refs,
        "extracted_count": len(extracted_refs),
    }


def apply_coarse_restructure(
    orig_dir: Path,
    out_cand_dir: Path,
    *,
    required_anchors: list[str] | None = None,
    min_section_chars: int = 160,
) -> dict[str, Any]:
    """Execute Stage 1 progressive-disclosure restructure onto `out_cand_dir` without modifying `orig_dir`."""
    fio.remove_tree(out_cand_dir, ignore_errors=True)
    fio.copy_tree(orig_dir, out_cand_dir)
    if (out_cand_dir / "scripts").exists():
        fio.remove_tree(out_cand_dir / "scripts")
    orig_text = fio.read_text(orig_dir / "SKILL.md")
    plan = plan_coarse_restructure(orig_text, required_anchors=required_anchors, min_section_chars=min_section_chars)
    fio.write_text(out_cand_dir / "SKILL.md", plan["skill_md"])
    for ref_name, content in plan["references"].items():
        fio.write_text(out_cand_dir / "references" / ref_name, content)
    return plan


def apply_bounded_edits(
    current_text: str,
    edits: list[BoundedEdit],
    *,
    orig_text: str = "",
    lock_frontmatter: bool = True,
    max_edits: int = 3,
    required_anchors: list[str] | None = None,
    script_proposals: dict[str, str] | None = None,
    allow_scripts: bool = False,
) -> dict[str, Any]:
    """Execute Stage 2 bounded local edits with frontmatter lock, anchor guard, and opt-in script proposals."""
    if len(edits) > max_edits:
        raise ValueError(f"单轮局部编辑数量超限: {len(edits)} > {max_edits}")
    if script_proposals and not allow_scripts:
        raise PermissionError("默认禁止生成 scripts/ 下沉提案，须显式传 --allow-scripts 并经门禁 2 逐行审核。")

    frontmatter, body = split_frontmatter(current_text)
    orig_frontmatter, orig_body = split_frontmatter(orig_text) if orig_text else ("", "")
    applied: list[str] = []

    for edit in edits:
        if edit.op == "replace":
            if not edit.target or edit.target not in body:
                raise ValueError(f"局部替换目标未命中: {edit.target[:40]!r}")
            body = body.replace(edit.target, edit.replacement, 1)
            applied.append(f"replace:{edit.hypothesis or edit.target[:24]}")
        elif edit.op == "delete":
            if not edit.target or edit.target not in body:
                raise ValueError(f"局部删除目标未命中: {edit.target[:40]!r}")
            body = body.replace(edit.target, "", 1)
            applied.append(f"delete:{edit.hypothesis or edit.target[:24]}")
        elif edit.op == "add":
            if not edit.replacement.strip():
                raise ValueError("add 操作需要非空 replacement。")
            body = body.rstrip() + "\n\n" + edit.replacement.strip() + "\n"
            applied.append(f"add:{edit.hypothesis or edit.replacement[:24]}")
        elif edit.op == "restore":
            if not edit.target or edit.target not in orig_body:
                raise ValueError("restore 操作的目标片段不在原版正文中。")
            if edit.target not in body:
                body = body.rstrip() + "\n\n" + edit.target.strip() + "\n"
            applied.append(f"restore:{edit.hypothesis or edit.target[:24]}")

    final_fm = (orig_frontmatter or frontmatter) if lock_frontmatter else frontmatter
    result_text = final_fm + body
    missing = [a for a in (required_anchors or []) if a and a not in result_text]
    if missing:
        raise ValueError(f"局部编辑破坏必留锚点: {missing}")

    return {
        "skill_md": result_text,
        "applied": applied,
        "script_proposals": dict(script_proposals or {}) if allow_scripts else {},
    }
