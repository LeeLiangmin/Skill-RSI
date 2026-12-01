#!/usr/bin/env bash
# 一键无人值守运行完整留出集（holdout/）配对盲测终验：
# preflight -> holdout/trigger 原版+冻结版本 -> holdout/execution 原版+冻结版本 -> 六维门控汇总。
# 用法：
#   /srv/pilot/scripts/run_holdout_pair.sh \
#     --skill-name rust-tree \
#     --skill-dir /srv/pilot/releases/rust-tree/v1 \
#     [--skill-pack engineer-pack] [--tag v1] \
#     [--base-image pilot/rust-pilot-tools:0.4] \
#     [--attempts 3] [--exec-concurrent 4] [--trig-concurrent 8] \
#     [--trig-early-stop 1] [--trig-max-steps 6] \
#     [--cand-chars N] [--base-chars N] \
#     [--skip-trigger-original] [--skip-exec-original]
set -euo pipefail

SKILL_NAME=""
SKILL_PACK="engineer-pack"
SKILL_DIR=""
TAG="v1"
BASE_IMAGE="pilot/rust-pilot-tools:0.4"
ATTEMPTS=3
EXEC_CONCURRENT=4
TRIG_CONCURRENT=8
TRIG_EARLY_STOP=1
TRIG_MAX_STEPS=6
CAND_CHARS=""
BASE_CHARS=""
SKIP_TRIG_ORIG=0
SKIP_EXEC_ORIG=0
DATASETS_ROOT="/srv/pilot/datasets"
RUNS_ROOT="/srv/pilot/runs"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skill-name) SKILL_NAME="$2"; shift 2 ;;
    --skill-pack) SKILL_PACK="$2"; shift 2 ;;
    --skill-dir) SKILL_DIR="$2"; shift 2 ;;
    --tag) TAG="$2"; shift 2 ;;
    --base-image) BASE_IMAGE="$2"; shift 2 ;;
    --attempts) ATTEMPTS="$2"; shift 2 ;;
    --exec-concurrent) EXEC_CONCURRENT="$2"; shift 2 ;;
    --trig-concurrent) TRIG_CONCURRENT="$2"; shift 2 ;;
    --trig-early-stop) TRIG_EARLY_STOP="$2"; shift 2 ;;
    --trig-max-steps) TRIG_MAX_STEPS="$2"; shift 2 ;;
    --cand-chars) CAND_CHARS="$2"; shift 2 ;;
    --base-chars) BASE_CHARS="$2"; shift 2 ;;
    --skip-trigger-original) SKIP_TRIG_ORIG=1; shift 1 ;;
    --skip-exec-original) SKIP_EXEC_ORIG=1; shift 1 ;;
    --datasets-root) DATASETS_ROOT="$2"; shift 2 ;;
    --runs-root) RUNS_ROOT="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$SKILL_NAME" ] || [ -z "$SKILL_DIR" ]; then
  echo "Usage: $0 --skill-name NAME --skill-dir RELEASE_DIR [--tag v1] [--exec-concurrent 4] [--trig-concurrent 8]" >&2
  exit 2
fi

DS_DIR="${DATASETS_ROOT}/${SKILL_NAME}"
JOBS_DIR="${RUNS_ROOT}/${SKILL_NAME}"
EVALS_FILE="${DS_DIR}/holdout/trigger/evals.json"
EXEC_SUITE="${DS_DIR}/holdout/execution"

JOB_TRIG_ORIG="holdout-trigger-original-${TAG}"
JOB_TRIG_REL="holdout-trigger-release-${TAG}"
JOB_EXEC_ORIG="holdout-execution-original-${TAG}"
JOB_EXEC_REL="holdout-execution-release-${TAG}"
GATE_JSON="${JOBS_DIR}/holdout-gate-${TAG}.json"

TRIG_ES_ARGS=()
if [ "$TRIG_EARLY_STOP" -eq 1 ]; then
  TRIG_ES_ARGS=(--early-stop --max-steps "$TRIG_MAX_STEPS")
else
  TRIG_ES_ARGS=(--no-early-stop)
fi

T_ALL_START="$(date +%s)"

echo "=== [0/5] 零成本 Preflight 自检 ==="
/srv/pilot/venv/bin/python /srv/pilot/scripts/preflight_skill.py \
  --skill "$SKILL_NAME" \
  --datasets-dir "$DS_DIR" \
  --candidate "$SKILL_DIR"

