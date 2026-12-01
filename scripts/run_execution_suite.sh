#!/usr/bin/env bash
# 在 RustPilot 中运行 Harbor 执行评测集（execution/，支持 original / no-skill / candidate / release）。
# 用法：
#   /srv/pilot/scripts/run_execution_suite.sh \
#     --suite /srv/pilot/datasets/rust-tree/dev/execution \
#     --job-name dev-execution-original-v1 \
#     [--skill-name rust-tree] [--skill-pack engineer-pack] \
#     [--skill-dir /srv/pilot/candidates/rust-tree/cand-1 | --no-skill] \
#     [--attempts 1] [--concurrent 4] [--include-task TASK_ID ...]
set -euo pipefail

SUITE_DIR=""
JOB_NAME=""
SKILL_NAME="rust-test"
SKILL_PACK="engineer-pack"
SKILL_DIR=""
NO_SKILL=0
BASE_IMAGE="pilot/rust-pilot-tools:0.4"
ATTEMPTS=3
CONCURRENT=4
BUILD_ONLY=0
JOBS_DIR="/srv/pilot/runs/rust-test"
INCLUDE_TASKS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --suite) SUITE_DIR="$2"; shift 2 ;;
    --job-name) JOB_NAME="$2"; shift 2 ;;
    --skill-name) SKILL_NAME="$2"; shift 2 ;;
    --skill-pack) SKILL_PACK="$2"; shift 2 ;;
    --skill-dir) SKILL_DIR="$2"; shift 2 ;;
    --no-skill) NO_SKILL=1; shift 1 ;;
    --base-image) BASE_IMAGE="$2"; shift 2 ;;
    --attempts) ATTEMPTS="$2"; shift 2 ;;
    --concurrent) CONCURRENT="$2"; shift 2 ;;
    --build-only) BUILD_ONLY=1; shift 1 ;;
    --jobs-dir) JOBS_DIR="$2"; shift 2 ;;
    --include-task) INCLUDE_TASKS+=("$2"); shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$SUITE_DIR" ] || [ -z "$JOB_NAME" ]; then
  echo "Usage: $0 --suite DIR --job-name NAME [--skill-name rust-test] [--skill-dir DIR | --no-skill] [--base-image IMG] [--attempts 3] [--concurrent 2]" >&2
  exit 2
fi
if [ "$NO_SKILL" -eq 1 ] && [ -n "$SKILL_DIR" ]; then
  echo "ERROR: --no-skill and --skill-dir are mutually exclusive." >&2
  exit 2
fi

