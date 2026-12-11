"""Read-only aggregation and v2/v3 data-driven adapters for `skill-rsi[ui]`."""

from __future__ import annotations

import difflib
import tomllib
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.layout import PROBES_REPORT_FILE, SUMMARY_FILE, job_name, skill_layout
from skill_rsi.runtime.config import PackConfig, resolve_skill_goal
from skill_rsi.runtime.effective_config import describe_effective_config
from skill_rsi.workflow.checkpoints import progress as read_workflow_progress
from skill_rsi.workflow.ledger import load_ledger
from skill_rsi.workflow.stages import CONTRACTS, check_contract
from skill_rsi.workflow.state import EXCLUDED_TEXT_DIRS, infer_skill_status, load_skill_state, verify_holdout_lock

from .jobs import JobManager
from .registry import WorkspaceRegistry, safe_resolve

MAX_PREVIEW_BYTES = 2 * 1024 * 1024
MAX_PREVIEW_LINES = 2000


def _safe_read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        doc = fio.read_json(path)
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


def _discover_pack_skills(pack: PackConfig) -> list[str]:
    names: set[str] = set()
    if pack.state_dir.is_dir():
        names.update(p.stem for p in pack.state_dir.glob("*.json"))
    for folder in (pack.datasets_dir, pack.releases_dir, pack.deliveries_dir, pack.candidates_dir):
        if folder.is_dir():
            names.update(p.name for p in folder.iterdir() if p.is_dir() and not p.name.startswith("."))
    try:
        names.update(pack.discover_upstream_skills().keys())
    except (OSError, ValueError, KeyError):
        pass
    return sorted(names)


def _list_subdirs(path: Path) -> list[str]:
    if not path.is_dir():
        return []
    return sorted(p.name for p in path.iterdir() if p.is_dir() and not p.name.startswith("."))


def _extract_skill_metrics(pack: PackConfig, skill: str, status_row: dict[str, Any]) -> dict[str, Any] | None:
    """Build v2/v3-compatible metrics summary from gate/summary/ledger files."""
    lay = skill_layout(pack, skill)
    rev = status_row.get("latest_cand") or ""
    ver = status_row.get("latest_release") or ""
    rev = "" if rev == "-" else str(rev)
    ver = "" if ver == "-" else str(ver)

    gate_doc: dict[str, Any] | None = None
    scope = ""
    if ver and lay.holdout_gate_file(ver).is_file():
        gate_doc = _safe_read_json(lay.holdout_gate_file(ver))
        scope = f"holdout ({ver})"
    elif rev and lay.dev_gate_file(rev).is_file():
        gate_doc = _safe_read_json(lay.dev_gate_file(rev))
        scope = f"dev ({rev})"

    ledger_entries = load_ledger(lay.runs_dir)
    rounds: list[dict[str, Any]] = []
    for idx, entry in enumerate(ledger_entries):
        rounds.append(
            {
                "round": entry.get("round", idx),
                "revision": str(entry.get("revision") or entry.get("best_revision") or f"r{idx}"),
                "event": str(entry.get("event") or entry.get("status") or ""),
                "pass_rate": entry.get("best_pass_rate"),
                "total_tokens": entry.get("total_tokens_used"),
                "cost_usd": entry.get("total_cost_usd"),
                "note": str(entry.get("exit_reason") or entry.get("reason") or entry.get("routing_hint") or ""),
                "recorded_at_utc": str(entry.get("recorded_at_utc") or ""),
            }
        )

    exec_summary = None
    if ver:
        exec_summary = _safe_read_json(lay.summary_file(job_name("holdout", "execution", "release", ver)))
    if exec_summary is None and rev:
        for tag in ("3x", ""):
            cand_sum = _safe_read_json(lay.summary_file(job_name("dev", "execution", rev, tag)))
            if cand_sum is not None:
                exec_summary = cand_sum
                if not scope:
                    scope = f"dev {tag or '1x'} ({rev})"
                break

    if gate_doc is None and exec_summary is None and not rounds:
        return None

    gate = (gate_doc.get("gate") if isinstance(gate_doc, dict) else None) or {}
    tok_cmp = gate.get("token_comparison") or {}
    pass_str = "—"
    if isinstance(exec_summary, dict) and exec_summary.get("total_trials"):
        passed = int(exec_summary.get("total_passed", 0))
        total = int(exec_summary.get("total_trials", 0))
        pct = (passed / total * 100.0) if total else 0.0
        pass_str = f"{pct:.1f}%({passed}/{total})"

    token_delta_val = tok_cmp.get("delta_total_pct")
    token_delta_str = f"-{token_delta_val}%" if isinstance(token_delta_val, (int, float)) else "—"

    cards: list[dict[str, Any]] = [
        {"key": "pass_rate", "label": f"执行通过率 ({scope or 'latest'})", "value": pass_str, "tone": "green" if pass_str != "—" else "gray"},
        {"key": "token_delta", "label": "物理总 Token 变化", "value": token_delta_str, "tone": "green" if token_delta_str != "—" else "gray"},
    ]
    if isinstance(tok_cmp.get("delta_task_avg_pct"), (int, float)):
        cards.append(
            {
                "key": "task_avg_delta",
                "label": "单题相对降幅均值",
                "value": f"-{tok_cmp['delta_task_avg_pct']}%",
                "tone": "green",
            }
        )
    if isinstance(exec_summary, dict) and isinstance(exec_summary.get("tool_efficiency"), dict):
        score = exec_summary["tool_efficiency"].get("score")
        if score is not None:
            cards.append({"key": "tool_efficiency", "label": "工具效率分", "value": str(score), "tone": "blue"})
    if gate.get("verdict"):
        cards.append(
            {
                "key": "verdict",
                "label": "门禁结论",
                "value": str(gate["verdict"]),
                "tone": "green" if gate.get("verdict_code") == "adopt" else "amber",
            }
        )

    return {
        "scope": scope,
        "pass_rate": pass_str,
        "token_delta": token_delta_str,
        "base_total_tokens": tok_cmp.get("base_total_physical_tokens"),
        "cand_total_tokens": tok_cmp.get("cand_total_physical_tokens"),
        "cards": cards,
        "rounds": rounds,
        "summary": exec_summary,
    }


