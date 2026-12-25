"""Three-layer declarative configuration loader (global -> workspace -> CLI)."""

from __future__ import annotations

import json
import os
import re
import tomllib
from pathlib import Path

from skill_rsi.core.config_schema import (
    HOST_MAP_TABLES,
    HOST_SCHEMA,
    PACK_SCHEMA,
    ConfigError,
    WorkspaceNotFoundError,
    config_schema_version,
    deprecation_notice,
    validate_config,
)
from skill_rsi.core.defaults import DEFAULT_API_BASE, DEFAULT_META_MODEL, DEFAULT_SUBJECT_MODEL
from skill_rsi.core.models import (
    GoalSpec,
    HostConfig,
    MetaLLMSpec,
    PackConfig,
    SubjectSpec,
    TargetSpec,
    slugify_fingerprint,
)

from .assets import get_default_price_file

__all__ = [
    "GoalSpec",
    "HostConfig",
    "MetaLLMSpec",
    "PackConfig",
    "SubjectSpec",
    "TargetSpec",
    "expand_path_vars",
    "find_host_config_path",
    "load_host_config",
    "load_pack_config",
    "read_config_file",
    "resolve_pack_toml",
    "resolve_skill_goal",
    "slugify_fingerprint",
]

_PATH_VAR_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def expand_path_vars(raw: str, host_paths: dict[str, str], unresolved: list[str] | None = None) -> str:
    """Expand `${NAME}` in a pack.toml path: environment variable first, then host `[paths]` table.

    Unresolved names are kept literally (so later "path not found" errors show the variable name)
    and appended to `unresolved` for `env doctor` / `preflight` reporting.
    """

    def _sub(m: re.Match[str]) -> str:
        name = m.group(1)
        val = os.environ.get(name, "").strip() or str(host_paths.get(name, "")).strip()
        if val:
            return val
        if unresolved is not None and name not in unresolved:
            unresolved.append(name)
        return m.group(0)

    return _PATH_VAR_RE.sub(_sub, raw)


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
        except (OSError, ValueError, TypeError):
            pass
    goal.validate()
    return goal


def find_host_config_path(explicit_path: Path | None = None) -> Path | None:
    """宿主配置依次取 `--host-config`、`SKILL_RSI_CONFIG`、`~/.config/skill-rsi/config.toml`，取到第一个即停止。

    弃用位置（`SKILL_HARNESS_CONFIG`、当前目录的 `harness.toml`）在 `v2.x` 中仍生效并提示弃用。
    """
    if explicit_path is not None:
        if not Path(explicit_path).is_file():
            raise ConfigError(f"--host-config 指定的宿主配置不存在: {explicit_path}")
        return Path(explicit_path)
    env_p = os.environ.get("SKILL_RSI_CONFIG", "").strip()
    if env_p:
        if not Path(env_p).is_file():
            raise ConfigError(f"SKILL_RSI_CONFIG 指定的宿主配置不存在: {env_p}")
        return Path(env_p)
    legacy_env = os.environ.get("SKILL_HARNESS_CONFIG", "").strip()
    if legacy_env:
        deprecation_notice("环境变量 SKILL_HARNESS_CONFIG 已弃用，请改用 SKILL_RSI_CONFIG")
        return Path(legacy_env)
    user_cfg = Path.home() / ".config" / "skill-rsi" / "config.toml"
    if user_cfg.is_file():
        return user_cfg
    cwd_cfg = Path.cwd() / "harness.toml"
    if cwd_cfg.is_file():
        deprecation_notice(f"当前目录的 harness.toml 已弃用（{cwd_cfg}），请改用 --host-config 或 SKILL_RSI_CONFIG")
        return cwd_cfg
    return None


