"""Domain models for configuration, goals, targets, and workspace directory layouts."""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .defaults import DEFAULT_API_BASE, DEFAULT_META_MODEL, DEFAULT_SUBJECT_MODEL

# 过程产物根目录名（工作区内，不入库）
ARTIFACTS_DIRNAME = ".artifacts"
ARTIFACT_SUBDIRS = ("candidates", "runs", "exports", "archive")


def _default_price_file() -> Path:
    return Path(__file__).resolve().parents[1] / "assets" / "configs" / "model-prices.json"


def slugify_fingerprint(agent: str, model: str) -> str:
    """Build filesystem-safe `<agent>__<model>` fingerprint for run isolation."""
    a = re.sub(r"[^a-zA-Z0-9._-]+", "-", agent.strip()).strip("-").lower() or "agent"
    m = re.sub(r"[^a-zA-Z0-9._-]+", "-", model.strip()).strip("-").lower() or "model"
    return f"{a}__{m}"


@dataclass
class GoalSpec:
    """Optimization goal specification (`prune` | `enhance` | `repair` | `adapt`)."""

    goal_mode: str = "prune"
    min_token_reduction_pct: float = 5.0
    max_chars_budget: int | None = None
    max_tokens_budget: int | None = None

    def validate(self) -> None:
        mode = self.goal_mode.strip().lower()
        if mode not in {"prune", "enhance", "repair", "adapt"}:
            raise ValueError(f"无效 goal_mode: {self.goal_mode!r}（仅支持 'prune'、'enhance'、'repair' 或 'adapt'）")
        self.goal_mode = mode


@dataclass
class HostConfig:
    """Host backend configuration (`local` / `wsl` / `auto`)."""

    backend: str = "auto"
    wsl_distro: str = ""
    remote_root: str = "/srv/pilot"
    venv_dir: str = "/srv/pilot/venv"
    secrets_env_file: str = "/root/.pilot-secrets/llm.env"
    container_uid: int = 1000
    container_user: str = "pilot"
    price_file: Path = field(default_factory=_default_price_file)
    # 宿主机 `[paths]` 表：供 pack.toml 中 `${NAME}` 路径变量引用（环境变量优先）
    paths: dict[str, str] = field(default_factory=dict)

    def resolved_backend(self) -> str:
        if self.backend in {"local", "wsl"}:
            return self.backend
        return "wsl" if sys.platform.startswith("win") else "local"


@dataclass
class MetaLLMSpec:
    """Configuration for offline/meta LLM roles (GEPA reflector & blind A/B judge)."""

    reflect_model: str = DEFAULT_META_MODEL
    judge_model: str = DEFAULT_META_MODEL
    api_base_env: str = "OPENAI_BASE_URL"
    api_key_env: str = "OPENAI_API_KEY"
    default_api_base: str = DEFAULT_API_BASE
    secrets_env_file: str = ""


@dataclass
class TargetSpec:
    """Subject agent and model specification."""

    preset: str = "opencode"
    harbor_agent: str = ""
    model: str = DEFAULT_SUBJECT_MODEL
    api_base_env: str = ""
    api_key_env: str = ""
    default_api_base: str = ""
    agent_kwargs: dict[str, Any] = field(default_factory=dict)
    early_stop_capable: bool = True
    judge_model: str = DEFAULT_META_MODEL
    reflect_model: str = DEFAULT_META_MODEL

    @property
    def fingerprint(self) -> str:
        ag = self.preset if self.preset != "custom" else (self.harbor_agent or "custom")
        return slugify_fingerprint(ag, self.model)


SubjectSpec = TargetSpec


