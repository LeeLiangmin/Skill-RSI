# 通用底层 Agent 运行镜像（Ubuntu 24.04 + Python 3.12 + Node.js 22 + 常用编码 Agent CLI）
# 构建命令：python scripts/harness.py image build --base-agent
ARG UBUNTU_IMAGE=ubuntu:24.04
FROM ${UBUNTU_IMAGE}

ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8

ARG APT_MIRROR=""
RUN if [ -n "$APT_MIRROR" ]; then \
      sed -i "s|http://archive.ubuntu.com/ubuntu|${APT_MIRROR}|g; s|http://security.ubuntu.com/ubuntu|${APT_MIRROR}|g" /etc/apt/sources.list.d/ubuntu.sources /etc/apt/sources.list 2>/dev/null || true; \
    fi \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl git jq procps python3 python3-pip python3-venv ripgrep unzip xz-utils build-essential pkg-config \
 && apt-get clean \
 && find /var/lib/apt/lists -mindepth 1 -delete

# 安装 Node.js 22 LTS（供 opencode / claude_code / codex / gemini_cli / MCP 服务使用）
ARG NODE_VERSION=22.22.0
ARG NODE_DIST_MIRROR=https://nodejs.org/dist
RUN ARCH="$(dpkg --print-architecture)" \
 && case "$ARCH" in amd64) NARCH="x64" ;; arm64) NARCH="arm64" ;; *) echo "Unsupported arch: $ARCH" && exit 1 ;; esac \
 && curl -fsSL "${NODE_DIST_MIRROR}/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-${NARCH}.tar.xz" -o /tmp/node.tar.xz \
 && tar -xJf /tmp/node.tar.xz -C /usr/local --strip-components=1 \
 && rm -f /tmp/node.tar.xz \
 && node --version && npm --version

# 创建与宿主机 Harbor 运行器对齐的非特权用户 pilot (uid=1000)
RUN userdel -r ubuntu 2>/dev/null || true \
 && useradd --create-home --uid 1000 --shell /bin/bash pilot

# 预装默认 OpenCode CLI（也可通过构建参数额外预装 claude-code / codex / gemini-cli）
ARG OPENCODE_VERSION=1.19.5
ARG EXTRA_NPM_AGENTS=""
RUN npm i -g --no-audit --no-fund "opencode-ai@${OPENCODE_VERSION}" tsx ${EXTRA_NPM_AGENTS} \
 && opencode --version

USER pilot
WORKDIR /workspace
