"""Workflow state machine, holdout hash lock, decision logging, and read-only delivery."""

from __future__ import annotations

import difflib
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from skill_rsi.runtime.config import PackConfig
from skill_rsi.runtime.executor import TEXT_SUFFIXES

EXCLUDED_TEXT_DIRS = {"scripts", "evals", "__pycache__", ".git"}


def compute_dir_tree_sha256(root: Path) -> str:
    """Compute deterministic LF-normalized SHA-256 across all non-transient files under `root`.

    遍历顺序与操作系统无关：按逐级路径分量小写排序（与历史上在 Windows 锁版时的顺序一致，
    使既有哈希锁在 Linux / macOS 上同样可校验），分量仅大小写不同时再以原文兜底。
    """
    if not root.is_dir():
        return ""

    def _order_key(path: Path) -> tuple[tuple[str, ...], tuple[str, ...]]:
        parts = path.relative_to(root).parts
        return tuple(x.lower() for x in parts), parts

    h = hashlib.sha256()
    for p in sorted(root.rglob("*"), key=_order_key):
        if "__pycache__" in p.parts or ".git" in p.parts or p.name == ".gitkeep":
            continue
        rel = p.relative_to(root).as_posix()
        if p.is_dir():
            h.update(f"D:{rel}\n".encode("utf-8"))
        elif p.is_file():
            raw = p.read_bytes()
            if p.suffix.lower() in TEXT_SUFFIXES or p.name in {"Dockerfile", "Makefile"}:
                raw = raw.replace(b"\r\n", b"\n")
            h.update(f"F:{rel}:".encode("utf-8"))
            h.update(raw)
            h.update(b"\0")
    return h.hexdigest()


def _state_path(pack: PackConfig, skill: str) -> Path:
    return pack.state_dir / f"{skill}.json"


def load_skill_state(pack: PackConfig, skill: str) -> dict[str, Any]:
    p = _state_path(pack, skill)
    if p.is_file():
        try:
            doc = json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(doc, dict):
                return doc
        except Exception:
            pass
    return {
        "pack": pack.name,
        "skill": skill,
        "dataset_lock": None,
        "decisions": [],
        "holdout_rotations": [],
        "deliveries": [],
    }


def save_skill_state(pack: PackConfig, skill: str, state: dict[str, Any]) -> Path:
    p = _state_path(pack, skill)
    p.parent.mkdir(parents=True, exist_ok=True)
    state["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def lock_skill_dataset(
    pack: PackConfig,
    skill: str,
    smoke_passed: bool = False,
) -> dict[str, Any]:
    """Freeze dev/ and holdout/ hashes into `<workspace>/state/<skill>.json`."""
    ds_dir = pack.datasets_dir / skill
    holdout_dir = ds_dir / "holdout"
    dev_dir = ds_dir / "dev"
    if not dev_dir.is_dir() or not holdout_dir.is_dir():
        raise FileNotFoundError(f"缺少 dev/ 或 holdout/ 数据集目录: {ds_dir}")

    eval_profile = pack.eval_profile
    manifest_p = ds_dir / "manifest.json"
    if manifest_p.is_file():
        try:
            mf = json.loads(manifest_p.read_text(encoding="utf-8-sig"))
            eval_profile = str(mf.get("eval_profile") or eval_profile)
        except Exception:
            pass

    lock_info = {
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "holdout_sha256": compute_dir_tree_sha256(holdout_dir),
        "dev_sha256": compute_dir_tree_sha256(dev_dir),
        "eval_profile": eval_profile,
        "smoke_passed": bool(smoke_passed),
    }
    state = load_skill_state(pack, skill)
    state["dataset_lock"] = lock_info
    save_skill_state(pack, skill, state)
    return lock_info


