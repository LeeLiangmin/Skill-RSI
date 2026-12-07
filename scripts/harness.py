#!/usr/bin/env python3
"""Compatibility wrapper forwarding `python scripts/harness.py` to `skill-rsi` CLI."""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.cli.app import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
