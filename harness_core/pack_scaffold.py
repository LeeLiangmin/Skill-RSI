"""Scaffold a new generic Skill Pack workspace (`packs/<name>/pack.toml` + standard dirs)."""

from __future__ import annotations

from pathlib import Path

from .config import REPO_ROOT

PACK_TOML_TEMPLATE = """\
[pack]
name = "{name}"
description = "{description}"

[upstream]
# 支持任意包含 `<skill>/SKILL.md` 子目录的本地路径列表（相对本 pack.toml 或绝对路径）
roots = [{roots_toml}]
commit = "HEAD"

[image]
tag = "{base_image}"
digest = ""
# 如需自定义项目工具链镜像，取消下方注释并提供 docker/Dockerfile
# dockerfile = "docker/Dockerfile"

[target]
# 内置预设：opencode | claude_code | codex | gemini_cli | qwen_code | custom
preset = "{agent}"
model = "{model}"
api_base_env = "OPENAI_BASE_URL"
api_key_env = "OPENAI_API_KEY"
default_api_base = "https://api.deepseek.com/v1"
judge_model = "deepseek-reasoner"
reflect_model = "deepseek-reasoner"
"""


def init_pack_workspace(
    name: str,
    upstream_roots: list[str],
    base_image: str = "skill-harness/base-agent:latest",
    agent: str = "opencode",
    model: str = "deepseek-compat/deepseek-flash",
    description: str = "",
    out_dir: Path | None = None,
) -> Path:
    pack_dir = (out_dir or (REPO_ROOT / "packs" / name)).resolve()
    pack_toml = pack_dir / "pack.toml"
    if pack_toml.exists():
        raise FileExistsError(f"技能包配置已存在: {pack_toml}")

    for sub in ("datasets", "candidates", "releases", "runs", "exports", "docker"):
        d = pack_dir / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").write_text("", encoding="utf-8")

    rel_roots: list[str] = []
    for r in upstream_roots:
        rp = Path(r).resolve()
        try:
            rel = rp.relative_to(pack_dir).as_posix()
        except ValueError:
            try:
                rel = Path(*([".."] * len(pack_dir.relative_to(REPO_ROOT).parts)), rp.relative_to(REPO_ROOT)).as_posix()
            except ValueError:
                rel = rp.as_posix()
        rel_roots.append(f'"{rel}"')

    content = PACK_TOML_TEMPLATE.format(
        name=name,
        description=description or f"{name} 技能精简与评测工作空间",
        roots_toml=", ".join(rel_roots),
        base_image=base_image,
        agent=agent,
        model=model,
    )
    pack_toml.write_text(content, encoding="utf-8")
    print(f"[PACK_INIT] 已创建通用技能包工作空间: {pack_dir}")
    return pack_dir
