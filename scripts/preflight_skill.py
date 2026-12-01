#!/usr/bin/env python3
"""零成本静态预检（preflight，Spec S-2）：在消耗模型推理费用前拦截数据集、锚点与边界缺陷。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from check_static_gate import check_anchors, measure_skill_text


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
        errors.append(f"缺少触发评测文件: {path}")
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"触发评测 JSON 解析失败 ({path}): {exc}")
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
    for item in evals:
        prompt = str(item.get("prompt") or "")
        if skill in prompt:
            errors.append(f"{path} ({item.get('id')}): 触发题面严禁直接点名目标技能 {skill!r}")
    pos = sum(1 for e in evals if e.get("expected_skill") == skill)
    neg = len(evals) - pos
    notes.append(f"{path.parent.parent.name}/trigger: total={len(evals)} (pos={pos}, neg={neg})")


def check_execution_dir(
    exec_dir: Path,
    errors: list[str],
    notes: list[str],
    global_hashes: dict[str, str],
) -> None:
    if not exec_dir.is_dir():
        errors.append(f"缺少执行评测目录: {exec_dir}")
        return
    tasks = sorted(p for p in exec_dir.iterdir() if p.is_dir() and (p / "task.toml").is_file())
    if not tasks:
        errors.append(f"{exec_dir}: 未发现任何包含 task.toml 的任务目录")
        return
    for tdir in tasks:
        tid = tdir.name
        steps_dir = tdir / "steps"
        if steps_dir.is_dir():
            step_subs = sorted(p for p in steps_dir.iterdir() if p.is_dir())
            if not step_subs:
                errors.append(f"{tid}: steps/ 目录为空")
            for sdir in step_subs:
                if not (sdir / "instruction.md").is_file():
                    errors.append(f"{tid}/{sdir.name}: 缺少 instruction.md")
                if not (sdir / "tests" / "test.sh").is_file():
                    errors.append(f"{tid}/{sdir.name}: 缺少 tests/test.sh")
        else:
            if not (tdir / "instruction.md").is_file():
                errors.append(f"{tid}: 缺少 instruction.md")
            if not (tdir / "tests" / "test.sh").is_file():
                errors.append(f"{tid}: 缺少 tests/test.sh")

        ws_dir = tdir / "environment" / "workspace"
        if not ws_dir.is_dir():
            ws_dir = tdir / "environment"
        ws_hash = hash_workspace(ws_dir)
        if ws_hash == "MISSING":
            errors.append(f"{tid}: 缺少 environment/workspace/（或平铺工作区）")
        elif ws_hash in global_hashes:
            errors.append(f"{tid}: 工作区内容与 {global_hashes[ws_hash]} 完全重复（违反开发/留出及跨题唯一性约束）")
        else:
            global_hashes[ws_hash] = f"{exec_dir.parent.name}/{tid}"
    notes.append(f"{exec_dir.parent.name}/execution: tasks={len(tasks)} (workspace hashes unique)")


def check_candidate_and_anchors(
    candidate_dir: Path,
    baseline_dir: Path | None,
    anchors: list[str],
    errors: list[str],
    warnings: list[str],
    notes: list[str],
) -> None:
    skill_md = candidate_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"候选目录缺少 SKILL.md: {candidate_dir}")
        return
    if (candidate_dir / "scripts").exists():
        errors.append(f"候选目录严禁包含或覆盖 scripts/: {candidate_dir / 'scripts'}")

    cand_stats = measure_skill_text(candidate_dir)
    cand_chars = int(cand_stats["total_chars"])
    if baseline_dir is not None and baseline_dir.is_dir():
        base_stats = measure_skill_text(baseline_dir)
        base_chars = int(base_stats["total_chars"])
        delta = cand_chars - base_chars
        notes.append(f"static_length: {base_chars} -> {cand_chars} ({delta:+d} chars)")
        if delta > 0:
            errors.append(f"静态门失败：候选总字符数 ({cand_chars}) 大于原版 ({base_chars})")
    else:
        notes.append(f"static_length: {cand_chars} chars (no baseline specified)")

    missing = check_anchors(candidate_dir, anchors)
    if missing:
        errors.append(f"静态门失败：候选丢失必留操作锚点 {missing}")

    skill_text = skill_md.read_text(encoding="utf-8")
    tpl_dir = candidate_dir / "templates"
    if tpl_dir.is_dir():
        refs: set[str] = set()
        for md in tpl_dir.glob("*.md"):
            for m in re.finditer(r"\bStep\s+([0-9]+[a-zA-Z]?)\b", md.read_text(encoding="utf-8")):
                refs.add(m.group(1))
        broken = [
            r for r in sorted(refs)
            if not re.search(rf"(?:Step\s+{re.escape(r)}\b|^#+\s*{re.escape(r)}\b)", skill_text, re.M)
        ]
        if broken:
            warnings.append(f"templates/ 反向引用了 Step {broken}，但候选 SKILL.md 未匹配到对应标题锚点")


def main() -> int:
    ap = argparse.ArgumentParser(description="Skill 评测前零成本静态预检（preflight）")
    ap.add_argument("--skill", required=True, help="目标技能名，例如 rust-tree")
    ap.add_argument("--datasets-dir", default="", help="数据集目录，例如 datasets/rust-tree（留空则仅检查候选静态门）")
    ap.add_argument("--candidate", default="", help="可选：待检候选或冻结目录")
    ap.add_argument("--baseline", default="", help="可选：原版技能目录（用于核验长度不增加）")
    args = ap.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    notes: list[str] = []
    global_hashes: dict[str, str] = {}
    anchors: list[str] = []

    if args.datasets_dir:
        ds = Path(args.datasets_dir)
        manifest_path = ds / "manifest.json"
        eval_profile = "standard"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                anchors = list(manifest.get("required_anchors") or [])
                eval_profile = str(manifest.get("eval_profile") or "standard").strip().lower()
                notes.append(
                    f"manifest.json: type={manifest.get('skill_type', 'unknown')} profile={eval_profile} anchors={len(anchors)}"
                )
            except Exception as exc:
                errors.append(f"manifest.json 解析失败: {exc}")

        for split in ("dev", "holdout"):
            check_trigger_file(ds / split / "trigger" / "evals.json", args.skill, errors, notes)
            check_execution_dir(ds / split / "execution", errors, notes, global_hashes)

        profile_min = {
            "standard": {"dev_trig": 8, "dev_exec": 6, "holdout_trig": 10, "holdout_exec": 8},
            "lite": {"dev_trig": 4, "dev_exec": 3, "holdout_trig": 6, "holdout_exec": 4},
        }.get(eval_profile)
        if profile_min:
            for split, trig_min, exec_min in (
                ("dev", profile_min["dev_trig"], profile_min["dev_exec"]),
                ("holdout", profile_min["holdout_trig"], profile_min["holdout_exec"]),
            ):
                trig_p = ds / split / "trigger" / "evals.json"
                if trig_p.is_file():
                    try:
                        n_trig = len(json.loads(trig_p.read_text(encoding="utf-8")).get("evals") or [])
                        if n_trig < trig_min:
                            warnings.append(f"{split}/trigger 仅 {n_trig} 题（{eval_profile} 档建议 >= {trig_min} 题）")
                    except Exception:
                        pass
                ex_p = ds / split / "execution"
                if ex_p.is_dir():
                    n_ex = sum(1 for p in ex_p.iterdir() if p.is_dir() and (p / "task.toml").is_file())
                    if n_ex < exec_min:
                        warnings.append(f"{split}/execution 仅 {n_ex} 题（{eval_profile} 档建议 >= {exec_min} 题）")

    if args.candidate:
        base_p = Path(args.baseline) if args.baseline else None
        check_candidate_and_anchors(Path(args.candidate), base_p, anchors, errors, warnings, notes)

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
