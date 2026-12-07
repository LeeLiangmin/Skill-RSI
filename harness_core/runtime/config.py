"""Declarative configuration loader for `harness.toml` (host backend) and `pack.toml` (skill pack)."""

from __future__ import annotations

import json
import os
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


def slugify_fingerprint(agent: str, model: str) -> str:
    """Build filesystem-safe `<agent>__<model>` fingerprint for run isolation."""
    a = re.sub(r"[^a-zA-Z0-9._-]+", "-", agent.strip()).strip("-").lower() or "agent"
    m = re.sub(r"[^a-zA-Z0-9._-]+", "-", model.strip()).strip("-").lower() or "model"
    return f"{a}__{m}"


@dataclass
class GoalSpec:
    """Dual-mode optimization goal specification (`prune` vs `enhance`)."""

    goal_mode: str = "prune"  # "prune" | "enhance"
    min_token_reduction_pct: float = 5.0
    max_chars_budget: int | None = None
    max_tokens_budget: int | None = None

    def validate(self) -> None:
        mode = self.goal_mode.strip().lower()
        if mode not in {"prune", "enhance"}:
            raise ValueError(f"无效 goal_mode: {self.goal_mode!r}（仅支持 'prune' 或 'enhance'）")
        self.goal_mode = mode


@dataclass
class HostConfig:
    backend: str = "auto"  # "auto" | "local" | "wsl"
    wsl_distro: str = "RustPilot"
    remote_root: str = "/srv/pilot"
    venv_dir: str = "/srv/pilot/venv"
    secrets_env_file: str = "/root/.pilot-secrets/deepseek.env"
    container_uid: int = 1000
    container_user: str = "pilot"
    price_file: Path = field(default_factory=lambda: REPO_ROOT / "configs" / "model-prices.json")

    def resolved_backend(self) -> str:
        if self.backend in {"local", "wsl"}:
            return self.backend
        return "wsl" if sys.platform.startswith("win") else "local"


@dataclass
class MetaLLMSpec:
    """Configuration for offline/meta LLM roles (GEPA reflector & blind A/B judge)."""

    reflect_model: str = "deepseek-reasoner"
    judge_model: str = "deepseek-reasoner"
    api_base_env: str = "OPENAI_BASE_URL"
    api_key_env: str = "OPENAI_API_KEY"
    default_api_base: str = "https://api.deepseek.com/v1"
    secrets_env_file: str = ""


@dataclass
class TargetSpec:
    preset: str = "opencode"  # opencode | claude_code | codex | gemini_cli | qwen_code | custom
    harbor_agent: str = ""
    model: str = "deepseek-compat/deepseek-flash"
    api_base_env: str = ""
    api_key_env: str = ""
    default_api_base: str = ""
    agent_kwargs: dict[str, Any] = field(default_factory=dict)
    early_stop_capable: bool = True
    judge_model: str = "deepseek-reasoner"
    reflect_model: str = "deepseek-reasoner"

    @property
    def fingerprint(self) -> str:
        ag = self.preset if self.preset != "custom" else (self.harbor_agent or "custom")
        return slugify_fingerprint(ag, self.model)


SubjectSpec = TargetSpec


@dataclass
class PackConfig:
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

    @property
    def datasets_dir(self) -> Path:
        return self.pack_dir / "datasets"

    @property
    def candidates_dir(self) -> Path:
        return self.pack_dir / "candidates"

    @property
    def releases_dir(self) -> Path:
        return self.pack_dir / "releases"

    @property
    def runs_dir(self) -> Path:
        return self.pack_dir / "runs"

    @property
    def exports_dir(self) -> Path:
        return self.pack_dir / "exports"

    @property
    def state_dir(self) -> Path:
        return self.pack_dir / "state"

    @property
    def deliveries_dir(self) -> Path:
        return self.pack_dir / "deliveries"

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
        raise FileNotFoundError(f"未在技能包 {self.name!r} 的上游目录 [{roots_str}] 中找到含 SKILL.md 的技能: {skill}")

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