def verify_holdout_lock(pack: PackConfig, skill: str) -> tuple[bool, str]:
    """Verify that `holdout/` matches the locked SHA-256 (when dataset lock is present)."""
    state = load_skill_state(pack, skill)
    lock_info = state.get("dataset_lock")
    if not isinstance(lock_info, dict) or not lock_info.get("holdout_sha256"):
        return True, "未锁版（建议先执行 skill lock-dataset）"

    locked_sha = str(lock_info["holdout_sha256"])
    cur_sha = compute_dir_tree_sha256(pack.datasets_dir / skill / "holdout")
    if cur_sha == locked_sha:
        return True, f"holdout 哈希锁一致 ({cur_sha[:12]})"
    return (
        False,
        f"holdout/ 内容自锁版后已被修改（locked={locked_sha[:12]}, current={cur_sha[:12]}）；"
        "若为合法修订测试集请重新运行 `skill lock-dataset`，若已用于指导改写请运行 `skill rotate-holdout` 迁入 dev/。",
    )


def rotate_holdout_to_dev(
    pack: PackConfig,
    skill: str,
    tag: str = "",
) -> dict[str, Any]:
    """Archive contaminated holdout/, merge its items into dev/, and clear dataset lock."""
    ds_dir = pack.datasets_dir / skill
    holdout_dir = ds_dir / "holdout"
    dev_dir = ds_dir / "dev"
    if not holdout_dir.is_dir():
        raise FileNotFoundError(f"未找到 holdout 目录: {holdout_dir}")

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rot_id = f"{ts}-{tag}" if tag else ts
    backup_dir = pack.archive_dir / "rotated-holdout" / skill / rot_id
    backup_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(holdout_dir, backup_dir)

    migrated_trig = 0
    h_evals_p = holdout_dir / "trigger" / "evals.json"
    d_evals_p = dev_dir / "trigger" / "evals.json"
    if h_evals_p.is_file():
        h_doc = json.loads(h_evals_p.read_text(encoding="utf-8-sig"))
        d_doc = (
            json.loads(d_evals_p.read_text(encoding="utf-8-sig"))
            if d_evals_p.is_file()
            else {"skill_name": skill, "evals": []}
        )
        d_evals = list(d_doc.get("evals") or [])
        existing_ids = {str(e.get("id")) for e in d_evals}
        for item in h_doc.get("evals") or []:
            cloned = dict(item)
            base_id = str(cloned.get("id") or "trig")
            new_id = f"rot-{rot_id}-{base_id}"
            while new_id in existing_ids:
                new_id += "_x"
            cloned["id"] = new_id
            existing_ids.add(new_id)
            d_evals.append(cloned)
            migrated_trig += 1
        d_doc["evals"] = d_evals
        d_evals_p.parent.mkdir(parents=True, exist_ok=True)
        d_evals_p.write_text(json.dumps(d_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        h_doc["evals"] = []
        h_doc["notes"] = f"已于 {rot_id} 迁入 dev/（原备份位于 {backup_dir.name}），请补充全新留出集触发用例后重新 lock-dataset。"
        h_evals_p.write_text(json.dumps(h_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    migrated_exec = 0
    h_exec_dir = holdout_dir / "execution"
    d_exec_dir = dev_dir / "execution"
    d_exec_dir.mkdir(parents=True, exist_ok=True)
    if h_exec_dir.is_dir():
        for tdir in sorted(p for p in h_exec_dir.iterdir() if p.is_dir() and (p / "task.toml").is_file()):
            dst_task = d_exec_dir / f"rot-{rot_id}-{tdir.name}"
            shutil.copytree(tdir, dst_task)
            shutil.rmtree(tdir)
            migrated_exec += 1
        (h_exec_dir / ".gitkeep").write_text("", encoding="utf-8")

    state = load_skill_state(pack, skill)
    state["dataset_lock"] = None
    rotations = list(state.get("holdout_rotations") or [])
    record = {
        "rotated_at_utc": datetime.now(timezone.utc).isoformat(),
        "rotation_id": rot_id,
        "backup_dir": str(backup_dir),
        "migrated_trigger_evals": migrated_trig,
        "migrated_execution_tasks": migrated_exec,
    }
    rotations.append(record)
    state["holdout_rotations"] = rotations
    save_skill_state(pack, skill, state)
    return record


def _load_json_safe(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
        return doc if isinstance(doc, dict) else None
    except Exception:
        return None


def _latest_revision(cands_dir: Path) -> str:
    if not cands_dir.is_dir():
        return ""
    dirs = [p.name for p in cands_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()]
    if not dirs:
        return ""
    dirs.sort(key=lambda name: (cands_dir / name).stat().st_mtime, reverse=True)
    return dirs[0]


def _latest_release(releases_dir: Path) -> str:
    if not releases_dir.is_dir():
        return ""
    dirs = sorted(p.name for p in releases_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    return dirs[-1] if dirs else ""


def infer_skill_status(
    pack: PackConfig,
    skill: str,
    runs_dir: Path,
    exports_dir: Path,
) -> dict[str, Any]:
    """Infer workflow stage and concrete next CLI command for a single skill (standard paths only)."""
    ds_dir = pack.datasets_dir / skill
    has_manifest = (ds_dir / "manifest.json").is_file()
    has_dev = (ds_dir / "dev" / "trigger" / "evals.json").is_file() and (ds_dir / "dev" / "execution").is_dir()
    has_holdout = (ds_dir / "holdout" / "trigger" / "evals.json").is_file() and (ds_dir / "holdout" / "execution").is_dir()
    state = load_skill_state(pack, skill)
    lock_ok, lock_msg = verify_holdout_lock(pack, skill)
    is_locked = isinstance(state.get("dataset_lock"), dict) and bool(state["dataset_lock"].get("holdout_sha256"))

    cands_dir = pack.candidates_dir / skill
    releases_dir = pack.releases_dir / skill
    latest_cand = _latest_revision(cands_dir)
    latest_rel = _latest_release(releases_dir)

    decisions = list(state.get("decisions") or [])
    last_decision = decisions[-1] if decisions else None

    has_dev_base = (
        (runs_dir / "dev-execution-original" / "summary.json").is_file()
        or (runs_dir / "dev-execution-original-v1" / "summary.json").is_file()
        or (runs_dir / "dev-execution-original-1x" / "summary.json").is_file()
        or (runs_dir / "dev-execution-original-3x" / "summary.json").is_file()
    )

    cand_verified = False
    cand_checked = False
    if latest_cand and runs_dir.is_dir():
        cand_verified = (runs_dir / f"dev-gate-{latest_cand}.json").is_file() or any(
            p.is_dir() and p.name.startswith(f"dev-execution-{latest_cand}") and "3x" in p.name
            for p in runs_dir.iterdir()
        )
        cand_checked = cand_verified or any(
            p.is_dir() and p.name.startswith(f"dev-execution-{latest_cand}")
            for p in runs_dir.iterdir()
        )

    gate_doc = _load_json_safe(runs_dir / f"holdout-gate-{latest_rel}.json") if latest_rel else None
    has_export = bool(
        latest_rel
        and ((exports_dir / latest_rel / "REPORT.md").is_file() or (exports_dir / "REPORT.md").is_file())
    )

    stage = "uninitialized"
    verdict = "-"
    ws_flag = f"--workspace {pack.pack_dir}"
    next_cmd = f"skill-rsi dataset init {ws_flag} --skill {skill}"

    if last_decision and last_decision.get("verdict") == "adopt":
        stage = "adopted"
        ver = str(last_decision.get("version") or latest_rel or "v1")
        verdict = f"adopt ({ver})"
        if (pack.deliveries_dir / skill / ver / f"{skill}-{ver}.patch").is_file():
            next_cmd = "已完成交付（全部完成后跑 batch-matrix）"
        else:
            next_cmd = f"skill-rsi deliver {ws_flag} --skill {skill} --version {ver}"
    elif last_decision and last_decision.get("verdict") == "reject":
        stage = "rejected"
        verdict = f"reject ({last_decision.get('version', '')})"
        next_cmd = f"skill-rsi dataset rotate-holdout {ws_flag} --skill {skill}"
    elif not lock_ok:
        stage = "holdout_tampered"
        verdict = "holdout_tampered"
        next_cmd = f"skill-rsi dataset lock {ws_flag} --skill {skill}"
    elif gate_doc is not None or has_export:
        stage = "accepted" if has_export else "holdout_done"
        g = (gate_doc or {}).get("gate") or {}
        verdict = str(g.get("verdict_code") or ("adopt" if has_export else "-"))
        ver = latest_rel or "v1"
        if not has_export:
            next_cmd = f"skill-rsi export {ws_flag} --skill {skill} --version {ver} --change-summary \"<摘要>\""
        else:
            next_cmd = f"skill-rsi decide {ws_flag} --skill {skill} --version {ver} --verdict adopt"
    elif latest_rel:
        stage = "frozen"
        next_cmd = f"skill-rsi ship {ws_flag} --skill {skill} --version {latest_rel} --change-summary \"<摘要>\""
    elif cand_verified and latest_cand:
        stage = "dev_verified"
        dg = _load_json_safe(runs_dir / f"dev-gate-{latest_cand}.json")
        if dg and isinstance(dg.get("gate"), dict):
            verdict = f"dev:{dg['gate'].get('verdict_code', '-')}"
        next_cmd = f"skill-rsi freeze {ws_flag} --skill {skill} --revision {latest_cand} --version v1"
    elif cand_checked and latest_cand:
        stage = "dev_checked"
        next_cmd = f"skill-rsi dev verify {ws_flag} --skill {skill} --revision {latest_cand}"
    elif latest_cand:
        stage = "candidate_ready"
        next_cmd = f"skill-rsi dev check {ws_flag} --skill {skill} --revision {latest_cand}"
    elif has_dev_base:
        stage = "baselined"
        next_cmd = f"生成 {pack.candidates_dir / skill / 'v1-rc1'} 后运行 dev check"
    elif is_locked:
        stage = "dataset_locked"
        next_cmd = f"skill-rsi dev baseline {ws_flag} --skill {skill}"
    elif has_manifest and has_dev and has_holdout:
        stage = "drafted"
        next_cmd = f"skill-rsi dataset lock {ws_flag} --skill {skill}"

    return {
        "skill": skill,
        "stage": stage,
        "locked": is_locked and lock_ok,
        "lock_note": lock_msg,
        "latest_cand": latest_cand or "-",
        "latest_release": latest_rel or "-",
        "verdict": verdict,
        "next_cmd": next_cmd,
    }


def format_pack_status_table(pack: PackConfig, rows: list[dict[str, Any]]) -> str:
    lines = [
        f"=== Pack Status: {pack.name} (target={pack.target.fingerprint}, profile={pack.eval_profile}, skills={len(rows)}) ===",
        f"{'Skill':24s} {'Stage':16s} {'Lock':5s} {'Cand':10s} {'Rel':6s} {'Verdict':14s} Next Step",
        "-" * 112,
    ]
    for r in rows:
        lock_s = "yes" if r["locked"] else "no"
        lines.append(
            f"{r['skill']:24s} {r['stage']:16s} {lock_s:5s} {r['latest_cand']:10s} "
            f"{r['latest_release']:6s} {r['verdict']:14s} {r['next_cmd']}"
        )
    return "\n".join(lines)


def record_decision(
    pack: PackConfig,
    skill: str,
    version: str,
    verdict: str,
    note: str = "",
    exports_dir: Path | None = None,
    reproducible_regressions: list[str] | None = None,
    ack_regressions: bool = False,
) -> dict[str, Any]:
    """Persist human adoption verdict (`adopt` / `reject` / `retest`) into state and optional export dir.

    采用时若留出集双盲评审存在可复现回归，须显式确认（`ack_regressions`）并在备注中回应，否则拒绝记录。
    """
    if verdict not in {"adopt", "reject", "retest"}:
        raise ValueError(f"无效裁决结果 {verdict!r}（仅支持 adopt / reject / retest）")
    regressions = list(reproducible_regressions or [])
    if verdict == "adopt" and regressions and not (ack_regressions and note.strip()):
        raise ValueError(
            "留出集双盲评审存在可复现回归（原版产物更好）："
            + "、".join(regressions)
            + "。若仍决定采用，请加 --ack-regressions，并在 --note 中说明如何看待这些题目。"
        )

    entry = {
        "version": version,
        "verdict": verdict,
        "note": note,
        "target_fingerprint": pack.target.fingerprint,
        "decided_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    if verdict == "adopt" and regressions:
        entry["acknowledged_regressions"] = regressions
    state = load_skill_state(pack, skill)
    decisions = list(state.get("decisions") or [])
    decisions.append(entry)
    state["decisions"] = decisions
    save_skill_state(pack, skill, state)

    if exports_dir is not None and exports_dir.is_dir():
        (exports_dir / "decision.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entry


def deliver_release_patch(
    pack: PackConfig,
    skill: str,
    version: str = "v1",
    out_dir: Path | None = None,
) -> Path:
    """Export read-only unified diff + clean deliverable files under `deliveries/` without touching upstream."""
    orig_dir = pack.resolve_upstream_skill_dir(skill)
    rel_dir = pack.resolve_release_dir(skill, version)

    dst = (out_dir or (pack.deliveries_dir / skill / version)).resolve()
    if dst.exists():
        shutil.rmtree(dst)
    files_out = dst / "files"
    files_out.mkdir(parents=True, exist_ok=True)

    def _collect_text_map(root: Path) -> dict[str, str]:
        out: dict[str, str] = {}
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(root)
            if any(part in EXCLUDED_TEXT_DIRS for part in rel.parts) or rel.as_posix() == "CHANGELOG.md":
                continue
            out[rel.as_posix()] = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        return out

    orig_files = _collect_text_map(orig_dir)
    rel_files = _collect_text_map(rel_dir)

    manifest_rows: list[str] = []
    for rel_p, body in rel_files.items():
        fp = files_out / rel_p
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(body, encoding="utf-8")
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
        manifest_rows.append(f"- `{rel_p}`：{len(body)} 字符（SHA-256 前 16 位 `{digest}`）")

    diff_chunks: list[str] = []
    for rel_p in sorted(set(orig_files) | set(rel_files)):
        old_lines = orig_files.get(rel_p, "").splitlines(keepends=True)
        new_lines = rel_files.get(rel_p, "").splitlines(keepends=True)
        if old_lines == new_lines:
            continue
        diff_chunks.append(
            "".join(
                difflib.unified_diff(
                    old_lines,
                    new_lines,
                    fromfile=f"a/{skill}/{rel_p}",
                    tofile=f"b/{skill}/{rel_p}",
                )
            )
        )

    patch_name = f"{skill}-{version}.patch"
    (dst / patch_name).write_text("\n".join(diff_chunks), encoding="utf-8")

    orig_chars = sum(len(v) for v in orig_files.values())
    rel_chars = sum(len(v) for v in rel_files.values())
    delta_pct = ((rel_chars - orig_chars) / orig_chars * 100.0) if orig_chars else 0.0

    delivery_md = [
        f"# 技能交付说明：`{skill}` (`{version}`)",
        "",
        f"- 技能包：`{pack.name}`",
        f"- 原版上游路径（只读引用，未修改）：`{orig_dir}`",
        f"- 冻结来源：`{rel_dir}`",
        f"- 文本字符数：`{orig_chars}` → `{rel_chars}`（`{delta_pct:+.1f}%`）",
        "",
        "## 交付文件清单（不含只读 `scripts/`）",
        "",
        *manifest_rows,
        "",
        "## 安全应用方式",
        "",
        f"本工具链不直接改写上游只读目录。若人工确认落地，请在上游目录检查后应用补丁 `{patch_name}`，或将 `files/` 覆盖目标技能文本（保留上游 `scripts/`）。",
    ]
    (dst / "DELIVERY.md").write_text("\n".join(delivery_md) + "\n", encoding="utf-8")

    state = load_skill_state(pack, skill)
    deliveries = list(state.get("deliveries") or [])
    deliveries.append(
        {
            "version": version,
            "delivered_at_utc": datetime.now(timezone.utc).isoformat(),
            "patch_file": str(dst / patch_name),
            "orig_chars": orig_chars,
            "release_chars": rel_chars,
        }
    )
    state["deliveries"] = deliveries
    save_skill_state(pack, skill, state)
    return dst
