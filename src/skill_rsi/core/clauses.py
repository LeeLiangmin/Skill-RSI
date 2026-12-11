"""Contract vs implementation clause specification for benchmark generation and grading."""

from __future__ import annotations

import re
from dataclasses import dataclass

CLAUSE_KINDS = frozenset({"invariant", "implementation"})
_BULLET_RE = re.compile(
    r"^\s*[-*]\s+(?:\[(?P<tag>REDLINE|INVARIANT|IMPLEMENTATION)\]\s+)?`?(?P<cid>[A-Za-z0-9_.-]+)`?\s*[:：]\s*(?P<summary>.+?)\s*$"
)
_TASK_REF_RE = re.compile(r"\((?:tasks?|题号)\s*[:：]\s*([^)]+)\)\s*$")


@dataclass(frozen=True)
class ClauseItem:
    """A single clause extracted from a skill, classified as invariant or implementation."""

    clause_id: str
    kind: str  # "invariant" | "implementation"
    summary: str
    is_safety_redline: bool = False
    task_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.kind not in CLAUSE_KINDS:
            raise ValueError(f"无效 clause kind: {self.kind!r}")


@dataclass(frozen=True)
class ClauseSpec:
    """Separated invariants (enter test.sh) and implementation details (free to optimize)."""

    invariants: tuple[ClauseItem, ...] = ()
    implementations: tuple[ClauseItem, ...] = ()

    @property
    def all_items(self) -> tuple[ClauseItem, ...]:
        return self.invariants + self.implementations

    def safety_redline_ids(self) -> frozenset[str]:
        return frozenset(item.clause_id for item in self.invariants if item.is_safety_redline)

    def invariant_ids(self) -> frozenset[str]:
        return frozenset(item.clause_id for item in self.invariants)

    def implementation_ids(self) -> frozenset[str]:
        return frozenset(item.clause_id for item in self.implementations)

    def to_markdown(self) -> str:
        lines = [
            "# 条款拆解（Invariants / Implementation 分离）",
            "",
            "## Invariants",
            "",
        ]
        if self.invariants:
            for item in self.invariants:
                tag = "[REDLINE] " if item.is_safety_redline else ""
                suffix = f" (tasks: {', '.join(item.task_ids)})" if item.task_ids else ""
                lines.append(f"- {tag}`{item.clause_id}`: {item.summary}{suffix}")
        else:
            lines.append("- （无）")
        lines.extend(["", "## Implementation", ""])
        if self.implementations:
            for item in self.implementations:
                lines.append(f"- `{item.clause_id}`: {item.summary}")
        else:
            lines.append("- （无）")
        lines.append("")
        return "\n".join(lines)


def parse_clauses_markdown(text: str) -> ClauseSpec:
    """Parse `clauses.md` into separated Invariants and Implementation clauses.

    Legacy flat `clauses.md` files without section headings default to `invariant`.
    """
    invariants: list[ClauseItem] = []
    implementations: list[ClauseItem] = []
    section = "invariant"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            low = line.lstrip("#").strip().lower()
            if "implementation" in low or "内部实现" in low or "实现步骤" in low:
                section = "implementation"
            elif "invariant" in low or "结果与红线" in low or "核心契约" in low:
                section = "invariant"
            continue

        match = _BULLET_RE.match(raw_line)
        if not match:
            continue
        tag = (match.group("tag") or "").upper()
        cid = match.group("cid").strip()
        summary = match.group("summary").strip()

        task_ids: tuple[str, ...] = ()
        task_match = _TASK_REF_RE.search(summary)
        if task_match:
            task_ids = tuple(t.strip() for t in re.split(r"[,，、\s]+", task_match.group(1)) if t.strip())
            summary = summary[: task_match.start()].strip()

        kind = "implementation" if (tag == "IMPLEMENTATION" or section == "implementation") else "invariant"
        is_redline = tag == "REDLINE" or (
            kind == "invariant" and any(k in cid.lower() for k in ("redline", "untouched", "no_premature", "confirm"))
        )
        item = ClauseItem(
            clause_id=cid,
            kind=kind,
            summary=summary,
            is_safety_redline=is_redline,
            task_ids=task_ids,
        )
        if kind == "implementation":
            implementations.append(item)
        else:
            invariants.append(item)

    return ClauseSpec(invariants=tuple(invariants), implementations=tuple(implementations))