def resolve_skill_goal(pack: PackConfig, skill: str) -> GoalSpec:
    """Resolve effective GoalSpec by merging `pack.toml [goal]` with `datasets/<skill>/manifest.json`."""
    goal = GoalSpec(
        goal_mode=pack.goal.goal_mode,
        min_token_reduction_pct=pack.goal.min_token_reduction_pct,
        max_chars_budget=pack.goal.max_chars_budget,
        max_tokens_budget=pack.goal.max_tokens_budget,
    )
    manifest_p = pack.datasets_dir / skill / "manifest.json"
    if manifest_p.is_file():
        try:
            mf = json.loads(manifest_p.read_text(encoding="utf-8-sig"))
            if isinstance(mf, dict):
                if mf.get("goal_mode"):
                    goal.goal_mode = str(mf["goal_mode"]).strip().lower()
                if mf.get("min_token_reduction_pct") is not None:
                    goal.min_token_reduction_pct = float(mf["min_token_reduction_pct"])
                if mf.get("max_chars_budget") is not None:
                    goal.max_chars_budget = int(mf["max_chars_budget"])
                if mf.get("max_tokens_budget") is not None:
                    goal.max_tokens_budget = int(mf["max_tokens_budget"])
        except Exception:
            pass
    goal.validate()
    return goal


def load_host_config(explicit_path: Path | None = None) -> HostConfig:
    cfg_path = explicit_path
    if cfg_path is None:
        env_p = os.environ.get("SKILL_HARNESS_CONFIG", "").strip()
        if env_p:
            cfg_path = Path(env_p)
        elif (REPO_ROOT / "configs" / "harness.toml").is_file():
            cfg_path = REPO_ROOT / "configs" / "harness.toml"

    hc = HostConfig()
    if cfg_path is not None and cfg_path.is_file():
        raw = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        ex = raw.get("executor") or {}
        hc.backend = str(ex.get("backend", hc.backend))
        hc.wsl_distro = str(ex.get("wsl_distro", hc.wsl_distro))
        hc.remote_root = str(ex.get("remote_root", hc.remote_root))
        hc.venv_dir = str(ex.get("venv_dir", hc.venv_dir))
        hc.secrets_env_file = str(ex.get("secrets_env_file", hc.secrets_env_file))
        hc.container_uid = int(ex.get("container_uid", hc.container_uid))
        hc.container_user = str(ex.get("container_user", hc.container_user))
        if ex.get("price_file"):
            pp = Path(ex["price_file"])
            hc.price_file = pp if pp.is_absolute() else (REPO_ROOT / pp).resolve()
    return hc


def resolve_pack_toml(pack_arg: str) -> Path:
    p = Path(pack_arg)
    if p.is_file() and p.name.endswith(".toml"):
        return p.resolve()
    if p.is_dir() and (p / "pack.toml").is_file():
        return (p / "pack.toml").resolve()
    by_name = REPO_ROOT / "packs" / pack_arg / "pack.toml"
    if by_name.is_file():
        return by_name.resolve()
    raise FileNotFoundError(f"未找到技能包配置文件: {pack_arg} (已检查路径与 {by_name})")


