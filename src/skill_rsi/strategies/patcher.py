"""Bounded text patching, candidate materialization, and in-process static gate validation."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from skill_rsi.core.models import GoalSpec
from skill_rsi.core.objectives import build_objective
from skill_rsi.evaluation.static_gate import check_anchors, measure_skill_text

EXCLUDED_DIRS = {"scripts", "evals", "__pycache__", ".git"}


def read_skill_md(skill_dir: Path) -> str:
    return (skill_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")


def extract_frontmatter(md_text: str) -> str | None:
    """Return raw YAML frontmatter block content (excluding delimiters), or None if absent."""
    norm = md_text.replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---(?:\n|$)", norm, re.DOTALL)
    if not m:
        return None
    return m.group(1).strip()


def copy_skill_tree(base_dir: Path, dst_dir: Path) -> None:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    for p in sorted(base_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(base_dir)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if rel.as_posix() == "CHANGELOG.md":
            continue
        out_p = dst_dir / rel
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))


def materialize_candidate(base_dir: Path, dst_dir: Path, new_skill_md: str) -> None:
    copy_skill_tree(base_dir, dst_dir)
    normalized = new_skill_md.replace("\r\n", "\n").rstrip() + "\n"
    (dst_dir / "SKILL.md").write_text(normalized, encoding="utf-8")


def list_editable_files(skill_dir: Path) -> list[str]:
    """Return editable relative POSIX paths: SKILL.md and existing references/**/*.md."""
    files: list[str] = []
    if (skill_dir / "SKILL.md").is_file():
        files.append("SKILL.md")
    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        for p in sorted(refs_dir.rglob("*.md")):
            if p.is_file():
                files.append(p.relative_to(skill_dir).as_posix())
    return files


def is_allowed_edit_path(rel_posix: str) -> bool:
    """Allow only SKILL.md or references/**/*.md, rejecting traversal or protected dirs."""
    norm = rel_posix.strip().replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm or norm.startswith("/") or ":" in norm:
        return False
    parts = [part for part in norm.split("/") if part]
    if any(part in {".", ".."} for part in parts):
        return False
    norm_clean = "/".join(parts)
    return norm_clean == "SKILL.md" or (norm_clean.startswith("references/") and norm_clean.endswith(".md"))


def normalize_edit_path(rel_posix: str) -> str:
    norm = rel_posix.strip().replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return "/".join(part for part in norm.split("/") if part)


def apply_bounded_edits(
    base_dir: Path,
    dst_dir: Path,
    edits: list[dict[str, Any]],
    max_edits: int = 3,
) -> tuple[bool, list[str], str]:
    """Apply bounded exact-match edits to SKILL.md or existing references/**/*.md."""
    copy_skill_tree(base_dir, dst_dir)
    if not edits:
        return False, [], "局部编辑列表为空"
    if len(edits) > max_edits:
        return False, [], f"单轮局部编辑数超预算：{len(edits)} > 上限 {max_edits}"

    file_cache: dict[str, str] = {}
    modified_files: set[str] = set()

    for idx, edit in enumerate(edits, start=1):
        if not isinstance(edit, dict):
            return False, [], f"第 {idx} 条编辑项不是对象"
        raw_file = str(edit.get("file") or "SKILL.md")
        if not is_allowed_edit_path(raw_file):
            return False, [], f"第 {idx} 条编辑目标路径不允许：{raw_file}（仅允许 SKILL.md 与 references/**/*.md）"
        rel_path = normalize_edit_path(raw_file)
        target_file = dst_dir / rel_path
        if not target_file.is_file():
            return False, [], f"第 {idx} 条编辑目标文件不存在：{rel_path}"

        target_raw = edit.get("target")
        replacement_raw = edit.get("replacement")
        if not isinstance(target_raw, str) or not target_raw:
            return False, [], f"第 {idx} 条编辑缺少非空 target"
        if not isinstance(replacement_raw, str):
            return False, [], f"第 {idx} 条编辑缺少字符串 replacement"

        target_txt = target_raw.replace("\r\n", "\n").replace("\r", "\n")
        repl_txt = replacement_raw.replace("\r\n", "\n").replace("\r", "\n")

        if rel_path not in file_cache:
            file_cache[rel_path] = target_file.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
        cur_txt = file_cache[rel_path]
        hits = cur_txt.count(target_txt)
        if hits == 0:
            return False, [], f"第 {idx} 条编辑在 {rel_path} 中未找到匹配 target"
        if hits > 1:
            return False, [], f"第 {idx} 条编辑在 {rel_path} 中匹配到 {hits} 处（不唯一）"
        file_cache[rel_path] = cur_txt.replace(target_txt, repl_txt, 1)
        modified_files.add(rel_path)

    for rel_path in modified_files:
        out_file = dst_dir / rel_path
        out_file.write_text(file_cache[rel_path].rstrip() + "\n", encoding="utf-8")

    return True, sorted(modified_files), ""


def validate_candidate_static_gate(
    cand_dir: Path,
    orig_dir: Path,
    required_anchors: list[str],
    locked_frontmatter: str | None = None,
    *,
    goal_mode: str = "prune",
    max_chars_budget: int | None = None,
) -> tuple[bool, int, int, list[str], str]:
    """Run in-process static gate check (incl. broken template Step headings & optional frontmatter lock)."""
    base_stats = measure_skill_text(orig_dir)
    cand_stats = measure_skill_text(cand_dir)
    base_chars = int(base_stats["total_chars"])
    cand_chars = int(cand_stats["total_chars"])
    missing = check_anchors(cand_dir, required_anchors)

    reasons: list[str] = []
    if (cand_dir / "scripts").exists():
        reasons.append("候选目录严禁包含 scripts/")
    obj = build_objective(GoalSpec(goal_mode=goal_mode, max_chars_budget=max_chars_budget))
    reasons.extend(obj.check_static(cand_chars=cand_chars, base_chars=base_chars, max_chars_budget=max_chars_budget))
    if missing:
        reasons.append(f"缺失必留词条：{missing}")
    skill_md = read_skill_md(cand_dir)
    if not skill_md.startswith("---\n"):
        reasons.append("SKILL.md 缺少 YAML frontmatter 开头 `---`")
    elif locked_frontmatter is not None:
        cand_fm = extract_frontmatter(skill_md)
        if cand_fm is None or cand_fm != locked_frontmatter:
            reasons.append("frontmatter 与锁定基线不一致（已开启 --lock-frontmatter 保护触发边界）")
    tpl_dir = cand_dir / "templates"
    if tpl_dir.is_dir():
        refs: set[str] = set()
        for md in tpl_dir.glob("*.md"):
            for m in re.finditer(r"\bStep\s+([0-9]+[a-zA-Z]?)\b", md.read_text(encoding="utf-8")):
                refs.add(m.group(1))
        broken = [
            r
            for r in sorted(refs)
            if not re.search(rf"(?:Step\s+{re.escape(r)}\b|^#+\s*{re.escape(r)}\b)", skill_md, re.M)
        ]
        if broken:
            reasons.append(f"templates/ 反向引用的 Step {broken} 在 SKILL.md 中缺失")
    return (len(reasons) == 0), cand_chars, base_chars, missing, "；".join(reasons)
