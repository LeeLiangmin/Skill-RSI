"""Module entrypoint for `python -m skill_rsi`."""

from __future__ import annotations

import sys

from skill_rsi.cli.app import main

if __name__ == "__main__":
    sys.exit(main())