@dataclass
class PackConfig:
    """Resolved workspace configuration separating controlled assets and `.artifacts/`."""

    name: str
    pack_dir: Path
    pack_toml_path: Path
    description: str
    upstream_roots: list[Path]
    upstream_commit: str
    base_image: str
    base_image_digest: str
    dockerfile: Path | None
    docker_context_roots: dict[str, Path]
    container_readonly_root: str
    preserve_readonly_subdirs: list[str]
    target: TargetSpec
    host: HostConfig
    meta_llm: MetaLLMSpec = field(default_factory=MetaLLMSpec)
    goal: GoalSpec = field(default_factory=GoalSpec)
    eval_profile: str = "standard"
    default_trigger_workspace: dict[str, str] = field(default_factory=dict)
    # pack.toml 中引用但宿主机未提供的 `${NAME}` 路径变量名
    unresolved_path_vars: list[str] = field(default_factory=list)
    # 受控资产目录（pack.toml 的 [layout] 表，已解析为绝对路径）；缺省为工作区内同名子目录
    layout: dict[str, Path] = field(default_factory=dict)

    def _resolve_artifact_subdir(self, name: str) -> Path:
        """过程产物统一位于 `<workspace>/.artifacts/<name>`。"""
        return self.pack_dir / ARTIFACTS_DIRNAME / name

    def _layout_dir(self, name: str) -> Path:
        return self.layout.get(name) or (self.pack_dir / name)

    def rel(self, path: Path | str) -> str:
        """写入状态、清单与报告时使用：工作区及受控资产目录内的路径转为相对工作区的 POSIX 路径，其余保持绝对路径。"""
        p = Path(path).resolve()
        roots = [self.pack_dir.resolve()] + [d.resolve() for d in self.layout.values()]
        if any(p == r or r in p.parents for r in roots):
            return Path(os.path.relpath(p, self.pack_dir.resolve())).as_posix()
        return p.as_posix()

    def abspath(self, recorded: Path | str) -> Path:
        """读取 `rel()` 写入的路径；旧记录中的绝对路径原样返回。"""
        p = Path(recorded)
        return p if p.is_absolute() else (self.pack_dir / p).resolve()

    @property
    def datasets_dir(self) -> Path:
        return self._layout_dir("datasets")

    @property
    def releases_dir(self) -> Path:
        return self._layout_dir("releases")

    @property
    def state_dir(self) -> Path:
        return self._layout_dir("state")

    @property
    def deliveries_dir(self) -> Path:
        return self._layout_dir("deliveries")

    @property
    def candidates_dir(self) -> Path:
        return self._resolve_artifact_subdir("candidates")

    @property
    def runs_dir(self) -> Path:
        return self._resolve_artifact_subdir("runs")

    @property
    def exports_dir(self) -> Path:
        return self._resolve_artifact_subdir("exports")

    @property
    def archive_dir(self) -> Path:
        return self._resolve_artifact_subdir("archive")

    def discover_upstream_skills(self) -> dict[str, Path]:
        """Discover all `<skill_name>: <skill_dir>` across configured upstream_roots."""
        found: dict[str, Path] = {}
        for root in self.upstream_roots:
            if not root.is_dir():
                continue
            if (root / "SKILL.md").is_file():
                found[root.name] = root.resolve()
                continue
            for child in sorted(root.iterdir()):
                if child.is_dir() and (child / "SKILL.md").is_file():
                    found[child.name] = child.resolve()
        return found

    def resolve_upstream_skill_dir(self, skill: str) -> Path:
        skills = self.discover_upstream_skills()
        if skill in skills:
            return skills[skill]
        roots_str = ", ".join(str(r) for r in self.upstream_roots)
        raise FileNotFoundError(
            f"未在工作区 {self.name!r} 的上游目录 [{roots_str}] 中找到含 SKILL.md 的技能: {skill}"
        )

    def resolve_candidate_dir(self, skill: str, cand_arg: str) -> Path:
        p = Path(cand_arg)
        if p.is_dir():
            return p.resolve()
        by_pack = self.candidates_dir / skill / cand_arg
        if by_pack.is_dir():
            return by_pack.resolve()
        raise FileNotFoundError(f"未找到候选目录: {cand_arg} (亦不存在 {by_pack})")

    def resolve_release_dir(self, skill: str, ver_arg: str) -> Path:
        p = Path(ver_arg)
        if p.is_dir():
            return p.resolve()
        by_pack = self.releases_dir / skill / ver_arg
        if by_pack.is_dir():
            return by_pack.resolve()
        raise FileNotFoundError(f"未找到冻结版本目录: {ver_arg} (亦不存在 {by_pack})")
