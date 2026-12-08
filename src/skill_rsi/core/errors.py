"""错误分类与 CLI 退出码。

- `0`：成功。
- `1`：判定未通过（由命令自行返回）。
- `2`：用法或配置错误（`ConfigError`、`RecordVersionError`）。
- `3`：前置条件不满足（`PreconditionError`：阶段不符、哈希锁不一致、缺少前置产物、不可变产物已存在）。
- `4`：执行环境错误或运行中断（`ExecutionEnvironmentError`、`KeyboardInterrupt`）。
"""

from __future__ import annotations

from .config_schema import ConfigError
from .io import RecordVersionError

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_PRECONDITION = 3
EXIT_ENVIRONMENT = 4


class PreconditionError(RuntimeError):
    """前置条件不满足（CLI 退出码 3）。"""


class ExecutionEnvironmentError(RuntimeError):
    """执行环境不可用或执行后端命令失败（CLI 退出码 4）。"""


def exit_code_for(exc: BaseException) -> int | None:
    """返回异常对应的退出码；未归类的异常返回 `None`（按程序错误处理）。"""
    if isinstance(exc, (ConfigError, RecordVersionError)):
        return EXIT_USAGE
    if isinstance(exc, PreconditionError):
        return EXIT_PRECONDITION
    if isinstance(exc, (ExecutionEnvironmentError, KeyboardInterrupt)):
        return EXIT_ENVIRONMENT
    return None