def read_config_file(path: Path, kind: str) -> dict:
    """读取并校验配置文件（`kind`：`host` 或 `pack`），返回解析后的 TOML。"""
    try:
        raw = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path}: TOML 语法错误: {exc}") from exc
    if kind == "host":
        errors = validate_config(raw, HOST_SCHEMA, path, HOST_MAP_TABLES)
    else:
        errors = validate_config(raw, PACK_SCHEMA, path)
    if errors:
        raise ConfigError("配置校验未通过：\n  " + "\n  ".join(errors))
    config_schema_version(raw, path)
    if kind == "pack" and "target" in raw:
        deprecation_notice(f"{path} 的 [target] 节名已弃用，请改为 [subject]")
    return raw


def _apply_env_overrides(hc: HostConfig) -> None:
    """环境变量覆盖：优先级高于宿主配置与工作区配置，低于命令行参数。"""
    env_distro = os.environ.get("SKILL_RSI_WSL_DISTRO", "").strip()
    if env_distro:
        hc.wsl_distro = env_distro


def load_host_config(explicit_path: Path | None = None) -> HostConfig:
    """Load global host backend configuration without source-repo path assumptions."""
    cfg_path = find_host_config_path(explicit_path)
    hc = HostConfig(price_file=get_default_price_file())

    if cfg_path is not None and cfg_path.is_file():
        raw = read_config_file(cfg_path, "host")
        ex = raw.get("executor") or {}
        hc.backend = str(ex.get("backend", hc.backend))
        hc.wsl_distro = str(ex.get("wsl_distro", hc.wsl_distro))
        hc.remote_root = str(ex.get("remote_root", hc.remote_root))
        hc.venv_dir = str(ex.get("venv_dir", hc.venv_dir))
        hc.secrets_env_file = str(ex.get("secrets_env_file", hc.secrets_env_file))
        hc.container_uid = int(ex.get("container_uid", hc.container_uid))
        hc.container_user = str(ex.get("container_user", hc.container_user))
        hc.llm_api_key = str(ex.get("llm_api_key", hc.llm_api_key))
        raw_pf = str(ex.get("price_file") or "").strip()
        if raw_pf:
            pp = Path(raw_pf)
            hc.price_file = pp if pp.is_absolute() else (cfg_path.parent / pp).resolve()
        hc.paths = {str(k): str(v) for k, v in (raw.get("paths") or {}).items()}

    _apply_env_overrides(hc)
    return hc


def _resolve_explicit_pack_toml(pack_arg: str) -> Path:
    p = Path(pack_arg)
    if p.is_file() and p.name.endswith(".toml"):
        return p.resolve()
    if p.is_dir() and (p / "pack.toml").is_file():
        return (p / "pack.toml").resolve()

    ws_root = os.environ.get("SKILL_RSI_WORKSPACES_DIR", "").strip()
    if ws_root:
        candidate = Path(ws_root) / pack_arg / "pack.toml"
        if candidate.is_file():
            return candidate.resolve()

    for base in (Path.cwd(), Path.cwd() / "workspaces"):
        candidate = base / pack_arg / "pack.toml"
        if candidate.is_file():
            return candidate.resolve()

    raise WorkspaceNotFoundError(
        f"未找到实验工作区配置文件: {pack_arg!r}（请传入 --workspace <工作区目录或 pack.toml 路径>）"
    )


def resolve_pack_toml(pack_arg: str = "") -> Path:
    """Resolve `pack.toml` via explicit arg, `SKILL_RSI_WORKSPACE`, or cwd upward discovery."""
    clean = pack_arg.strip()
    if clean:
        return _resolve_explicit_pack_toml(clean)

    env_ws = os.environ.get("SKILL_RSI_WORKSPACE", "").strip()
    if env_ws:
        return _resolve_explicit_pack_toml(env_ws)

    cur = Path.cwd().resolve()
    for parent in (cur, *cur.parents):
        cand = parent / "pack.toml"
        if cand.is_file():
            return cand

    raise WorkspaceNotFoundError(
        "未指定实验工作区，且当前目录及上级目录均未找到 pack.toml。"
        "请传入 --workspace <dir|pack.toml> 或设置环境变量 SKILL_RSI_WORKSPACE。"
    )