SECRETS_FILE="${PILOT_SECRETS_FILE:-/root/.pilot-secrets/deepseek.env}"
if [ -z "${OPENAI_API_KEY:-}" ] && [ -f "$SECRETS_FILE" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$SECRETS_FILE"
  set +a
fi
if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "ERROR: OPENAI_API_KEY 未配置。" >&2
  exit 1
fi

export OPENAI_BASE_URL="${OPENAI_BASE_URL:-https://api.deepseek.com/v1}"
MODEL_ID="${MODEL_ID:-deepseek-flash}"

# 快速鉴权校验，避免非 200 空跑容器
HTTP_CODE="$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' \
  "${OPENAI_BASE_URL%/}/models" \
  -H "Authorization: Bearer ${OPENAI_API_KEY}")"
if [ "$HTTP_CODE" != "200" ]; then
  echo "ERROR: ${OPENAI_BASE_URL%/}/models 返回 HTTP ${HTTP_CODE}，提前中止。" >&2
  exit 2
fi

RUN_SUITE_DIR="/srv/pilot/staged/${JOB_NAME}"
rm -rf "$RUN_SUITE_DIR"
mkdir -p "$RUN_SUITE_DIR"
cp -r "$SUITE_DIR"/* "$RUN_SUITE_DIR"/

# 计算内容哈希共享基座镜像（按 base_image_id + 模式 + 候选文本指纹 + graders 库指纹），同内容跨 dev/holdout 0 秒复用
SHARED_BASE_CTX="/srv/pilot/staged/${JOB_NAME}-base"
rm -rf "$SHARED_BASE_CTX"
mkdir -p "$SHARED_BASE_CTX/pilot-lib"
cp -r /srv/pilot/scripts/graders "$SHARED_BASE_CTX/pilot-lib/graders"

BASE_IMG_ID="$(docker image inspect --format '{{.Id}}' "$BASE_IMAGE")"
if [ "$NO_SKILL" -eq 1 ]; then
  cat > "$SHARED_BASE_CTX/Dockerfile" <<EOF
FROM ${BASE_IMAGE}
USER root
COPY pilot-lib/ /opt/pilot-lib/
RUN rm -rf /opt/pilot-skills /opt/rustbot/engineer-pack /opt/rustbot/expert-pack /workspace \\
 && mkdir -p /opt/pilot-skills /workspace \\
 && chown -R root:root /opt/pilot-skills /opt/pilot-lib \\
 && chmod -R a+rX,go-w /opt/pilot-skills /opt/pilot-lib \\
 && chown pilot:pilot /workspace
USER pilot
WORKDIR /workspace
EOF
elif [ -n "$SKILL_DIR" ]; then
  mkdir -p "$SHARED_BASE_CTX/candidate-skill"
  cp -r "$SKILL_DIR"/* "$SHARED_BASE_CTX/candidate-skill/"
  # 严禁覆盖原版可执行 scripts/
  rm -rf "$SHARED_BASE_CTX/candidate-skill/scripts"
  cat > "$SHARED_BASE_CTX/Dockerfile" <<EOF
FROM ${BASE_IMAGE}
USER root
COPY pilot-lib/ /opt/pilot-lib/
RUN rm -rf /opt/pilot-skills /workspace \\
 && mkdir -p /opt/pilot-skills/${SKILL_NAME} /workspace \\
 && if [ -d "/opt/rustbot/${SKILL_PACK}/${SKILL_NAME}/scripts" ]; then mkdir -p "/opt/pilot-skills/${SKILL_NAME}/scripts" && cp -r "/opt/rustbot/${SKILL_PACK}/${SKILL_NAME}/scripts"/. "/opt/pilot-skills/${SKILL_NAME}/scripts/"; fi
COPY candidate-skill/ /opt/pilot-skills/${SKILL_NAME}/
RUN rm -rf /opt/rustbot/engineer-pack /opt/rustbot/expert-pack \\
 && chown -R root:root /opt/pilot-skills /opt/pilot-lib \\
 && chmod -R a+rX,go-w /opt/pilot-skills /opt/pilot-lib \\
 && chown pilot:pilot /workspace
USER pilot
WORKDIR /workspace
EOF
else
  cat > "$SHARED_BASE_CTX/Dockerfile" <<EOF
FROM ${BASE_IMAGE}
USER root
COPY pilot-lib/ /opt/pilot-lib/
RUN rm -rf /opt/pilot-skills /workspace \\
 && mkdir -p /opt/pilot-skills/${SKILL_NAME} /workspace \\
 && cp -r "/opt/rustbot/${SKILL_PACK}/${SKILL_NAME}"/. "/opt/pilot-skills/${SKILL_NAME}/" \\
 && rm -rf /opt/rustbot/engineer-pack /opt/rustbot/expert-pack \\
 && chown -R root:root /opt/pilot-skills /opt/pilot-lib \\
 && chmod -R a+rX,go-w /opt/pilot-skills /opt/pilot-lib \\
 && chown pilot:pilot /workspace
USER pilot
WORKDIR /workspace
EOF
fi

SHARED_HASH="$(/srv/pilot/venv/bin/python - "$BASE_IMG_ID" "$SHARED_BASE_CTX" <<'PY'
import hashlib, sys
from pathlib import Path

h = hashlib.sha256()
h.update(sys.argv[1].encode("utf-8"))
ctx = Path(sys.argv[2])
for p in sorted(ctx.rglob("*")):
    rel = p.relative_to(ctx).as_posix()
    if p.is_file():
        h.update(f"F:{rel}:".encode("utf-8"))
        h.update(p.read_bytes())
    elif p.is_dir():
        h.update(f"D:{rel}\n".encode("utf-8"))
print(h.hexdigest()[:12])
PY
)"
SHARED_BASE_TAG="pilot/wf-shared-${SHARED_HASH}:latest"

T_BUILD_START="$(date +%s)"
if docker image inspect "$SHARED_BASE_TAG" >/dev/null 2>&1; then
  echo "=== [预构建 1/1] 复用已有共享基座镜像 (${SHARED_BASE_TAG}, 耗时 0s) ==="
else
  echo "=== [预构建 1/1] 构建共享基座镜像 (${SHARED_BASE_TAG}) ==="
  docker build -q -t "$SHARED_BASE_TAG" "$SHARED_BASE_CTX" >/dev/null
  echo "=== 共享基座镜像构建完成: 耗时 $(($(date +%s) - T_BUILD_START))s ==="
fi

echo "=== 准备按题工作区注入（Harbor 原生 upload_dir，免每题 docker build）==="
for tdir in "$RUN_SUITE_DIR"/*/; do
  [ -f "$tdir/task.toml" ] || continue
  TASK_ID="$(basename "$tdir")"
  if [ "${#INCLUDE_TASKS[@]}" -gt 0 ]; then
    MATCH=0
    for want in "${INCLUDE_TASKS[@]}"; do
      if [ "$want" = "$TASK_ID" ]; then MATCH=1; break; fi
    done
    [ "$MATCH" -eq 1 ] || continue
  fi
  # 将 workspace/ 内容平铺到 environment/ 根目录，并删除 Dockerfile/docker-compose.yaml，
  # 触发 Harbor 在容器启动后自动执行 docker compose cp <environment_dir>/. main:/workspace
  if [ -d "$tdir/environment/workspace" ]; then
    TMP_WS="/srv/pilot/staged/${JOB_NAME}-ws-${TASK_ID}"
    rm -rf "$TMP_WS"
    mv "$tdir/environment/workspace" "$TMP_WS"
    rm -rf "$tdir/environment"
    mv "$TMP_WS" "$tdir/environment"
  else
    rm -f "$tdir/environment/Dockerfile" "$tdir/environment/docker-compose.yaml"
  fi
  chown -R 1000:1000 "$tdir/environment"
  /srv/pilot/venv/bin/python - "$tdir/task.toml" "$SHARED_BASE_TAG" <<'PY'
import re, sys
from pathlib import Path

p = Path(sys.argv[1])
img = sys.argv[2]
txt = p.read_text(encoding="utf-8")
txt = re.sub(r"(?m)^docker_image\s*=.*\n", "", txt)
txt = txt.replace("[environment]\n", f'[environment]\ndocker_image = "{img}"\n', 1)
if not re.search(r"(?m)^workdir\s*=", txt):
    txt = txt.replace(f'docker_image = "{img}"\n', f'docker_image = "{img}"\nworkdir = "/workspace"\n', 1)
p.write_text(txt, encoding="utf-8")
PY
done
echo "=== 全部任务暂存与镜像准备完成: 总耗时 $(($(date +%s) - T_BUILD_START))s ==="
chmod -R a+rX "$RUN_SUITE_DIR"
if [ "$BUILD_ONLY" -eq 1 ]; then
  echo "BUILD_ONLY_DONE"
  exit 0
fi

OPENCODE_CFG="$(/srv/pilot/venv/bin/python - "$OPENAI_BASE_URL" "$MODEL_ID" <<'PY'
import json, sys
base_url, model_id = sys.argv[1], sys.argv[2]
print(json.dumps({
    "provider": {
        "deepseek-compat": {
            "npm": "@ai-sdk/openai-compatible",
            "options": {"baseURL": base_url, "apiKey": "{env:OPENAI_API_KEY}"},
            "models": {model_id: {}},
        }
    }
}, separators=(",", ":")))
PY
)"

