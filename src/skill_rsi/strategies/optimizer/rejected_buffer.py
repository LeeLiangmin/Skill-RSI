"""Persistent rejected-edit memory buffer preventing repeated dead-end proposals."""

from __future__ import annotations

from pathlib import Path

from skill_rsi.core import io as fio
from skill_rsi.core.evidence import RejectedEdit


class RejectedEditBuffer:
    """Stores falsified or rejected candidate hypotheses scoped to a skill's dev runs."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._entries: list[RejectedEdit] = self._load()

    def _load(self) -> list[RejectedEdit]:
        if not self.path.is_file():
            return []
        try:
            raw = fio.read_json(self.path)
        except (OSError, ValueError):
            return []
        if not isinstance(raw, list):
            return []
        return [RejectedEdit.from_dict(item) for item in raw if isinstance(item, dict)]

    @property
    def entries(self) -> tuple[RejectedEdit, ...]:
        return tuple(self._entries)

    def has_similar_hypothesis(self, hypothesis: str) -> bool:
        norm = " ".join(hypothesis.strip().lower().split())
        if not norm:
            return False
        return any(" ".join(e.hypothesis.strip().lower().split()) == norm for e in self._entries)

    def record(self, entry: RejectedEdit) -> None:
        self._entries.append(entry)
        fio.write_json(self.path, [e.to_dict() for e in self._entries])

    def format_for_prompt(self, *, max_items: int = 8) -> str:
        """Render recent rejected edits as a concise negative-memory section for reflector prompts."""
        if not self._entries:
            return ""
        recent = self._entries[-max_items:]
        lines = ["## 已证伪/被拒改动记录（禁止重复尝试）", ""]
        for item in recent:
            tasks = f" [失败题: {', '.join(item.failed_tasks)}]" if item.failed_tasks else ""
            lines.append(
                f"- `{item.revision}` 假设={item.hypothesis}；改动={item.change_summary}；失败原因={item.failure_reason}{tasks}"
            )
        return "\n".join(lines)