def list_workspaces_overview(registry: WorkspaceRegistry, jobs: JobManager) -> dict[str, Any]:
    entries = registry.list_entries()
    workspaces_out: list[dict[str, Any]] = []
    total_skills = 0
    pending_gates = 0
    active_runs = 0

    for entry in entries:
        try:
            pack = registry.load_pack(entry.workspace_id)
        except (OSError, ValueError, KeyError) as exc:
            workspaces_out.append(
                {
                    "workspace_id": entry.workspace_id,
                    "name": entry.path.name,
                    "path": str(entry.path),
                    "source": entry.source,
                    "error": str(exc),
                    "skills": [],
                }
            )
            continue

        skills_out: list[dict[str, Any]] = []
        for sname in _discover_pack_skills(pack):
            total_skills += 1
            row = infer_skill_status(pack, sname)
            lock_info = jobs.lock_state_for(entry.workspace_id, pack, sname)
            if lock_info["state"] != "idle":
                active_runs += 1
            if row["stage"] in {"drafted", "accepted"}:
                pending_gates += 1
            metrics = _extract_skill_metrics(pack, sname, row)
            skills_out.append(
                {
                    "skill": sname,
                    "stage": row["stage"],
                    "stage_source": row["stage_source"],
                    "locked": bool(row["locked"]),
                    "tampered": bool(row["tampered"]),
                    "latest_cand": row["latest_cand"],
                    "latest_release": row["latest_release"],
                    "verdict": row["verdict"],
                    "next_cmd": row["next_cmd"],
                    "lock_state": lock_info["state"],
                    "active_job_id": lock_info["job_id"],
                    "metrics_brief": {
                        "pass_rate": metrics["pass_rate"] if metrics else "—",
                        "token_delta": metrics["token_delta"] if metrics else "—",
                    },
                }
            )

        workspaces_out.append(
            {
                "workspace_id": entry.workspace_id,
                "name": pack.name,
                "path": str(pack.pack_dir),
                "source": entry.source,
                "agent": pack.target.preset,
                "model": pack.target.model,
                "fingerprint": pack.target.fingerprint,
                "eval_profile": pack.eval_profile,
                "error": "",
                "skills": skills_out,
            }
        )

    soft_deleted = registry.list_soft_deleted()
    return {
        "summary": {
            "workspaces": len(workspaces_out),
            "skills": total_skills,
            "pending_gates": pending_gates,
            "active_runs": active_runs,
            "soft_deleted": len(soft_deleted),
        },
        "workspaces": workspaces_out,
        "soft_deleted": soft_deleted,
    }


