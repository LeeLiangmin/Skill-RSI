#!/usr/bin/env bash
# 在 Windows 的 Git Bash 中运行：从 rustbot 固定提交导出构建上下文，传入 RustPilot 内的 Docker 构建。
# 不挂载 Windows 盘；构建日志保存在 RustPilot 的 /tmp/rust-test-tools-build.log。
set -euo pipefail

RUSTBOT_COMMIT=84078944d7f7608e6b0d83ca683b6bfb2b3bf934
IMAGE_TAG=pilot/rust-test-tools:0.2

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$here/../.." && pwd)"
rustbot="$repo_root/rustbot"

ctx="$(mktemp -d)"
trap 'rm -r -- "$ctx"' EXIT

git -C "$rustbot" archive --format=tar --prefix=src/ "$RUSTBOT_COMMIT" \
    config mcp tools/lib engineer-pack/rust-test | tar -x -C "$ctx"
echo "$RUSTBOT_COMMIT" > "$ctx/src/RUSTBOT_COMMIT"
cp "$here/Dockerfile" "$ctx/"

tar -C "$ctx" -c . | MSYS2_ARG_CONV_EXCL='*' wsl.exe -d RustPilot -u root --cd / --exec /bin/sh -c "
  test \"\$WSL_DISTRO_NAME\" = RustPilot || exit 1
  docker build -t $IMAGE_TAG - > /tmp/rust-test-tools-build.log 2>&1
  rc=\$?
  tail -40 /tmp/rust-test-tools-build.log
  exit \$rc
"