mkdir -p "$JOBS_DIR"
RUN_USER="$(id -nu 1000)"
RUN_HOME="$(getent passwd 1000 | cut -d: -f6)"
DOCKER_GID="$(getent group docker | cut -d: -f3)"
chown -R 1000:1000 "$JOBS_DIR"
cd "$RUN_HOME"

HARBOR_ARGS=(
  -p "$RUN_SUITE_DIR"
  --agent preinstalled_opencode:PreinstalledOpenCode
  --ak "opencode_config=${OPENCODE_CFG}"
  --model "deepseek-compat/${MODEL_ID}"
  --resume-trajectory
  --env docker
  --n-attempts "$ATTEMPTS"
  --n-concurrent "$CONCURRENT"
  --jobs-dir "$JOBS_DIR"
  --job-name "$JOB_NAME"
  --yes
)
for tid in "${INCLUDE_TASKS[@]}"; do
  HARBOR_ARGS+=(--include-task-name "$tid")
done

SKILL_LABEL="${SKILL_DIR:-ORIGINAL}"
if [ "$NO_SKILL" -eq 1 ]; then
  SKILL_LABEL="NO_SKILL"
fi
echo "=== 启动 Harbor 工作流评测: job=${JOB_NAME} attempts=${ATTEMPTS} concurrent=${CONCURRENT} skill=${SKILL_LABEL} ==="
HOME="$RUN_HOME" USER="$RUN_USER" PYTHONPATH="/srv/pilot/scripts${PYTHONPATH:+:$PYTHONPATH}" \
setpriv --reuid=1000 --regid=1000 --groups="$DOCKER_GID" \
  /srv/pilot/venv/bin/harbor run "${HARBOR_ARGS[@]}"

echo "=== 汇总运行结果 ==="
/srv/pilot/venv/bin/python /srv/pilot/scripts/summarize_run.py \
  "$JOBS_DIR/$JOB_NAME" \
  --suite-dir "$SUITE_DIR" \
  --skill "$SKILL_NAME" \
  --price-file /srv/pilot/configs/deepseek-prices.json \
  --model "deepseek-compat/${MODEL_ID}" \
  --out "$JOBS_DIR/$JOB_NAME/summary.json"
