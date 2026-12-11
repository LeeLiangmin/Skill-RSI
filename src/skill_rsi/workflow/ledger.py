"""Structured run & iteration ledger (`ledger.jsonl`) for `skill-rsi dev iterate` checkpoints."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.layout import LEDGER_FILE


def generate_run_id(prefix: str = "iter") -> str:
    """Generate a sortable unique run_id (e.g., `iter-20261207T074500Z-a1b2c3`)."""
    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    short_hex = uuid.uuid4().hex[:6]
    clean_prefix = prefix.strip("-") or "run"
    return f"{clean_prefix}-{ts}-{short_hex}"


def ledger_path(runs_dir: Path) -> Path:
    return runs_dir / LEDGER_FILE


def append_ledger_entry(runs_dir: Path, entry: dict[str, Any]) -> Path:
    """Append a structured JSONL event record to `<runs_dir>/ledger.jsonl`."""
    p = ledger_path(runs_dir)
    record = dict(entry)
    record.setdefault("recorded_at_utc", datetime.now(UTC).isoformat())
    fio.append_record(p, record, "ledger-event")
    return p


def load_ledger(runs_dir: Path, run_id: str = "") -> list[dict[str, Any]]:
    """Load ledger entries from `<runs_dir>/ledger.jsonl`, optionally filtered by `run_id`."""
    p = ledger_path(runs_dir)
    if not p.is_file():
        return []
    entries: list[dict[str, Any]] = []
    for raw_line in p.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            doc = json.loads(line)
        except ValueError:
            continue
        if not isinstance(doc, dict):
            continue
        fio.check_record(doc, "ledger-event", source=p)
        if run_id and str(doc.get("run_id") or "") != run_id:
            continue
        entries.append(doc)
    return entries


def load_latest_checkpoint(runs_dir: Path, run_id: str) -> dict[str, Any] | None:
    """Return the latest checkpoint state recorded for `run_id`, or None if not found."""
    entries = load_ledger(runs_dir, run_id=run_id)
    entries = [row for row in entries if row.get("event") != "budget_planned"
               and not str(row.get("event") or "").startswith("usage_")]
    if not entries:
        return None
    state: dict[str, Any] = {
        "run_id": run_id,
        "rounds_executed": 0,
        "total_tokens_used": 0,
        "total_cost_usd": 0.0,
        "best_revision": "",
        "best_pass_rate": -1.0,
        "best_avg_tokens": float("inf"),
        "current_diagnosis_path": "",
        "current_seed_revision": "",
        "no_improve_rounds": 0,
        "last_status": "",
    }
    for row in entries:
        for key in (
            "dev_context",
            "rounds_executed",
            "total_tokens_used",
            "total_cost_usd",
            "best_revision",
            "best_pass_rate",
            "best_avg_tokens",
            "current_diagnosis_path",
            "current_seed_revision",
            "no_improve_rounds",
        ):
            if key in row and row[key] is not None:
                state[key] = row[key]
        if row.get("status"):
            state["last_status"] = str(row["status"])
    return state


def format_ledger_table(entries: list[dict[str, Any]]) -> str:
    """Render concise human-readable ledger summary table."""
    if not entries:
        return "（无台账记录）"
    lines = [
        f"{'Time(UTC)':20s} {'RunID':28s} {'Round':5s} {'Event':22s} {'Rev':10s} {'Tokens':10s} {'Cost($)':9s} Detail",
        "-" * 124,
    ]
    for e in entries:
        ts = str(e.get("recorded_at_utc") or e.get("timestamp_utc") or "")[:19]
        rid = str(e.get("run_id") or "-")[:28]
        rnd = str(e.get("round") if e.get("round") is not None else "-")
        evt = str(e.get("event") or e.get("status") or "-")[:22]
        rev = str(e.get("revision") or e.get("best_revision") or "-")[:10]
        tok = e.get("total_tokens_used")
        tok_s = f"{int(tok):,}" if tok is not None else "-"
        cost = e.get("total_cost_usd")
        cost_s = f"{float(cost):.4f}" if cost is not None else "-"
        detail = str(e.get("exit_reason") or e.get("reason") or e.get("routing_hint") or "")
        lines.append(f"{ts:20s} {rid:28s} {rnd:5s} {evt:22s} {rev:10s} {tok_s:10s} {cost_s:9s} {detail}")
    return "\n".join(lines)
