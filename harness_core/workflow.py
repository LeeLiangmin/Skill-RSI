"""Workflow state machine, holdout hash lock, dev diagnostics, decision logging, and read-only delivery."""

from __future__ import annotations

import difflib
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import PackConfig
from .executor import TEXT_SUFFIXES

EXCLUDED_TEXT_DIRS = {"scripts", "evals", "__pycache__", ".git"}


def compute_dir_tree_sha256(root: Path) -> str:
    """Compute deterministic LF-normalized SHA-256 across all non-transient files under `root`."""
    if not root.is_dir():
        return ""
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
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
    """Freeze dev/ and holdout/ hashes into `packs/<pack>/state/<skill>.json`."""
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
    backup_dir = pack.pack_dir / "archive" / "rotated-holdout" / skill / rot_id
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
        # Reset holdout trigger evals after backup & merge so preflight won't fail on duplicate IDs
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


def _summarize_task_failure_lines(summary: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for tname, tinfo in sorted((summary.get("tasks") or {}).items()):
        passed = int(tinfo.get("passed", 0))
        attempts = int(tinfo.get("attempts", 0))
        if passed >= attempts and attempts > 0:
            continue
        failed_contracts: set[str] = set()
        for tr in tinfo.get("trials") or []:
            if tr.get("passed"):
                continue
            for ck, cv in (tr.get("contracts") or {}).items():
                if ck == "skill_activated":
                    continue
                if float(cv) < 1.0:
                    failed_contracts.add(ck)
        cstr = ", ".join(sorted(failed_contracts)) if failed_contracts else "未返回详细检查项"
        lines.append(f"- `{tname}` (`{passed}/{attempts}`)：失败检查项 [{cstr}]")
    return lines


def render_dev_diagnosis(
    cand_summary: dict[str, Any],
    base_summary: dict[str, Any] | None = None,
    label: str = "candidate",
    base_label: str = "original",
) -> str:
    """Render concise diagnostic summary & routing recommendation from dev summary.json."""
    total_p = int(cand_summary.get("total_passed", 0))
    total_n = int(cand_summary.get("total_trials", 0))
    rate = float(cand_summary.get("overall_pass_rate", 0.0))
    act_rate = cand_summary.get("activation_rate")
    avg_cost = cand_summary.get("avg_cost_usd")
    te = cand_summary.get("tool_efficiency") or {}
    te_score = te.get("score")

    lines = [f"=== 开发集诊断简报 ({label}) ==="]
    act_s = f" | 技能激活 {act_rate:.1%}" if act_rate is not None else ""
    cost_s = f" | 均价 ${avg_cost:.5f}" if avg_cost is not None else ""
    te_s = f" | 工具效率 {te_score:.1f}" if te_score is not None else ""
    lines.append(f"总体通过：{total_p}/{total_n} ({rate:.1%}){act_s}{cost_s}{te_s}")

    if base_summary is not None:
        b_rate = float(base_summary.get("overall_pass_rate", 0.0))
        b_cost = base_summary.get("avg_cost_usd")
        b_te = (base_summary.get("tool_efficiency") or {}).get("score")
        pp = (rate - b_rate) * 100.0
        cost_diff = (
            f"{(avg_cost - b_cost) / b_cost * 100.0:+.1f}%"
            if (avg_cost is not None and b_cost)
            else "N/A"
        )
        te_diff = f"{te_score - b_te:+.1f}" if (te_score is not None and b_te is not None) else "N/A"
        lines.append(f"对比 {base_label}：通过率 {pp:+.1f} pp | 均价 {cost_diff} | 工具效率 {te_diff}")

    fail_lines = _summarize_task_failure_lines(cand_summary)
    if fail_lines:
        lines.append("未全过任务：")
        lines.extend(f"  {x}" for x in fail_lines)
    else:
        lines.append("未全过任务：无（全部任务通过）")

    # Cost & latency hotspots
    tasks_items = list((cand_summary.get("tasks") or {}).items())
    if tasks_items:
        by_cost = sorted(
            tasks_items,
            key=lambda kv: float(kv[1].get("avg_cost_usd") or 0.0),
            reverse=True,
        )[:3]
        by_time = sorted(
            tasks_items,
            key=lambda kv: float(kv[1].get("avg_elapsed_s") or 0.0),
            reverse=True,
        )[:3]
        lines.append("费用热点 Top-3：" + ", ".join(f"{k}(${float(v.get('avg_cost_usd') or 0):.5f})" for k, v in by_cost))
        lines.append("耗时热点 Top-3：" + ", ".join(f"{k}({v.get('avg_elapsed_s') or 0}s)" for k, v in by_time))

    wasted_by_rule = te.get("wasted_by_rule") or {}
    if wasted_by_rule:
        lines.append("低效调用统计：" + ", ".join(f"{k}={v}" for k, v in sorted(wasted_by_rule.items())))
        for ex in (te.get("wasted_examples") or [])[:4]:
            lines.append(f"  - [{ex.get('task')} #{ex.get('attempt')}] {ex.get('rule')}: {ex.get('tool')} -> {ex.get('target')}")

    if base_summary is not None and label != base_label:
        n_fail = len(fail_lines)
        b_fail = len(_summarize_task_failure_lines(base_summary))
        if n_fail == 0:
            lines.append("分流建议：dev 执行全过 -> 可运行 `dev verify` 进行 3 次复核与 6 项准入预判。")
        elif n_fail == 1 and n_fail <= b_fail + 1:
            lines.append("分流建议：仅 1 题未过 -> 建议按错因做线性定点微调（`v1-rc2`）后重测 `dev check`。")
        else:
            lines.append("分流建议：存在 >=2 题冲突或较原版退化 -> 建议以当前修订为种子运行 `evolve` 启动 GEPA 攻坚。")

    return "\n".join(lines)


def _latest_revision(cands_dir: Path) -> str:
    if not cands_dir.is_dir():
        return ""
    dirs = [p.name for p in cands_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()]
    if not dirs:
        return ""
    # Prefer v1-gepa / v1-rc* over legacy names, newest mtime within preference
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
    """Infer workflow stage and concrete next CLI command for a single skill."""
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
    if gate_doc is None and latest_rel == "v1":
        gate_doc = _load_json_safe(pack.pack_dir / "archive" / "pilots-v1" / "runs" / skill / "val-gate-v1.json")
    has_export = bool(latest_rel and (exports_dir / latest_rel / "REPORT.md").is_file())
    if not has_export and latest_rel:
        alt = exports_dir / "REPORT.md"
        legacy_arch = pack.pack_dir / "archive" / "pilots-v1" / "exports" / skill / f"val-{latest_rel}" / "REPORT.md"
        if alt.is_file() or legacy_arch.is_file():
            has_export = True

    stage = "uninitialized"
    verdict = "-"
    next_cmd = f"python scripts/harness.py skill init --pack {pack.name} --skill {skill}"

    if last_decision and last_decision.get("verdict") == "adopt":
        stage = "adopted"
        verdict = f"adopt ({last_decision.get('version', latest_rel or 'v1')})"
        ver = str(last_decision.get("version") or latest_rel or "v1")
        if (pack.deliveries_dir / skill / ver / f"{skill}-{ver}.patch").is_file():
            next_cmd = f"已完成交付（全部完成后跑 batch-matrix）"
        else:
            next_cmd = f"python scripts/harness.py deliver --pack {pack.name} --skill {skill} --version {ver}"
    elif last_decision and last_decision.get("verdict") == "reject":
        stage = "rejected"
        verdict = f"reject ({last_decision.get('version', '')})"
        next_cmd = f"python scripts/harness.py skill rotate-holdout --pack {pack.name} --skill {skill}"
    elif not lock_ok:
        stage = "holdout_tampered"
        verdict = "holdout_tampered"
        next_cmd = f"python scripts/harness.py skill lock-dataset --pack {pack.name} --skill {skill}"
    elif gate_doc is not None or has_export:
        stage = "accepted" if has_export else "holdout_done"
        g = (gate_doc or {}).get("gate") or {}
        verdict = str(g.get("verdict_code") or ("adopt" if has_export else "-"))
        ver = latest_rel or "v1"
        if not has_export:
            next_cmd = f"python scripts/harness.py export --pack {pack.name} --skill {skill} --version {ver} --change-summary \"<摘要>\""
        else:
            next_cmd = f"python scripts/harness.py decide --pack {pack.name} --skill {skill} --version {ver} --verdict adopt"
    elif latest_rel:
        stage = "frozen"
        next_cmd = f"python scripts/harness.py ship --pack {pack.name} --skill {skill} --version {latest_rel} --change-summary \"<摘要>\""
    elif cand_verified and latest_cand:
        stage = "dev_verified"
        dg = _load_json_safe(runs_dir / f"dev-gate-{latest_cand}.json")
        if dg and isinstance(dg.get("gate"), dict):
            verdict = f"dev:{dg['gate'].get('verdict_code', '-')}"
        next_cmd = f"python scripts/harness.py freeze --pack {pack.name} --skill {skill} --revision {latest_cand} --version v1"
    elif cand_checked and latest_cand:
        stage = "dev_checked"
        next_cmd = f"python scripts/harness.py dev verify --pack {pack.name} --skill {skill} --revision {latest_cand}"
    elif latest_cand:
        stage = "candidate_ready"
        next_cmd = f"python scripts/harness.py dev check --pack {pack.name} --skill {skill} --revision {latest_cand}"
    elif has_dev_base:
        stage = "baselined"
        next_cmd = f"生成 packs/{pack.name}/candidates/{skill}/v1-rc1 后运行 dev check"
    elif is_locked:
        stage = "dataset_locked"
        next_cmd = f"python scripts/harness.py dev baseline --pack {pack.name} --skill {skill}"
    elif has_manifest and has_dev and has_holdout:
        stage = "drafted"
        next_cmd = f"python scripts/harness.py skill lock-dataset --pack {pack.name} --skill {skill}"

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
) -> dict[str, Any]:
    """Persist human adoption verdict (`adopt` / `reject` / `retest`) into state and optional export dir."""
    if verdict not in {"adopt", "reject", "retest"}:
        raise ValueError(f"无效裁决结果 {verdict!r}（仅支持 adopt / reject / retest）")

    entry = {
        "version": version,
        "verdict": verdict,
        "note": note,
        "target_fingerprint": pack.target.fingerprint,
        "decided_at_utc": datetime.now(timezone.utc).isoformat(),
    }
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