def get_workspace_config(pack: PackConfig) -> dict[str, Any]:
    eff = describe_effective_config(pack)
    return {
        "name": pack.name,
        "pack_dir": str(pack.pack_dir),
        "base_image": pack.base_image,
        "eval_profile": pack.eval_profile,
        "target": {
            "preset": pack.target.preset,
            "model": pack.target.model,
            "api_base": pack.target.default_api_base,
            "fingerprint": pack.target.fingerprint,
        },
        "meta_llm": {
            "reflect_model": pack.meta_llm.reflect_model,
            "judge_model": pack.meta_llm.judge_model,
            "api_base": pack.meta_llm.default_api_base,
            "secrets_env_file": pack.meta_llm.secrets_env_file,
        },
        "executor": {
            "wsl_distro": pack.host.wsl_distro,
            "secrets_env_file": pack.host.secrets_env_file,
        },
        "effective": eff,
    }


def _collect_text_files(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not root.is_dir():
        return out
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in EXCLUDED_TEXT_DIRS for part in rel.parts) or rel.as_posix() == "CHANGELOG.md":
            continue
        try:
            out[rel.as_posix()] = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        except OSError:
            continue
    return out


def _build_skill_diffs(pack: PackConfig, skill: str, revision: str, version: str) -> list[dict[str, Any]]:
    lay = skill_layout(pack, skill)
    try:
        orig_dir = pack.resolve_upstream_skill_dir(skill)
    except (OSError, ValueError, KeyError, FileNotFoundError):
        orig_dir = None

    target_dir: Path | None = None
    target_label = ""
    if revision and lay.candidate_dir(revision).is_dir():
        target_dir = lay.candidate_dir(revision)
        target_label = revision
    elif version and lay.release_dir(version).is_dir():
        target_dir = lay.release_dir(version)
        target_label = version

    if orig_dir is None or not orig_dir.is_dir() or target_dir is None:
        return []

    orig_map = _collect_text_files(orig_dir)
    cand_map = _collect_text_files(target_dir)
    diffs: list[dict[str, Any]] = []
    for rel_p in sorted(set(orig_map) | set(cand_map)):
        old_text = orig_map.get(rel_p, "")
        new_text = cand_map.get(rel_p, "")
        unified = "".join(
            difflib.unified_diff(
                old_text.splitlines(keepends=True),
                new_text.splitlines(keepends=True),
                fromfile=f"original/{rel_p}",
                tofile=f"{target_label}/{rel_p}",
            )
        )
        diffs.append(
            {
                "path": rel_p,
                "target_label": target_label,
                "orig_chars": len(old_text),
                "cand_chars": len(new_text),
                "changed": old_text != new_text,
                "unified_diff": unified,
                "orig_text": old_text[:64000],
                "cand_text": new_text[:64000],
            }
        )
    return diffs


def get_skill_detail(workspace_id: str, pack: PackConfig, skill: str, jobs: JobManager) -> dict[str, Any]:
    lay = skill_layout(pack, skill)
    status_row = infer_skill_status(pack, skill)
    state_doc = load_skill_state(pack, skill)
    lock_info = jobs.lock_state_for(workspace_id, pack, skill)
    goal = resolve_skill_goal(pack, skill)

    rev = "" if status_row["latest_cand"] == "-" else str(status_row["latest_cand"])
    ver = "" if status_row["latest_release"] == "-" else str(status_row["latest_release"])

    actions: list[dict[str, Any]] = []
    for cmd_name in CONTRACTS:
        err = check_contract(cmd_name, pack, skill, status_row["stage"], rev, ver)
        enabled = err is None and lock_info["state"] == "idle"
        reason = err or ("" if lock_info["state"] == "idle" else "当前技能正被其他任务占用")
        actions.append({"command": cmd_name, "enabled": enabled, "reason": reason})

    return {
        "workspace_id": workspace_id,
        "pack_name": pack.name,
        "skill": skill,
        "fingerprint": pack.target.fingerprint,
        "goal": {
            "mode": goal.goal_mode,
            "min_token_reduction_pct": goal.min_token_reduction_pct,
            "max_chars_budget": goal.max_chars_budget,
        },
        "status": status_row,
        "lock_state": lock_info,
        "actions": actions,
        "candidates": _list_subdirs(lay.candidates_dir),
        "releases": _list_subdirs(lay.releases_dir),
        "deliveries": _list_subdirs(lay.deliveries_dir),
        "stage_history": list(state_doc.get("stage_history") or []),
        "decisions": list(state_doc.get("decisions") or []),
        "metrics": _extract_skill_metrics(pack, skill, status_row),
        "diffs": _build_skill_diffs(pack, skill, rev, ver),
        "recent_jobs": jobs.list_jobs(workspace_id=workspace_id, skill=skill)[:10],
    }


