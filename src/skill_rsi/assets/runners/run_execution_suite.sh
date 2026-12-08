#!/usr/bin/env bash
# 通用 Harbor 执行评测运行器（脱离具体技能包、Agent 与模型硬编码）。
# 自动构建内容哈希共享基座镜像、剥离容器内置上游技能正文防偷看、按题上传工作区并调用配置的 Harbor Agent。
set -euo pipefail

SUITE_DIR=""
JOB_NAME=""
SKILL_NAME=""
UPSTREAM_SKILL_DIR=""
SKILL_DIR=""
NO_SKILL=0
BASE_IMAGE="skill-harness/base-agent:latest"
CONTAINER_RO_ROOT=""
PRESERVE_RO_SUBDIRS=""
AGENT_SPEC="preinstalled_opencode:PreinstalledOpenCode"
MODEL_NAME=""  # 由调用方（skill-rsi）按三层配置显式传入
AGENT_AKS=()
API_BASE_ENV="OPENAI_BASE_URL"
API_KEY_ENV="OPENAI_API_KEY"
DEFAULT_API_BASE=""
SECRETS_FILE=""
VENV_DIR="/srv/pilot/venv"
PRICE_FILE="/srv/pilot/configs/model-prices.json"
CONTAINER_UID=1000
ATTEMPTS=3
CONCURRENT=4
BUILD_ONLY=0
JOBS_DIR=""
INCLUDE_TASKS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --suite) SUITE_DIR="$2"; shift 2 ;;
    --job-name) JOB_NAME="$2"; shift 2 ;;
    --skill-name) SKILL_NAME="$2"; shift 2 ;;
    --upstream-skill-dir) UPSTREAM_SKILL_DIR="$2"; shift 2 ;;
    --skill-dir) SKILL_DIR="$2"; shift 2 ;;
    --no-skill) NO_SKILL=1; shift 1 ;;
    --base-image) BASE_IMAGE="$2"; shift 2 ;;
    --container-ro-root) CONTAINER_RO_ROOT="$2"; shift 2 ;;
    --preserve-ro-subdirs) PRESERVE_RO_SUBDIRS="$2"; shift 2 ;;
    --agent-spec) AGENT_SPEC="$2"; shift 2 ;;
    --model) MODEL_NAME="$2"; shift 2 ;;
    --ak) AGENT_AKS+=("$2"); shift 2 ;;
    --api-base-env) API_BASE_ENV="$2"; shift 2 ;;
    --api-key-env) API_KEY_ENV="$2"; shift 2 ;;
    --default-api-base) DEFAULT_API_BASE="$2"; shift 2 ;;
    --secrets-file) SECRETS_FILE="$2"; shift 2 ;;
    --venv-dir) VENV_DIR="$2"; shift 2 ;;
    --price-file) PRICE_FILE="$2"; shift 2 ;;
    --container-uid) CONTAINER_UID="$2"; shift 2 ;;
    --attempts) ATTEMPTS="$2"; shift 2 ;;
    --concurrent) CONCURRENT="$2"; shift 2 ;;
    --build-only) BUILD_ONLY=1; shift 1 ;;
    --jobs-dir) JOBS_DIR="$2"; shift 2 ;;
    --include-task) INCLUDE_TASKS+=("$2"); shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [[ -z "$MODEL_NAME" ]]; then
  echo "必须通过 --model 指定被测模型（由 skill-rsi 按 pack.toml [subject] 传入）" >&2
  exit 2
fi

if [ -z "$SUITE_DIR" ] || [ -z "$JOB_NAME" ] || [ -z "$SKILL_NAME" ] || [ -z "$JOBS_DIR" ]; then
  echo "Usage: $0 --suite DIR --job-name NAME --skill-name SKILL --jobs-dir DIR [--upstream-skill-dir DIR] [--skill-dir DIR | --no-skill]" >&2
  exit 2
fi
if [ "$NO_SKILL" -eq 1 ] && [ -n "$SKILL_DIR" ]; then
  echo "ERROR: --no-skill and --skill-dir are mutually exclusive." >&2
  exit 2
fi

RUNNERS_ROOT="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(dirname "$RUNNERS_ROOT")"