def load_pack_config(
    pack_arg: str = "",
    host_cfg: HostConfig | None = None,
    override_agent: str = "",
    override_model: str = "",
    override_api_base: str = "",
    override_secrets_file: str = "",
) -> PackConfig:
    toml_path = resolve_pack_toml(pack_arg)
    pack_dir = toml_path.parent
    raw = read_config_file(toml_path, "pack")

    hc = host_cfg or load_host_config()
    if "executor" in raw:
        ex = raw["executor"]
        hc.backend = str(ex.get("backend", hc.backend))
        hc.wsl_distro = str(ex.get("wsl_distro", hc.wsl_distro))
        hc.remote_root = str(ex.get("remote_root", hc.remote_root))
        hc.venv_dir = str(ex.get("venv_dir", hc.venv_dir))
        hc.secrets_env_file = str(ex.get("secrets_env_file", hc.secrets_env_file))
        _apply_env_overrides(hc)
    if override_secrets_file:
        hc.secrets_env_file = override_secrets_file

    pk = raw.get("pack") or {}
    name = str(pk.get("name") or pack_dir.name)
    desc = str(pk.get("description") or "")
    eval_profile = str(pk.get("eval_profile") or "standard").strip().lower()

    gl = raw.get("goal") or {}
    goal = GoalSpec(
        goal_mode=str(gl.get("goal_mode") or "prune").strip().lower(),
        min_token_reduction_pct=float(gl.get("min_token_reduction_pct", 5.0)),
        max_chars_budget=int(gl["max_chars_budget"]) if gl.get("max_chars_budget") is not None else None,
        max_tokens_budget=int(gl["max_tokens_budget"]) if gl.get("max_tokens_budget") is not None else None,
    )
    try:
        goal.validate()
    except ValueError as exc:
        raise ConfigError(f"{toml_path}: [goal] {exc}") from exc

    up = raw.get("upstream") or {}
    raw_roots = up.get("roots") or []
    unresolved_vars: list[str] = []

    def _pack_path(raw_path: str) -> Path:
        p = Path(expand_path_vars(str(raw_path), hc.paths, unresolved_vars))
        return (p if p.is_absolute() else (pack_dir / p)).resolve()

    upstream_roots = [_pack_path(r) for r in raw_roots]
    upstream_commit = str(up.get("commit") or "untracked")

    im = raw.get("image") or {}
    base_image = str(im.get("tag") or "skill-harness/base-agent:latest")
    base_image_digest = str(im.get("digest") or "")
    dockerfile_rel = str(im.get("dockerfile") or "").strip()
    dockerfile = _pack_path(dockerfile_rel) if dockerfile_rel else None
    ctx_roots: dict[str, Path] = {}
    for k, v in (im.get("context_staging") or {}).items():
        ctx_roots[str(k)] = _pack_path(str(v))

    container_ro = str(im.get("container_readonly_root") or "")
    preserve_ro = [str(x) for x in (im.get("preserve_readonly_subdirs") or [])]

    layout: dict[str, Path] = {}
    for key, val in (raw.get("layout") or {}).items():
        layout[key] = _pack_path(str(val))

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
        reflect_model=str(ml.get("reflect_model") or tg.get("reflect_model") or DEFAULT_META_MODEL),
        judge_model=str(ml.get("judge_model") or tg.get("judge_model") or DEFAULT_META_MODEL),
        api_base_env=str(ml.get("api_base_env") or tg.get("api_base_env") or "OPENAI_BASE_URL"),
        api_key_env=str(ml.get("api_key_env") or tg.get("api_key_env") or "OPENAI_API_KEY"),
        default_api_base=str(ml.get("default_api_base") or tg.get("default_api_base") or DEFAULT_API_BASE),
        secrets_env_file=str(ml.get("secrets_env_file") or ""),
    )

    target = TargetSpec(
        preset=effective_preset,
        harbor_agent=str(tg.get("harbor_agent") or ""),
        model=str(override_model or tg.get("model") or DEFAULT_SUBJECT_MODEL),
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
        unresolved_path_vars=unresolved_vars,
        layout=layout,
    )
