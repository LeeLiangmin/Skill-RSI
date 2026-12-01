"""Generic Skill Pruning & Evaluation Harness Core Engine.

Decouples execution backend (Local / WSL2), Agent & Model presets,
Docker base image management, and declarative Skill Pack workspaces (`pack.toml`).
"""

__all__ = [
    "agents",
    "config",
    "env_manager",
    "executor",
    "pack_scaffold",
    "workflow",
]
