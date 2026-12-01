#!/usr/bin/env python3
"""零成本静态自检（preflight）：在消耗任何模型 API 费用前拦截数据集、隔离与锚点缺陷。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


def hash_workspace(ws_dir: Path) -> str:
    h = hashlib.sha256()
    if not ws_dir.is_dir():
        return "MISSING"
    for p in sorted(ws_dir.rglob("*")):
        rel = p.relative_to(ws_dir).as_posix()
        if p.is_file():
            h.update(f"F:{rel}:".encode("utf-8"))
            h.update(p.read_bytes())
        elif p.is_dir():
            h.update(f"D:{rel}\n".encode("utf-8"))
    return h.hexdigest()


def check_trigger_file(path: Path, skill: str, errors: list[str], notes: list[str]) -> None:
    if not path.is_file():
        errors.append(f"缺少触发集文件: {path}")
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"触发集 JSON 解析失败 ({path}): {exc}")
        return
    if data.get("skill_name") != skill:
        errors.append(f"{path}: skill_name={data.get('skill_name')!r} 与 --skill={skill!r} 不一致")
    evals = data.get("evals")
    if not isinstance(evals, list) or not evals:
        errors.append(f"{path}: evals 为空或格式错误")
        return
    ids = [e.get("id") for e in evals]
    if len(ids) != len(set(ids)):
        errors.append(f"{path}: 存在重复 eval id")
    pos = sum(1 for e in evals if e.get("expected_skill") == skill)
    neg = len(evals) - pos
    notes.append(f"{path.parent.parent.name}/trigger: total={len(evals)} (pos={pos}, neg={neg})")


def check_workflow_dir(
    wf_dir: Path,
    errors: list[str],
    warnings: list[str],
    notes: list[str],
    global_hashes: dict[str, str],
) -> None:
    if not wf_dir.is_dir():
        errors.append(f"缺少工作流目录: {wf_dir}")
        return
    tasks = sorted(p for p in wf_dir.iterdir() if p.is_dir() and (p / "task.toml").is_file())
    if not tasks:
        errors.append(f"{wf_dir}: 未发现任何包含 task.toml 的任务目录")
        return
    for tdir in tasks:
        tid = tdir.name
        df_path = tdir / "environment" / "Dockerfile"
        test_sh = tdir / "tests" / "test.sh"
        instr = tdir / "instruction.md"
        if not instr.is_file() or not instr.read_text(encoding="utf-8").strip():
            errors.append(f"{tid}: 缺少或为空的 instruction.md")
        if not test_sh.is_file():
            errors.append(f"{tid}: 缺少 tests/test.sh")
        if not df_path.is_file():
            errors.append(f"{tid}: 缺少 environment/Dockerfile")
        else:
            df = df_path.read_text(encoding="utf-8")
            marker_pos = df.find("/etc/pilot-task-id")
            copy_pos = df.find("COPY workspace/")
            if marker_pos == -1:
                errors.append(f"{tid}: Dockerfile 缺少 /etc/pilot-task-id 实层标记（易引发 BuildKit 缓存串用）")
            elif copy_pos != -1 and marker_pos > copy_pos:
                errors.append(f"{tid}: Dockerfile 中 /etc/pilot-task-id 必须写在 COPY workspace/ 之前")
            if "rm -rf /opt/rustbot/engineer-pack /opt/rustbot/expert-pack" not in df:
                warnings.append(
                    f"{tid}: Dockerfile 未显式清除 /opt/rustbot/{{engineer-pack,expert-pack}}（确保运行时由 run_workflow_suite.sh 注入隔离）"
                )
        ws_hash = hash_workspace(tdir / "environment" / "workspace")
        if ws_hash == "MISSING":
            errors.append(f"{tid}: 缺少 environment/workspace/")
        elif ws_hash in global_hashes:
            errors.append(
                f"{tid}: workspace 内容与 {global_hashes[ws_hash]} 完全相同（可能触发 BuildKit 跨任务缓存串用）"
            )
        else:
            global_hashes[ws_hash] = f"{wf_dir.parent.name}/{tid}"
    notes.append(f"{wf_dir.parent.name}/workflow: tasks={len(tasks)} (workspace hashes unique)")


def check_template_anchors(candidate_dir: Path, errors: list[str], warnings: list[str]) -> None:
    skill_md = candidate_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"候选目录缺少 SKILL.md: {candidate_dir}")
        return
    if (candidate_dir / "scripts").exists():
        errors.append(f"候选目录不得包含或覆盖 scripts/: {candidate_dir / 'scripts'}")
    skill_text = skill_md.read_text(encoding="utf-8")
    tpl_dir = candidate_dir / "templates"
    if not tpl_dir.is_dir():
        return
    # 提取模板中形如 "Step 7y" / "Step 7d" / "Step 7r" 的子步骤反向引用
    refs: set[str] = set()
    for md in tpl_dir.glob("*.md"):
        txt = md.read_text(encoding="utf-8")
        for m in re.finditer(r"\bStep\s+([0-9]+[a-zA-Z]?)\b", txt):
            refs.add(m.group(1))
    missing = []
    for ref in sorted(refs):
        # 只要 SKILL.md 出现 "Step <ref>" 或 "### <ref>" / "## <ref>" 即视为锚点保留
        if not re.search(rf"(?:Step\s+{re.escape(ref)}\b|^#+\s*{re.escape(ref)}\b)", skill_text, re.M):
            missing.append(ref)
    if missing:
        warnings.append(f"templates/ 反向引用了 Step {missing}，但在候选 SKILL.md 中未匹配到对应锚点，请人工复核")


def main() -> int:
    ap = argparse.ArgumentParser(description="Skill 评测前零成本静态自检（preflight）")
    ap.add_argument("--skill", required=True, help="目标 skill 名称，例如 rust-coding")
    ap.add_argument("--datasets-dir", required=True, help="数据集根目录，例如 datasets/rust-coding")
    ap.add_argument("--candidate", default="", help="可选：待检候选目录，例如 candidates/rust-coding/cand-a2")
    args = ap.parse_args()

    ds = Path(args.datasets_dir)
    errors: list[str] = []
    warnings: list[str] = []
    notes: list[str] = []
    global_hashes: dict[str, str] = {}

    for split in ("dev", "val"):
        check_trigger_file(ds / split / "trigger" / "evals.json", args.skill, errors, notes)
        check_workflow_dir(ds / split / "workflow", errors, warnings, notes, global_hashes)

    if args.candidate:
        check_template_anchors(Path(args.candidate), errors, warnings)

    print(f"=== Preflight Check: {args.skill} ===")
    for n in notes:
        print(f"  [OK] {n}")
    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [ERR] {e}")

    if errors:
        print(f"PREFLIGHT=FAIL (errors={len(errors)}, warnings={len(warnings)})")
        return 1
    print(f"PREFLIGHT=PASS (errors=0, warnings={len(warnings)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
