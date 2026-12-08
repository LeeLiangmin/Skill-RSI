"""全局测试夹具。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


@pytest.fixture(autouse=True)
def _isolated_environ():
    """每个测试结束后恢复环境变量（测试会设置路径变量等）。"""
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)
