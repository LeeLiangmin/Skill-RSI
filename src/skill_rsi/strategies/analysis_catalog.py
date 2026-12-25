"""Load only the bundled, versioned methods for semantic analysis."""

from __future__ import annotations

import re
from pathlib import Path

from skill_rsi.core import io as fio
from skill_rsi.core.config_schema import ConfigError
from skill_rsi.core.evidence import fingerprint

METHODS = ("general-analysis", "assessment-planning")


def analysis_catalog(names=METHODS) -> dict[str, dict[str, str]]:
    root = Path(__file__).resolve().parents[1] / "assets" / "analysis"
    methods = {}
    for name in names:
        if name not in METHODS:
            raise ConfigError("未知分析方法")
        text = fio.read_text(root / name / "SKILL.md")
        # Intentionally restricted frontmatter for the built-ins. No external YAML dependency.
        match = re.fullmatch(
            r'---\nname: ([\w-]+)\ndescription: ([^\n]+)\nmetadata:\n  version: "(\d+)"\n---\n([\s\S]+)', text
        )
        if not match or match[1] != name or not match[4].strip():
            raise ConfigError(f"分析方法格式无效 {name}")
        methods[name] = {
            "ref": f"{name}@{match[3]}",
            "description": match[2],
            "body": match[4].strip(),
            "digest": fingerprint(text),
        }
    return methods
