"""Environment doctor, automated WSL2 / Linux setup, and layered Docker image builder."""

from __future__ import annotations

import subprocess
from pathlib import Path

from skill_rsi.core.defaults import DEFAULT_API_BASE
from skill_rsi.core.layout import REMOTE_PACKS_DIR, REMOTE_STAGED_DIR, remote_image_build_rel, remote_staged_globs

from .agents import resolve_harbor_agent_invocation
from .assets import get_base_agent_dockerfile_dir
from .config import PackConfig
from .executor import make_executor


def run_env_doctor(pack: PackConfig) -> int:
    """Inspect host, WSL/local backend, Docker daemon, Harbor venv, user uid=1000, secrets, and base image."""
    hc = pack.host
    mode = hc.resolved_backend()
    print(f"=== Environment Doctor (pack={pack.name}, backend={mode}) ===")
    if pack.unresolved_path_vars:
        names = ", ".join(pack.unresolved_path_vars)
        print(
            f"  [WARN] pack.toml 引用的路径变量未定义: {names}。"
            "请设置同名环境变量，或在 ~/.config/skill-rsi/config.toml 的 [paths] 表中配置。"
        )

    if mode == "wsl":
        if not hc.wsl_distro.strip():
            print("  [FAIL] 当前后端为 wsl 但未配置 wsl_distro。请在 ~/.config/skill-rsi/config.toml 设置 wsl_distro，或设置 SKILL_RSI_WSL_DISTRO。")
            return 1
        proc = subprocess.run(
            ["wsl.exe", "-d", hc.wsl_distro, "-u", "root", "--exec", "/usr/bin/true"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            print(f"  [FAIL] WSL 发行版 {hc.wsl_distro!r} 不可用。可执行 `wsl --install -d Ubuntu-24.04` 或在 ~/.config/skill-rsi/config.toml 修改 wsl_distro。")
            return 1
        print(f"  [OK] WSL 发行版可达: {hc.wsl_distro}")

    ex = make_executor(hc)
    inv = resolve_harbor_agent_invocation(pack.target)
    cli_bin = str(inv.get("cli_binary") or "").strip()
    meta_secrets = pack.meta_llm.secrets_env_file.strip()
    meta_probe = ""
    if meta_secrets and meta_secrets != hc.secrets_env_file:
        meta_probe = f"""
if [ -f {meta_secrets!r} ]; then
  MPERM=$(stat -c '%a' {meta_secrets!r} 2>/dev/null || echo unknown)
  echo "META_SECRETS_OK={meta_secrets} (perm=$MPERM)"
else
  echo "META_SECRETS_MISSING={meta_secrets}"
fi"""

    cli_probe = ""
    if cli_bin:
        cli_probe = f"""
if command -v docker >/dev/null 2>&1 && docker image inspect {pack.base_image!r} >/dev/null 2>&1; then
  if docker run --rm --entrypoint "" {pack.base_image!r} sh -c "command -v {cli_bin}" >/dev/null 2>&1; then
    echo "AGENT_CLI_OK={cli_bin} (in {pack.base_image})"
  else
    echo "AGENT_CLI_MISSING={cli_bin} (in {pack.base_image})"
  fi
fi"""

    probe_script = f"""
set +e
echo "KERNEL=$(uname -sr)"
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "DOCKER_OK=$(docker --version)"
else
  echo "DOCKER_MISSING"
fi
if [ -x {hc.venv_dir!r}/bin/harbor ]; then
  echo "HARBOR_OK=$({hc.venv_dir!r}/bin/python -c 'import importlib.metadata as m; print(m.version(\"harbor\"))' 2>/dev/null || echo installed)"
else
  echo "HARBOR_MISSING"
fi
if id -u {hc.container_uid} >/dev/null 2>&1; then
  echo "UID_OK=$(id -nu {hc.container_uid})({hc.container_uid})"
else
  echo "UID_MISSING"
fi
if [ -f {hc.secrets_env_file!r} ]; then
  PERM=$(stat -c '%a' {hc.secrets_env_file!r} 2>/dev/null || echo unknown)
  echo "SECRETS_OK={hc.secrets_env_file} (perm=$PERM)"
else
  echo "SECRETS_MISSING={hc.secrets_env_file}"
fi{meta_probe}
if command -v docker >/dev/null 2>&1 && docker image inspect {pack.base_image!r} >/dev/null 2>&1; then
  IMG_ID=$(docker image inspect --format '{{{{.Id}}}}' {pack.base_image!r})
  echo "IMAGE_OK={pack.base_image} ($IMG_ID)"
else
  echo "IMAGE_MISSING={pack.base_image}"
fi{cli_probe}
"""
    res = ex.run_bash(probe_script, check=False, capture=True)
    out = (res.stdout or b"").decode("utf-8", errors="replace")
    failures = 0
    warnings = 0
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.endswith("_MISSING") or "_MISSING=" in line:
            if (
                line.startswith("SECRETS_MISSING")
                or line.startswith("META_SECRETS_MISSING")
                or line.startswith("IMAGE_MISSING")
                or line.startswith("AGENT_CLI_MISSING")
            ):
                warnings += 1
                print(f"  [WARN] {line}")
            else:
                failures += 1
                print(f"  [FAIL] {line}")
        else:
            print(f"  [OK] {line}")

    up_skills = pack.discover_upstream_skills()
    if up_skills:
        print(f"  [OK] 上游技能发现: {len(up_skills)} 个 ({', '.join(list(up_skills)[:6])}{'...' if len(up_skills) > 6 else ''})")
    else:
        warnings += 1
        print(f"  [WARN] 未在 pack.toml 的 upstream.roots 中扫描到任何 SKILL.md: {pack.upstream_roots}")

    if failures:
        print(f"DOCTOR=FAIL (failures={failures}, warnings={warnings}) -> 请运行 `skill-rsi env setup --workspace {pack.pack_dir}`")
        return 1
    print(f"DOCTOR=PASS (failures=0, warnings={warnings})")
    return 0


def run_env_setup(
    pack: PackConfig,
    harbor_version: str = "0.25.0",
    pypi_index: str = "",
) -> int:
    """Provision execution host (WSL2 or local Linux): user uid=1000, dirs, Python venv + Harbor, secrets template."""
    hc = pack.host
    ex = make_executor(hc)
    pip_idx_flag = f"-i {pypi_index!r}" if pypi_index else ""
    setup_script = f"""
export DEBIAN_FRONTEND=noninteractive
if ! command -v python3 >/dev/null 2>&1 || ! python3 -m venv --help >/dev/null 2>&1; then
  apt-get update && apt-get install -y --no-install-recommends python3 python3-venv python3-pip ca-certificates curl git tar
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "WARN: 未检测到 docker CLI，请先安装 Docker Engine (Ubuntu: apt-get install docker.io docker-buildx docker-compose-v2) 或启用 Docker Desktop WSL 集成。" >&2
fi

if ! id -u {hc.container_uid} >/dev/null 2>&1; then
  useradd --create-home --uid {hc.container_uid} --shell /bin/bash {hc.container_user}
fi
if getent group docker >/dev/null 2>&1; then
  usermod -aG docker "$(id -nu {hc.container_uid})" || true
fi

mkdir -p {hc.remote_root!r}/{REMOTE_STAGED_DIR} {hc.remote_root!r}/{REMOTE_PACKS_DIR}
chown -R {hc.container_uid}:{hc.container_uid} {hc.remote_root!r}

if [ ! -x {hc.venv_dir!r}/bin/python ]; then
  python3 -m venv {hc.venv_dir!r}
fi
{hc.venv_dir!r}/bin/pip install --upgrade pip {pip_idx_flag}
if ! {hc.venv_dir!r}/bin/python -c "import harbor" >/dev/null 2>&1; then
  {hc.venv_dir!r}/bin/pip install {pip_idx_flag} "harbor=={harbor_version}"
fi

SECRETS_DIR="$(dirname {hc.secrets_env_file!r})"
mkdir -p "$SECRETS_DIR"
chmod 700 "$SECRETS_DIR"
if [ ! -f {hc.secrets_env_file!r} ]; then
  cat > {hc.secrets_env_file!r} <<'EOF'
# Fill in your model API credentials (chmod 600, never committed)
# OpenAI-compatible (DeepSeek / OpenCode / Codex / Qwen)
OPENAI_BASE_URL={pack.target.default_api_base or DEFAULT_API_BASE}
OPENAI_API_KEY=

# Optional: Claude Code / Anthropic
# ANTHROPIC_BASE_URL=https://api.anthropic.com
# ANTHROPIC_API_KEY=

# Optional: Gemini CLI
# GEMINI_API_BASE_URL=
# GEMINI_API_KEY=
EOF
  chmod 600 {hc.secrets_env_file!r}
  echo "[SETUP] 已生成密钥模板文件（请填入 API Key）: {hc.secrets_env_file}"
fi
echo "[SETUP_DONE] root={hc.remote_root} venv={hc.venv_dir}"
"""
    ex.run_bash(setup_script, check=True)
    return run_env_doctor(pack)


def run_env_prune(pack: PackConfig, dry_run: bool = False) -> int:
    """Clean ephemeral shared evaluation Docker images and remote `_staged` directories."""
    hc = pack.host
    ex = make_executor(hc)
    action = "DRY_RUN" if dry_run else "PRUNE"
    staged_globs = " ".join(f"{hc.remote_root!r}/{g}" for g in remote_staged_globs())
    print(f"=== Environment Prune ({action}, backend={hc.resolved_backend()}, root={hc.remote_root}) ===")

    script = f"""
set +e
IMGS="$(docker images --format '{{{{.Repository}}}}:{{{{.Tag}}}}' 2>/dev/null | grep -E '^skill-harness/(exec-shared-|trigger-shared-|trigger-)' | sort -u || true)"
IMG_CNT=0
if [ -n "$IMGS" ]; then
  while IFS= read -r img; do
    [ -z "$img" ] && continue
    IMG_CNT=$((IMG_CNT + 1))
    if [ "{1 if dry_run else 0}" -eq 1 ]; then
      echo "  [WOULD_REMOVE_IMAGE] $img"
    else
      if docker rmi "$img" >/dev/null 2>&1; then
        echo "  [REMOVED_IMAGE] $img"
      else
        echo "  [SKIP_IN_USE_IMAGE] $img"
      fi
    fi
  done <<< "$IMGS"
fi

STAGED_DIRS="$(ls -d {staged_globs} 2>/dev/null | sort -u || true)"
DIR_CNT=0
if [ -n "$STAGED_DIRS" ]; then
  while IFS= read -r d; do
    [ -z "$d" ] && continue
    DIR_CNT=$((DIR_CNT + 1))
    if [ "{1 if dry_run else 0}" -eq 1 ]; then
      echo "  [WOULD_REMOVE_DIR] $d"
    else
      rm -rf "$d"
      echo "  [REMOVED_DIR] $d"
    fi
  done <<< "$STAGED_DIRS"
fi
echo "PRUNE_SUMMARY images=$IMG_CNT dirs=$DIR_CNT mode={action}"
"""
    ex.run_bash(script, check=True)
    return 0


def build_layered_images(
    pack: PackConfig,
    build_base_agent: bool = False,
    no_cache: bool = False,
) -> int:
    """Build generic `docker/base-agent` image and/or pack-specific toolchain image."""
    ex = make_executor(pack.host)
    nc_flag = "--no-cache" if no_cache else ""

    if build_base_agent:
        base_df_dir = get_base_agent_dockerfile_dir()
        r_ctx = f"{ex.remote_root}/{remote_image_build_rel('base-agent')}"
        ex.run_bash(f"rm -rf {r_ctx!r} && mkdir -p {r_ctx!r}")
        ex.push_trees([(base_df_dir, remote_image_build_rel("base-agent"))])
        print("[IMAGE] 正在构建通用 Agent 基础镜像 skill-harness/base-agent:latest ...")
        ex.run_bash(f"docker build {nc_flag} -t skill-harness/base-agent:latest {r_ctx!r}")

    if pack.dockerfile is None or not pack.dockerfile.is_file():
        print(f"[IMAGE] 技能包 {pack.name} 未声明独立 Dockerfile，直接使用镜像: {pack.base_image}")
        return 0

    r_pack_ctx = f"{ex.remote_root}/{remote_image_build_rel(pack.name)}"
    ex.run_bash(f"rm -rf {r_pack_ctx!r} && mkdir -p {r_pack_ctx!r}")
    mappings: list[tuple[Path, str]] = [
        (pack.dockerfile.parent, remote_image_build_rel(pack.name)),
    ]
    for arc_sub, local_src in pack.docker_context_roots.items():
        if local_src.exists():
            mappings.append((local_src, f"{remote_image_build_rel(pack.name)}/{arc_sub}"))
    ex.push_trees(mappings)
    df_rel = pack.dockerfile.name
    print(f"[IMAGE] 正在构建技能包工具链镜像 {pack.base_image} ...")
    ex.run_bash(f"docker build {nc_flag} -f {r_pack_ctx!r}/{df_rel} -t {pack.base_image!r} {r_pack_ctx!r}")
    print(f"[IMAGE_DONE] {pack.base_image}")
    return 0