def _parse_task_toml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return {}
    meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    task_tbl = raw.get("task") if isinstance(raw.get("task"), dict) else {}
    agent_tbl = raw.get("agent") if isinstance(raw.get("agent"), dict) else {}
    return {
        "task_family": str(meta.get("task_family") or task_tbl.get("family") or ""),
        "difficulty": str(meta.get("difficulty") or ""),
        "category": str(meta.get("category") or ""),
        "tags": [str(x) for x in (meta.get("tags") or [])],
        "clauses": [str(x) for x in (task_tbl.get("clauses") or [])],
        "timeout_sec": agent_tbl.get("timeout_sec") or task_tbl.get("timeout_sec"),
    }


def _find_latest_review_doc(lay: Any) -> dict[str, Any]:
    wf_prog = read_workflow_progress(lay)
    reviews_root = lay.checkpoints_dir / "reviews"
    review_id = str(wf_prog.get("review") or "")
    chosen_dir: Path | None = None
    if review_id and (reviews_root / review_id).is_dir():
        chosen_dir = reviews_root / review_id
    elif reviews_root.is_dir():
        dirs = sorted((p for p in reviews_root.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime)
        if dirs:
            chosen_dir = dirs[-1]
            review_id = chosen_dir.name
    if chosen_dir is None:
        return {"review_id": "", "review_md": "", "phase": str(wf_prog.get("phase") or "")}
    md_path = chosen_dir / "DATASET_REVIEW.md"
    md_text = md_path.read_text(encoding="utf-8", errors="replace")[:128000] if md_path.is_file() else ""
    return {
        "review_id": review_id,
        "review_md": md_text,
        "phase": str(wf_prog.get("phase") or ""),
    }


def get_dataset_overview(pack: PackConfig, skill: str) -> dict[str, Any]:
    lay = skill_layout(pack, skill)
    ds_dir = lay.dataset_dir
    state_doc = load_skill_state(pack, skill)
    lock_doc = state_doc.get("dataset_lock")
    locked = bool(lock_doc)
    lock_ok, lock_msg = verify_holdout_lock(pack, skill)

    manifest = _safe_read_json(ds_dir / "manifest.json") or {}
    key_review_set = {str(x) for x in (manifest.get("key_review_tasks") or [])}
    clauses_path = ds_dir / "clauses.md"
    clauses_text = clauses_path.read_text(encoding="utf-8", errors="replace") if clauses_path.is_file() else ""

    probes_doc = _safe_read_json(lay.probes_report) or {}
    if not probes_doc:
        sample_probes = pack.pack_dir / "samples" / f"{skill}-e2e" / "artifacts" / "runs" / skill / PROBES_REPORT_FILE
        probes_doc = _safe_read_json(sample_probes) or {}

    probe_by_task: dict[str, Any] = {}
    for item in probes_doc.get("tasks") or []:
        if isinstance(item, dict) and item.get("task"):
            probe_by_task[str(item["task"])] = item

    splits: dict[str, Any] = {}
    for split_name in ("dev", "holdout"):
        exec_dir = ds_dir / split_name / "execution"
        exec_tasks: list[dict[str, Any]] = []
        if exec_dir.is_dir():
            for tdir in sorted(p for p in exec_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
                files = [
                    p.relative_to(ds_dir).as_posix()
                    for p in sorted(tdir.rglob("*"))
                    if p.is_file() and "__pycache__" not in p.parts
                ]
                inst_p = tdir / "instruction.md"
                inst_text = inst_p.read_text(encoding="utf-8", errors="replace").strip() if inst_p.is_file() else ""
                rubric_p = tdir / "tests" / "rubric.md"
                rubric_text = rubric_p.read_text(encoding="utf-8", errors="replace").strip() if rubric_p.is_file() else ""
                flawed_dir = tdir / "tests" / "flawed_samples"
                flawed_cases = (
                    sorted(p.name for p in flawed_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
                    if flawed_dir.is_dir()
                    else []
                )
                meta = _parse_task_toml(tdir / "task.toml")
                exec_tasks.append(
                    {
                        "id": tdir.name,
                        "split": split_name,
                        "is_key_review": tdir.name in key_review_set,
                        "task_family": meta.get("task_family") or "",
                        "difficulty": meta.get("difficulty") or "",
                        "clauses": meta.get("clauses") or [],
                        "timeout_sec": meta.get("timeout_sec"),
                        "instruction": inst_text[:16000],
                        "rubric": rubric_text[:16000],
                        "flawed_cases": flawed_cases,
                        "files": files,
                        "probe": probe_by_task.get(tdir.name),
                    }
                )
        trig_path = ds_dir / split_name / "trigger" / "evals.json"
        trig_doc = _safe_read_json(trig_path) or {}
        trig_evals = [e for e in (trig_doc.get("evals") or []) if isinstance(e, dict)]
        splits[split_name] = {
            "execution": exec_tasks,
            "trigger_count": len(trig_evals),
            "trigger_evals": trig_evals,
            "trigger_notes": str(trig_doc.get("notes") or ""),
            "trigger_file": trig_path.relative_to(ds_dir).as_posix() if trig_path.is_file() else "",
        }

    has_any = any(
        splits[sp]["execution"] or splits[sp]["trigger_count"] > 0 for sp in ("dev", "holdout")
    ) or bool(manifest or clauses_text)

    return {
        "exists": ds_dir.is_dir() and has_any,
        "dataset_rel_dir": ds_dir.resolve().relative_to(pack.pack_dir.resolve()).as_posix()
        if ds_dir.exists() and ds_dir.resolve().is_relative_to(pack.pack_dir.resolve())
        else f"datasets/{skill}",
        "locked": locked,
        "lock_verified": lock_ok,
        "lock_message": lock_msg,
        "dataset_lock": lock_doc,
        "holdout_rotations": list(state_doc.get("holdout_rotations") or []),
        "review": _find_latest_review_doc(lay),
        "manifest": manifest,
        "clauses_text": clauses_text,
        "probes_summary": {
            "passed": probes_doc.get("passed"),
            "passed_tasks": probes_doc.get("passed_tasks"),
            "total_tasks": probes_doc.get("total_tasks"),
            "failed_tasks": list(probes_doc.get("failed_tasks") or []),
        },
        "splits": splits,
    }


def get_gate2_overview(pack: PackConfig, skill: str, version: str = "") -> dict[str, Any]:
    lay = skill_layout(pack, skill)
    state_doc = load_skill_state(pack, skill)
    versions = _list_subdirs(lay.releases_dir)
    target_ver = version or (versions[-1] if versions else "")

    if not target_ver:
        return {"versions": [], "version": "", "ready": False}

    gate_doc = _safe_read_json(lay.holdout_gate_file(target_ver)) or {}
    judge_doc = _safe_read_json(lay.holdout_judge_file(target_ver)) or {}
    export_dir = lay.export_dir(target_ver)
    report_md_path = export_dir / "REPORT.md"
    report_md = report_md_path.read_text(encoding="utf-8", errors="replace") if report_md_path.is_file() else ""

    gate = gate_doc.get("gate") if isinstance(gate_doc.get("gate"), dict) else gate_doc
    criteria: list[dict[str, Any]] = []
    checks = gate.get("checks") or gate.get("criteria") or []
    if isinstance(checks, list):
        for item in checks:
            if isinstance(item, dict):
                criteria.append(
                    {
                        "key": str(item.get("name") or item.get("key") or ""),
                        "label": str(item.get("label") or item.get("name") or ""),
                        "passed": bool(item.get("passed", item.get("ok", False))),
                        "detail": str(item.get("detail") or item.get("message") or ""),
                    }
                )
    elif isinstance(checks, dict):
        for k, v in checks.items():
            passed = bool(v.get("passed", v.get("ok", False))) if isinstance(v, dict) else bool(v)
            detail = str(v.get("detail") or v.get("message") or "") if isinstance(v, dict) else ""
            criteria.append({"key": str(k), "label": str(k), "passed": passed, "detail": detail})

    regressions = list(judge_doc.get("reproducible_regressions") or [])
    dlv_dir = lay.delivery_dir(target_ver)
    patch_file = dlv_dir / f"{skill}-{target_ver}.patch"
    patch_text = patch_file.read_text(encoding="utf-8", errors="replace")[:64000] if patch_file.is_file() else ""
    delivery_md_file = dlv_dir / "DELIVERY.md"
    delivery_md = delivery_md_file.read_text(encoding="utf-8", errors="replace")[:64000] if delivery_md_file.is_file() else ""

    return {
        "versions": versions,
        "version": target_ver,
        "ready": bool(gate_doc or report_md),
        "verdict": gate.get("verdict") or "",
        "verdict_code": gate.get("verdict_code") or "",
        "criteria": criteria,
        "token_comparison": gate.get("token_comparison") or {},
        "judge": {
            "baseline_score": judge_doc.get("baseline_score"),
            "quality_score": judge_doc.get("quality_score"),
            "release_wins": judge_doc.get("release_wins"),
            "ties": judge_doc.get("ties"),
            "original_wins": judge_doc.get("original_wins"),
            "reproducible_regressions": regressions,
        },
        "report_md": report_md,
        "decisions": [d for d in (state_doc.get("decisions") or []) if isinstance(d, dict) and d.get("version") == target_ver],
        "delivered": dlv_dir.is_dir(),
        "patch_filename": patch_file.name if patch_file.is_file() else "",
        "patch_text": patch_text,
        "delivery_md": delivery_md,
    }


def list_artifact_tree(pack: PackConfig, skill: str) -> list[dict[str, Any]]:
    """Return read-only file tree grouped under datasets, deliverables, and runs/exports/candidates."""
    lay = skill_layout(pack, skill)
    roots: list[tuple[str, Path]] = [
        ("datasets", lay.dataset_dir),
        ("state", lay.state_file),
        ("releases", lay.releases_dir),
        ("deliveries", lay.deliveries_dir),
        ("candidates", lay.candidates_dir),
        ("runs", lay.runs_dir),
        ("exports", lay.exports_dir),
    ]
    ws_root = pack.pack_dir.resolve()
    items: list[dict[str, Any]] = []
    for group, target in roots:
        if target.is_file():
            try:
                rel = target.resolve().relative_to(ws_root).as_posix()
            except ValueError:
                continue
            items.append(
                {
                    "group": group,
                    "path": rel,
                    "rel": target.name,
                    "name": target.name,
                    "size": target.stat().st_size,
                }
            )
        elif target.is_dir():
            count = 0
            target_resolved = target.resolve()
            for p in sorted(target.rglob("*")):
                if not p.is_file() or "__pycache__" in p.parts:
                    continue
                try:
                    p_res = p.resolve()
                    rel = p_res.relative_to(ws_root).as_posix()
                    rel_in_group = p_res.relative_to(target_resolved).as_posix()
                except ValueError:
                    continue
                items.append(
                    {
                        "group": group,
                        "path": rel,
                        "rel": rel_in_group,
                        "name": p.name,
                        "size": p.stat().st_size,
                    }
                )
                count += 1
                if count >= 400:
                    break
    return items


def read_artifact_preview(pack: PackConfig, rel_path: str) -> dict[str, Any]:
    target = safe_resolve(pack.pack_dir, rel_path)
    if not target.is_file():
        raise FileNotFoundError(f"文件不存在: {rel_path}")
    size = target.stat().st_size
    truncated = size > MAX_PREVIEW_BYTES
    raw = target.read_bytes()[:MAX_PREVIEW_BYTES]
    if b"\x00" in raw[:4096]:
        return {
            "path": rel_path,
            "size": size,
            "binary": True,
            "truncated": truncated,
            "content": "",
        }
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    if len(lines) > MAX_PREVIEW_LINES:
        text = "\n".join(lines[:MAX_PREVIEW_LINES])
        truncated = True
    return {
        "path": rel_path,
        "size": size,
        "binary": False,
        "truncated": truncated,
        "content": text,
    }
