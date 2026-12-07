"""运行环境适配与任务执行取证层（L1 + L2）。"""

from .agents import BUILTIN_AGENT_PRESETS, AgentPreset, resolve_harbor_agent_invocation
from .config import (
    REPO_ROOT,
    GoalSpec,
    HostConfig,
    MetaLLMSpec,
    PackConfig,
    SubjectSpec,
    TargetSpec,
    load_host_config,
    load_pack_config,
    resolve_pack_toml,
    resolve_skill_goal,
    slugify_fingerprint,
)
from .env_manager import build_layered_images, run_env_doctor, run_env_prune, run_env_setup
from .executor import BaseExecutor, LocalExecutor, TEXT_SUFFIXES, WslExecutor, make_executor, sync_pack_workspace

__all__ = [
    "BUILTIN_AGENT_PRESETS",
    "AgentPreset",
    "resolve_harbor_agent_invocation",
    "REPO_ROOT",
    "GoalSpec",
    "HostConfig",
    "MetaLLMSpec",
    "PackConfig",
    "SubjectSpec",
    "TargetSpec",
    "load_host_config",
    "load_pack_config",
    "resolve_pack_toml",
    "resolve_skill_goal",
    "slugify_fingerprint",
    "build_layered_images",
    "run_env_doctor",
    "run_env_prune",
    "run_env_setup",
    "BaseExecutor",
    "LocalExecutor",
    "TEXT_SUFFIXES",
    "WslExecutor",
    "make_executor",
    "sync_pack_workspace",
]