def load_pack_config(
    pack_arg: str = "rustbot",
    host_cfg: HostConfig | None = None,
    override_agent: str = "",
    override_model: str = "",
    override_api_base: str = "",
    override_secrets_file: str = "",
) -> PackConfig:
    toml_path = resolve_pack_toml(pack_arg)
    pack_dir = toml_path.parent
    raw = tomllib.loads(toml_path.read_text(encoding="utf-8"))

    hc = host_cfg or load_host_config()
    if "executor" in raw:
        ex = raw["executor"]
        hc.backend = str(ex.get("backend", hc.backend))
        hc.wsl_distro = str(ex.get("wsl_distro", hc.wsl_distro))
        hc.remote_root = str(ex.get("remote_root", hc.remote_root))
        hc.venv_dir = str(ex.get("venv_dir", hc.venv_dir))
        hc.secrets_env_file = str(ex.get("secrets_env_file", hc.secrets_env_file))
    if override_secrets_file:
        hc.secrets_env_file = override_secrets_file

    pk = raw.get("pack") or {}
    name = str(pk.get("name") or pack_dir.name)
    desc = str(pk.get("description") or "")
    eval_profile = str(pk.get("eval_profile") or "standard").strip().lower()
    if eval_profile not in {"standard", "lite"}:
        raise ValueError(f"pack.toml 中 eval_profile 无效: {eval_profile!r}（仅支持 'standard' 或 'lite'）")

    gl = raw.get("goal") or {}
    goal = GoalSpec(
        goal_mode=str(gl.get("goal_mode") or "prune").strip().lower(),
        min_token_reduction_pct=float(gl.get("min_token_reduction_pct", 5.0)),
        max_chars_budget=int(gl["max_chars_budget"]) if gl.get("max_chars_budget") is not None else None,
        max_tokens_budget=int(gl["max_tokens_budget"]) if gl.get("max_tokens_budget") is not None else None,
    )
    goal.validate()

    up = raw.get("upstream") or {}
    raw_roots = up.get("roots") or []
    upstream_roots = [
        (Path(r) if Path(r).is_absolute() else (pack_dir / r)).resolve()
        for r in raw_roots
    ]
    upstream_commit = str(up.get("commit") or "untracked")

    im = raw.get("image") or {}
    base_image = str(im.get("tag") or "skill-harness/base-agent:latest")
    base_image_digest = str(im.get("digest") or "")
    dockerfile_rel = str(im.get("dockerfile") or "").strip()
    dockerfile = (
        (Path(dockerfile_rel) if Path(dockerfile_rel).is_absolute() else (pack_dir / dockerfile_rel)).resolve()
        if dockerfile_rel
        else None
    )
    ctx_roots: dict[str, Path] = {}
    for k, v in (im.get("context_staging") or {}).items():
        vp = Path(v)
        ctx_roots[str(k)] = (vp if vp.is_absolute() else (pack_dir / vp)).resolve()

    container_ro = str(im.get("container_readonly_root") or "")
    preserve_ro = [str(x) for x in (im.get("preserve_readonly_subdirs") or [])]

    trig_cfg = raw.get("trigger") or {}
    default_trig_ws = {str(k): str(v) for k, v in (trig_cfg.get("workspace_files") or {}).items()}

    tg = raw.get("subject") or raw.get("target") or {}
    raw_preset = str(tg.get("preset") or "opencode")
    effective_preset = str(override_agent or raw_preset)
    agent_overridden = bool(override_agent and override_agent != raw_preset)

    if agent_overridden:
        subj_api_base_env = ""
        subj_api_key_env = ""
        subj_default_api_base = str(override_api_base or "")
    else:
        subj_api_base_env = str(tg.get("api_base_env") or "")
        subj_api_key_env = str(tg.get("api_key_env") or "")
        subj_default_api_base = str(override_api_base or tg.get("default_api_base") or "")

    ml = raw.get("meta_llm") or {}
    meta_llm = MetaLLMSpec(
        reflect_model=str(ml.get("reflect_model") or tg.get("reflect_model") or "deepseek-reasoner"),
        judge_model=str(ml.get("judge_model") or tg.get("judge_model") or "deepseek-reasoner"),
        api_base_env=str(ml.get("api_base_env") or tg.get("api_base_env") or "OPENAI_BASE_URL"),
        api_key_env=str(ml.get("api_key_env") or tg.get("api_key_env") or "OPENAI_API_KEY"),
        default_api_base=str(ml.get("default_api_base") or tg.get("default_api_base") or "https://api.deepseek.com/v1"),
        secrets_env_file=str(ml.get("secrets_env_file") or ""),
    )

    target = TargetSpec(
        preset=effective_preset,
        harbor_agent=str(tg.get("harbor_agent") or ""),
        model=str(override_model or tg.get("model") or "deepseek-compat/deepseek-flash"),
        api_base_env=subj_api_base_env,
        api_key_env=subj_api_key_env,
        default_api_base=subj_default_api_base,
        agent_kwargs=dict(tg.get("agent_kwargs") or {}),
        early_stop_capable=bool(tg.get("early_stop_capable", True)),
        judge_model=meta_llm.judge_model,
        reflect_model=meta_llm.reflect_model,
    )

    return PackConfig(
        name=name,
        pack_dir=pack_dir,
        pack_toml_path=toml_path,
        description=desc,
        upstream_roots=upstream_roots,
        upstream_commit=upstream_commit,
        base_image=base_image,
        base_image_digest=base_image_digest,
        dockerfile=dockerfile,
        docker_context_roots=ctx_roots,
        container_readonly_root=container_ro,
        preserve_readonly_subdirs=preserve_ro,
        target=target,
        host=hc,
        meta_llm=meta_llm,
        goal=goal,
        eval_profile=eval_profile,
        default_trigger_workspace=default_trig_ws,
    )