if [ "$SKIP_TRIG_ORIG" -eq 0 ]; then
  T0="$(date +%s)"
  echo "=== [1/5] holdout/trigger 原版基线 (${JOB_TRIG_ORIG}) ==="
  /srv/pilot/scripts/run_trigger_suite.sh \
    --evals "$EVALS_FILE" \
    --job-name "$JOB_TRIG_ORIG" \
    --skill-pack "$SKILL_PACK" \
    --base-image "$BASE_IMAGE" \
    --attempts "$ATTEMPTS" \
    --concurrent "$TRIG_CONCURRENT" \
    "${TRIG_ES_ARGS[@]}" \
    --jobs-dir "$JOBS_DIR"
  echo "[TIMER] ${JOB_TRIG_ORIG}: $(($(date +%s) - T0))s"
else
  echo "=== [1/5] 跳过 holdout/trigger 原版基线（复用 ${JOBS_DIR}/${JOB_TRIG_ORIG}）==="
fi

T0="$(date +%s)"
echo "=== [2/5] holdout/trigger 冻结版本 (${JOB_TRIG_REL}) ==="
/srv/pilot/scripts/run_trigger_suite.sh \
  --evals "$EVALS_FILE" \
  --job-name "$JOB_TRIG_REL" \
  --skill-pack "$SKILL_PACK" \
  --skill-dir "$SKILL_DIR" \
  --base-image "$BASE_IMAGE" \
  --attempts "$ATTEMPTS" \
  --concurrent "$TRIG_CONCURRENT" \
  "${TRIG_ES_ARGS[@]}" \
  --jobs-dir "$JOBS_DIR"
echo "[TIMER] ${JOB_TRIG_REL}: $(($(date +%s) - T0))s"

if [ "$SKIP_EXEC_ORIG" -eq 0 ]; then
  T0="$(date +%s)"
  echo "=== [3/5] holdout/execution 原版基线 (${JOB_EXEC_ORIG}) ==="
  /srv/pilot/scripts/run_execution_suite.sh \
    --suite "$EXEC_SUITE" \
    --job-name "$JOB_EXEC_ORIG" \
    --skill-name "$SKILL_NAME" \
    --skill-pack "$SKILL_PACK" \
    --base-image "$BASE_IMAGE" \
    --attempts "$ATTEMPTS" \
    --concurrent "$EXEC_CONCURRENT" \
    --jobs-dir "$JOBS_DIR"
  echo "[TIMER] ${JOB_EXEC_ORIG}: $(($(date +%s) - T0))s"
else
  echo "=== [3/5] 跳过 holdout/execution 原版基线（复用 ${JOBS_DIR}/${JOB_EXEC_ORIG}）==="
fi

T0="$(date +%s)"
echo "=== [4/5] holdout/execution 冻结版本 (${JOB_EXEC_REL}) ==="
/srv/pilot/scripts/run_execution_suite.sh \
  --suite "$EXEC_SUITE" \
  --job-name "$JOB_EXEC_REL" \
  --skill-name "$SKILL_NAME" \
  --skill-pack "$SKILL_PACK" \
  --skill-dir "$SKILL_DIR" \
  --base-image "$BASE_IMAGE" \
  --attempts "$ATTEMPTS" \
  --concurrent "$EXEC_CONCURRENT" \
  --jobs-dir "$JOBS_DIR"
echo "[TIMER] ${JOB_EXEC_REL}: $(($(date +%s) - T0))s"

CHAR_ARGS=()
if [ -n "$CAND_CHARS" ] && [ -n "$BASE_CHARS" ]; then
  CHAR_ARGS=(--cand-chars "$CAND_CHARS" --base-chars "$BASE_CHARS")
fi

echo "=== [5/5] 六维确定性门控汇总 (${GATE_JSON}) ==="
/srv/pilot/venv/bin/python /srv/pilot/scripts/summarize_run.py \
  "${JOBS_DIR}/${JOB_EXEC_REL}" \
  --suite-dir "$EXEC_SUITE" \
  --skill "$SKILL_NAME" \
  --price-file /srv/pilot/configs/deepseek-prices.json \
  --baseline-summary "${JOBS_DIR}/${JOB_EXEC_ORIG}/summary.json" \
  --trigger-cand "${JOBS_DIR}/${JOB_TRIG_REL}/summary.json" \
  --trigger-base "${JOBS_DIR}/${JOB_TRIG_ORIG}/summary.json" \
  "${CHAR_ARGS[@]}" \
  --out "$GATE_JSON"

TOTAL_SEC="$(($(date +%s) - T_ALL_START))"
echo "=== HOLDOUT_PAIR_DONE skill=${SKILL_NAME} tag=${TAG} total_wall_sec=${TOTAL_SEC} gate=${GATE_JSON} ==="
