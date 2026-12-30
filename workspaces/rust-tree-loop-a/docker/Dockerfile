# rustbot 19 技能工具链镜像（分层继承通用 skill-harness/base-agent:latest，自包含可复现）
# 构建命令：skill-rsi image build --workspace workspaces/rust-tree-loop-a
ARG BASE_AGENT_IMAGE=skill-harness/base-agent:latest
FROM ${BASE_AGENT_IMAGE}

USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends libssl-dev \
 && apt-get clean \
 && find /var/lib/apt/lists -mindepth 1 -delete

USER pilot
WORKDIR /home/pilot
ENV PATH=/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/share/bot-forge/python-tools/uv/bin:/home/pilot/.local/bin:$PATH

ARG RUSTUP_DIST_SERVER=https://rsproxy.cn
ARG RUSTUP_UPDATE_ROOT=https://rsproxy.cn/rustup
ARG CRATES_SPARSE_INDEX=sparse+https://rsproxy.cn/index/
ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ARG RUST_TOOLCHAIN=1.89.0

ENV RUSTUP_DIST_SERVER=${RUSTUP_DIST_SERVER} \
    RUSTUP_UPDATE_ROOT=${RUSTUP_UPDATE_ROOT} \
    UV_DEFAULT_INDEX=${PIP_INDEX_URL} \
    PIP_INDEX_URL=${PIP_INDEX_URL} \
    CARGO_NET_GIT_FETCH_WITH_CLI=true

RUN mkdir -p /home/pilot/.cargo \
 && printf '%s\n' \
      '[source.crates-io]' \
      "replace-with = 'mirror-sparse'" \
      '[source.mirror-sparse]' \
      "registry = \"${CRATES_SPARSE_INDEX}\"" \
      > /home/pilot/.cargo/config.toml \
 && curl -sSf --proto =https --tlsv1.2 "${RUSTUP_DIST_SERVER}/rustup-init.sh" \
      | sh -s -- -y --profile minimal --default-toolchain "${RUST_TOOLCHAIN}"

ARG BOT_FORGE_GIT=https://gitcode.com/xuanwu/bot-forge.git
ARG BOT_FORGE_TAG=v1.2.0
RUN cargo install --git "${BOT_FORGE_GIT}" --tag "${BOT_FORGE_TAG}" --locked bot-forge \
 && bot-forge --version

# 注入只读上游 rustbot 运行时依赖（config/、mcp/、tools/ 与技能脚本）
COPY --chown=pilot:pilot rustbot-src/ /opt/rustbot/
RUN bot-forge install rustbot --config /opt/rustbot/config/bot-forge.toml --yes --format json \
      > /home/pilot/bot-forge-install.json \
 && cd /opt/rustbot/mcp && npm ci --no-audit --no-fund

USER root
RUN chown -R root:root /opt/rustbot && chmod -R a+rX,go-w /opt/rustbot

USER pilot
WORKDIR /workspace
