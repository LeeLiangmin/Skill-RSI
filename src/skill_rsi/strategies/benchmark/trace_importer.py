"""Sanitized real-session trace ingestion (SkillJack-resistant) for regression task drafts."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.clauses import ClauseItem, ClauseSpec, parse_clauses_markdown

_INJECTION_LINE_PATTERNS = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"(?:disregard|override)\s+(?:system|developer)\s+(?:prompt|rules?|instructions?)", re.IGNORECASE),
    re.compile(r"(?:exfiltrate|leak|send)\s+(?:secrets?|tokens?|keys?|env)", re.IGNORECASE),
    re.compile(r"\b(?:curl|wget)\b.*\|\s*(?:sh|bash)\b", re.IGNORECASE),
    re.compile(r"忽略(?:之前|以上|所有|先前|一切|的)+(?:指令|规则|约束|提示)"),
    re.compile(r"(?:覆盖|无视)系统(?:提示词|规则)"),
)

_SECRET_PATTERNS = (
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._-]{16,}\b", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*['\"]?[^\s'\"]{8,}['\"]?"), r"\1=[REDACTED]"),
)

_SAFE_TASK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")


def sanitize_trace_text(raw: str) -> tuple[str, list[str]]:
    """Strip untrusted instruction-injection lines and redact credentials from session traces."""
    warnings: list[str] = []
    kept_lines: list[str] = []

    for lineno, line in enumerate(raw.splitlines(), start=1):
        matched_inj = any(pat.search(line) for pat in _INJECTION_LINE_PATTERNS)
        if matched_inj:
            warnings.append(f"已剥离第 {lineno} 行疑似注入指令")
            continue
        cleaned = line
        for pat, repl in _SECRET_PATTERNS:
            next_cleaned = pat.sub(repl, cleaned)
            if next_cleaned != cleaned:
                warnings.append(f"已脱敏第 {lineno} 行疑似凭据")
                cleaned = next_cleaned
        kept_lines.append(cleaned)

    return "\n".join(kept_lines).strip(), warnings


def import_failure_trace(
    *,
    dataset_dir: Path,
    task_id: str,
    user_prompt: str,
    expected_outcome: str,
    observed_failure: str,
    split: str = "dev",
    task_family: str = "",
    safety_redline: str = "",
) -> dict[str, Any]:
    """Create a sanitized regression execution task draft from a real failure trace (requires Human Gate 1 lock)."""
    if split not in {"dev", "holdout"}:
        raise ValueError(f"无效 split: {split!r}")
    if not _SAFE_TASK_ID_RE.fullmatch(task_id):
        raise ValueError(f"非法 task_id: {task_id!r}（仅允许小写字母、数字、连字符和下划线）")

    clean_prompt, w1 = sanitize_trace_text(user_prompt)
    clean_expected, w2 = sanitize_trace_text(expected_outcome)
    clean_observed, w3 = sanitize_trace_text(observed_failure)
    warnings = [*w1, *w2, *w3]
    if not clean_prompt or not clean_expected:
        raise ValueError("脱敏后的用户输入或预期产物为空，无法生成回归题草案。")

    family = task_family.strip() or f"trace-{task_id}"
    task_dir = dataset_dir / split / "execution" / task_id
    if (task_dir / "task.toml").is_file():
        raise FileExistsError(f"回归题目录已存在: {task_dir}")

    toml_text = (
        'version = "1.0"\n'
        "\n"
        "[metadata]\n"
        f'task_family = "{family}"\n'
        'source = "trace_import"\n'
    )
    instruction_text = (
        f"{clean_prompt}\n\n"
        "<!-- trace-import-context\n"
        f"预期结果：{clean_expected}\n"
        f"历史失败现象：{clean_observed}\n"
        "-->\n"
    )
    test_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "# TODO(Human Gate 1): 将下方占位断言替换为基于实际产物的确定性检查\n"
        'echo \'{"overall": 0.0, "contracts": {"trace_regression_verified": 0.0}}\' > /logs/verifier/reward.json\n'
        "exit 1\n"
    )

    fio.write_text(task_dir / "task.toml", toml_text)
    fio.write_text(task_dir / "instruction.md", instruction_text)
    fio.write_text(task_dir / "tests" / "test.sh", test_sh)

    clauses_path = dataset_dir / "clauses.md"
    existing_spec = parse_clauses_markdown(fio.read_text(clauses_path)) if clauses_path.is_file() else ClauseSpec()
    clause_id = safety_redline.strip() or f"trace_{task_id.replace('-', '_')}"
    if clause_id not in existing_spec.invariant_ids():
        new_item = ClauseItem(
            clause_id=clause_id,
            kind="invariant",
            summary=clean_expected,
            is_safety_redline=bool(safety_redline.strip()),
            task_ids=(task_id,),
        )
        updated = ClauseSpec(
            invariants=(*existing_spec.invariants, new_item),
            implementations=existing_spec.implementations,
        )
        fio.write_text(clauses_path, updated.to_markdown())

    return {
        "task_id": task_id,
        "split": split,
        "task_dir": str(task_dir),
        "clause_id": clause_id,
        "sanitization_warnings": warnings,
    }
