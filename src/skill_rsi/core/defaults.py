"""Single source of built-in model / endpoint defaults.

工作区 `pack.toml` 的 `[subject]` / `[meta_llm]` 与 CLI 参数会覆盖这些值；
更换内置默认底座时只修改本文件。
"""

from __future__ import annotations

# 被测 Agent 预设与底座模型（`[subject]`）
DEFAULT_SUBJECT_PRESET = "opencode"
DEFAULT_SUBJECT_MODEL = "deepseek-compat/deepseek-flash"

# 反思演化与双盲评审模型（`[meta_llm]`）
DEFAULT_META_MODEL = "deepseek-reasoner"

# OpenAI 兼容端点默认地址
DEFAULT_API_BASE = "https://api.deepseek.com/v1"
