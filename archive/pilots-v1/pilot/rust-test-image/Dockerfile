# rust-test 试点工具镜像：Rust 1.89.0，加 bot-forge v1.2.0 安装的 rustbot profile。
# 基础镜像由 debootstrap 从 Ubuntu 官方源生成（Docker Hub 不可达）。
FROM pilot/ubuntu:24.04-base

ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8

# 系统基础：编译 Rust 依赖和 bot-forge；Python 3.12 供报告脚本使用（需 tomllib）。
# debootstrap 生成的基础只启用 main，另补 universe、updates 与 security。
RUN printf '%s\n' \
      'deb http://archive.ubuntu.com/ubuntu noble main universe' \
      'deb http://archive.ubuntu.com/ubuntu noble-updates main universe' \
      'deb http://security.ubuntu.com/ubuntu noble-security main universe' \
      > /etc/apt/sources.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl build-essential pkg-config git python3 procps xz-utils unzip \
 && apt-get clean \
 && find /var/lib/apt/lists -mindepth 1 -delete

# 非特权运行用户。工具链与 bot-forge 组件装在该用户目录下，与 rustbot forge-deps 的路径约定一致。
RUN useradd --create-home --uid 1000 pilot
USER pilot
WORKDIR /home/pilot
ENV PATH=/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/bin:$PATH

# 下载源：沿用 rustbot endpoints 的蓝区镜像做法。
# RustPilot 实测 static.rust-lang.org 与 index.crates.io 不可达，rsproxy 与清华 PyPI 镜像可达。
ENV RUSTUP_DIST_SERVER=https://rsproxy.cn \
    RUSTUP_UPDATE_ROOT=https://rsproxy.cn/rustup \
    UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple \
    CARGO_NET_GIT_FETCH_WITH_CLI=true
RUN mkdir -p /home/pilot/.cargo \
 && printf '%s\n' \
      '[source.crates-io]' \
      "replace-with = 'rsproxy-sparse'" \
      '[source.rsproxy-sparse]' \
      'registry = "sparse+https://rsproxy.cn/index/"' \
      > /home/pilot/.cargo/config.toml

# Rust 工具链，版本固定。bot-forge v1.2.0 的 rust-version 为 1.89。
ARG RUST_TOOLCHAIN=1.89.0
RUN curl -sSf --proto =https --tlsv1.2 https://rsproxy.cn/rustup-init.sh \
      | sh -s -- -y --profile minimal --default-toolchain ${RUST_TOOLCHAIN}

# bot-forge 从固定标签编译。Linux 无预编译二进制，forge-deps 在 Linux 上同样走 cargo install。
ARG BOT_FORGE_TAG=v1.2.0
RUN cargo install --git https://gitcode.com/xuanwu/bot-forge.git --tag ${BOT_FORGE_TAG} --locked bot-forge \
 && bot-forge --version

# 预装 bot-forge 的 python 与 rust-build-base 所需的 apt 依赖，避免非特权用户调用 sudo；
# 同时为 bot-forge 的 pip 后端配置清华 PyPI 镜像。
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3-pip python3-venv libssl-dev \
 && apt-get clean \
 && find /var/lib/apt/lists -mindepth 1 -delete
USER pilot
ENV PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

# rustbot 固定提交的源码，保留 config/、mcp/、tools/lib/ 与 engineer-pack/rust-test/ 的相对布局：
# rust-diagnostics 按相对路径定位 generate-report.py，bot-forge 读取 config/bot-forge.toml。
COPY --chown=pilot:pilot src/ /opt/rustbot/

# 按 rustbot profile 安装：git、python、nodejs、tsx、openspec、uv、bot-brain、bot-gate、bot-metric。
# 命令与 rustbot skills/rb-init/scripts/forge-deps 一致。
RUN bot-forge install rustbot --config /opt/rustbot/config/bot-forge.toml --yes --format json \
      > /home/pilot/bot-forge-install.json \
 || { tail -40 /home/pilot/bot-forge-install.json; exit 1; }
RUN bot-forge status rustbot --config /opt/rustbot/config/bot-forge.toml
ENV PATH=/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/share/bot-forge/python-tools/uv/bin:$PATH

# MCP 依赖按锁文件安装一次，避免每个任务容器首次启动时再下载。
RUN cd /opt/rustbot/mcp && npm ci --no-audit --no-fund

# 安装后核验：与 forge-deps 的核验清单一致，并确认 bot-forge 未改动默认工具链。
RUN set -e; \
    rustc --version | grep -q ' 1\.89\.0 ' || { echo "rustc is not 1.89.0"; rustc --version; exit 1; }; \
    for t in git python3 node npm openspec uv bot-brain cargo bot-gate bot-metric bot-forge; do \
      printf '%s: ' "$t"; "$t" --version 2>&1 | head -1; \
    done > /home/pilot/tool-versions.txt; \
    cat /home/pilot/tool-versions.txt

# 源码归 root 所有、对运行用户只读，任务中不能改写原版脚本。
USER root
RUN chown -R root:root /opt/rustbot && chmod -R a+rX,go-w /opt/rustbot
USER pilot
WORKDIR /home/pilot

# 预装固定版本的 OpenCode CLI（放在只读授权层之后以复用 0.2 缓存、避免 overlayfs 跨层 copy-up）。
ARG OPENCODE_VERSION=1.19.5
RUN npm i -g --no-audit --no-fund "opencode-ai@${OPENCODE_VERSION}" \
 && printf 'opencode: %s\n' "$(opencode --version 2>&1 | head -1)" >> /home/pilot/tool-versions.txt \
 && tail -n 3 /home/pilot/tool-versions.txt