if [ -z "${!API_KEY_ENV:-}" ] && [ -n "$SECRETS_FILE" ] && [ -f "$SECRETS_FILE" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$SECRETS_FILE"
  set +a
fi
if [ -z "${!API_KEY_ENV:-}" ] && [ -n "${OPENAI_API_KEY:-}" ]; then
  export "${API_KEY_ENV}=${OPENAI_API_KEY}"
fi
if [ -z "${!API_KEY_ENV:-}" ]; then
  echo "ERROR: 环境变量 ${API_KEY_ENV} 未配置（已检查 ${SECRETS_FILE:-env}）。" >&2
  exit 1
fi
if [ -z "${!API_BASE_ENV:-}" ] && [ -n "$DEFAULT_API_BASE" ]; then
  export "${API_BASE_ENV}=${DEFAULT_API_BASE}"
fi

BASE_VAL="${!API_BASE_ENV:-}"
if [[ "$API_BASE_ENV" == "OPENAI_BASE_URL" && -n "$BASE_VAL" ]]; then
  HTTP_CODE="$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' \
    "${BASE_VAL%/}/models" \
    -H "Authorization: Bearer ${!API_KEY_ENV}" || echo "000")"
  if [ "$HTTP_CODE" != "200" ]; then
    echo "ERROR: ${BASE_VAL%/}/models 返回 HTTP ${HTTP_CODE}，提前中止避免空跑容器。" >&2
    exit 2
  fi
fi

STAGED_ROOT="$(dirname "$JOBS_DIR")/_staged"
RUN_SUITE_DIR="${STAGED_ROOT}/${JOB_NAME}"
SHARED_BASE_CTX="${STAGED_ROOT}/${JOB_NAME}-base"
rm -rf "$RUN_SUITE_DIR" "$SHARED_BASE_CTX"
mkdir -p "$RUN_SUITE_DIR" "$SHARED_BASE_CTX/pilot-lib"
cp -r "$SUITE_DIR"/* "$RUN_SUITE_DIR"/
cp -r "$RUNNERS_ROOT/graders" "$SHARED_BASE_CTX/pilot-lib/graders"

BASE_IMG_ID="$(docker image inspect --format '{{.Id}}' "$BASE_IMAGE")"

"$VENV_DIR/bin/python" - \
  "$SHARED_BASE_CTX" "$BASE_IMAGE" "$SKILL_NAME" "$NO_SKILL" \
  "${UPSTREAM_SKILL_DIR}" "${SKILL_DIR}" "${CONTAINER_RO_ROOT}" "${PRESERVE_RO_SUBDIRS}" "${CONTAINER_UID}" <<'PY'
import shutil
import sys
from pathlib import Path

ctx = Path(sys.argv[1])
base_img = sys.argv[2]
skill_name = sys.argv[3]
no_skill = sys.argv[4] == "1"
up_dir = Path(sys.argv[5]) if sys.argv[5] else None
cand_dir = Path(sys.argv[6]) if sys.argv[6] else None
ro_root = sys.argv[7].strip()
preserve_csv = [x.strip() for x in sys.argv[8].split(",") if x.strip()]
uid = int(sys.argv[9])

skills_out = ctx / "active-skills"
skills_out.mkdir(parents=True, exist_ok=True)

if not no_skill:
    dst = skills_out / skill_name
    if cand_dir and cand_dir.is_dir():
        shutil.copytree(cand_dir, dst)
        shutil.rmtree(dst / "scripts", ignore_errors=True)
        if (dst / "CHANGELOG.md").is_file() and not (up_dir and (up_dir / "CHANGELOG.md").is_file()):
            (dst / "CHANGELOG.md").unlink()
        if up_dir and (up_dir / "scripts").is_dir():
            shutil.copytree(up_dir / "scripts", dst / "scripts")
    elif up_dir and up_dir.is_dir():
        shutil.copytree(up_dir, dst)
    else:
        raise SystemExit(f"缺少上游或候选技能目录: skill={skill_name}")

ro_cleanup = ""
if ro_root:
    if preserve_csv and not no_skill:
        preserve_joined = ",".join(preserve_csv)
        ro_cleanup = (
            f" && if [ -d '{ro_root}' ]; then "
            f"for _d in '{ro_root}'/*; do [ -e \"$_d\" ] || continue; _b=\"$(basename \"$_d\")\"; "
            f"case ',{preserve_joined},' in *,\"$_b\",*) continue ;; esac; "
            f"if [ -d \"$_d\" ]; then "
            f"find \"$_d\" -type f ! -path '*/{skill_name}/scripts/*' -delete; "
            f"find \"$_d\" -type l ! -path '*/{skill_name}/scripts/*' -delete; "
            f"find \"$_d\" -type d -empty -delete; "
            f"else rm -f \"$_d\"; fi; done; fi \\\n"
        )
    elif preserve_csv:
        keep_expr = " ".join(f"! -name '{k}'" for k in preserve_csv)
        ro_cleanup = f" && if [ -d '{ro_root}' ]; then find '{ro_root}' -mindepth 1 -maxdepth 1 {keep_expr} -exec rm -rf {{}} +; fi \\\n"
    else:
        ro_cleanup = f" && rm -rf '{ro_root}' \\\n"

dockerfile = (
    f"FROM {base_img}\n"
    "USER root\n"
    "COPY pilot-lib/ /opt/pilot-lib/\n"
    "RUN rm -rf /opt/pilot-skills /workspace \\\n"
    f"{ro_cleanup}"
    " && mkdir -p /opt/pilot-skills /workspace\n"
    "COPY active-skills/ /opt/pilot-skills/\n"
    "RUN chown -R root:root /opt/pilot-skills /opt/pilot-lib \\\n"
    " && chmod -R a+rX,go-w /opt/pilot-skills /opt/pilot-lib \\\n"
    f" && chown {uid}:{uid} /workspace\n"
    f"USER {uid}\n"
    "WORKDIR /workspace\n"
)
(ctx / "Dockerfile").write_text(dockerfile, encoding="utf-8")
PY

SHARED_HASH="$("$VENV_DIR/bin/python" - "$BASE_IMG_ID" "$SHARED_BASE_CTX" <<'PY'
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
SHARED_BASE_TAG="skill-harness/exec-shared-${SHARED_HASH}:latest"

T_BUILD_START="$(date +%s)"
if docker image inspect "$SHARED_BASE_TAG" >/dev/null 2>&1; then
  echo "=== [预构建 1/1] 复用已有共享基座镜像 (${SHARED_BASE_TAG}, 耗时 0s) ==="
else
  echo "=== [预构建 1/1] 构建共享基座镜像 (${SHARED_BASE_TAG}) ==="
  docker build -q -t "$SHARED_BASE_TAG" "$SHARED_BASE_CTX" >/dev/null
  echo "=== 共享基座镜像构建完成: 耗时 $(($(date +%s) - T_BUILD_START))s ==="
fi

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
  if [ -d "$tdir/environment/workspace" ]; then
    TMP_WS="${STAGED_ROOT}/${JOB_NAME}-ws-${TASK_ID}"
    rm -rf "$TMP_WS"
    mv "$tdir/environment/workspace" "$TMP_WS"
    rm -rf "$tdir/environment"
    mv "$TMP_WS" "$tdir/environment"
  else
    rm -f "$tdir/environment/Dockerfile" "$tdir/environment/docker-compose.yaml"
  fi
  chown -R "${CONTAINER_UID}:${CONTAINER_UID}" "$tdir/environment"
  "$VENV_DIR/bin/python" - "$tdir/task.toml" "$SHARED_BASE_TAG" <<'PY'
import re, sys
from pathlib import Path

p = Path(sys.argv[1])
img = sys.argv[2]
txt = p.read_text(encoding="utf-8")
txt = re.sub(r"(?m)^docker_image\s*=.*\n", "", txt)
txt = re.sub(r"(?m)^skills_dir\s*=.*\n", "", txt)
txt = txt.replace("[environment]\n", f'[environment]\ndocker_image = "{img}"\nskills_dir = "/opt/pilot-skills"\n', 1)
if not re.search(r"(?m)^workdir\s*=", txt):
    txt = txt.replace(f'docker_image = "{img}"\n', f'docker_image = "{img}"\nworkdir = "/workspace"\n', 1)
p.write_text(txt, encoding="utf-8")
PY
done
chmod -R a+rX "$RUN_SUITE_DIR"
if [ "$BUILD_ONLY" -eq 1 ]; then
  echo "BUILD_ONLY_DONE"
  exit 0
fi

mkdir -p "$JOBS_DIR"
rm -rf "${JOBS_DIR:?}/${JOB_NAME:?}"
RUN_USER="$(id -nu "$CONTAINER_UID")"
RUN_HOME="$(getent passwd "$CONTAINER_UID" | cut -d: -f6)"
DOCKER_GID="$(getent group docker | cut -d: -f3)"
chown -R "${CONTAINER_UID}:${CONTAINER_UID}" "$JOBS_DIR"
cd "$RUN_HOME"

HARBOR_ARGS=(
  -p "$RUN_SUITE_DIR"
  --agent "$AGENT_SPEC"
  --model "$MODEL_NAME"
  --resume-trajectory
  --env docker
  --n-attempts "$ATTEMPTS"
  --n-concurrent "$CONCURRENT"
  --jobs-dir "$JOBS_DIR"
  --job-name "$JOB_NAME"
  --yes
)
for ak in "${AGENT_AKS[@]}"; do
  HARBOR_ARGS+=(--ak "$ak")
done
for tid in "${INCLUDE_TASKS[@]}"; do
  HARBOR_ARGS+=(--include-task-name "$tid")
done

SKILL_LABEL="${SKILL_DIR:-ORIGINAL}"
[ "$NO_SKILL" -eq 1 ] && SKILL_LABEL="NO_SKILL"

echo "=== 启动 Harbor 执行评测: job=${JOB_NAME} agent=${AGENT_SPEC} model=${MODEL_NAME} attempts=${ATTEMPTS} concurrent=${CONCURRENT} skill=${SKILL_LABEL} ==="
HOME="$RUN_HOME" USER="$RUN_USER" PYTHONPATH="${RUNNERS_ROOT}${PYTHONPATH:+:$PYTHONPATH}" \
setpriv --reuid="$CONTAINER_UID" --regid="$CONTAINER_UID" --groups="$DOCKER_GID" \
  "$VENV_DIR/bin/harbor" run "${HARBOR_ARGS[@]}"

echo "=== 汇总执行评测结果 ==="
PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:$PYTHONPATH}" "$VENV_DIR/bin/python" -m skill_rsi.evaluation.summarize_run \
  "$JOBS_DIR/$JOB_NAME" \
  --suite-dir "$SUITE_DIR" \
  --skill "$SKILL_NAME" \
  --price-file "$PRICE_FILE" \
  --model "$MODEL_NAME" \
  --out "$JOBS_DIR/$JOB_NAME/summary.json"
