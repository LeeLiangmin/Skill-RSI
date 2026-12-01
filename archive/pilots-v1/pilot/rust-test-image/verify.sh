#!/usr/bin/env bash
# 构建完成后运行：在全新的非特权、无网络容器中核验工具版本、运行身份、源码只读
# 和 rust-diagnostics 到 generate-report.py 的相对路径。结果输出到终端。
set -euo pipefail

IMAGE_TAG=pilot/rust-test-tools:0.3

MSYS2_ARG_CONV_EXCL='*' wsl.exe -d RustPilot -u root --cd / --exec /bin/sh -c "
  test \"\$WSL_DISTRO_NAME\" = RustPilot || exit 1
  docker image inspect $IMAGE_TAG --format 'image_id={{.Id}}'
  docker run --rm --cap-drop ALL --security-opt no-new-privileges --network none $IMAGE_TAG sh -c '
    . /etc/os-release; echo os=\$ID-\$VERSION_ID uid=\$(id -u) user=\$(id -un)
    cat /home/pilot/tool-versions.txt
    echo rustbot_commit=\$(cat /opt/rustbot/RUSTBOT_COMMIT)
    if touch /opt/rustbot/engineer-pack/rust-test/scripts/write-test 2>/dev/null; then echo rustbot_src=WRITABLE; else echo rustbot_src=read-only; fi
    test -f /opt/rustbot/engineer-pack/rust-test/scripts/generate-report.py && echo report_script=present
    cd /opt/rustbot/mcp && node -e \"const u=new URL(\\\"../../engineer-pack/rust-test/scripts/generate-report.py\\\", \\\"file:///opt/rustbot/mcp/rust-diagnostics/server.ts\\\"); console.log(\\\"resolved=\\\"+u.pathname)\"
    python3 -I /opt/rustbot/engineer-pack/rust-test/scripts/generate-report.py --help >/dev/null && echo report_script_runs=ok
    test -d /opt/rustbot/mcp/node_modules/@modelcontextprotocol/sdk && echo mcp_sdk=installed
  '
"
