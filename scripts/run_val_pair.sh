#!/usr/bin/env bash
# 一键无人值守运行完整 val/ 配对独立验收（val/trigger 原版+候选 + val/workflow 原版+候选 + S-7 门控汇总）。
# 用法：
#   /srv/pilot/scripts/run_val_pair.sh \
#     --skill-name rust-coding \
#     --skill-dir /srv/pilot/snapshots/rust-coding/cand-a2 \
#     [--skill-pack engineer-pack] [--tag v1] \
#     [--base-image pilot/rust-pilot-tools:0.4] \
#     [--attempts 3] [--wf-concurrent 4] [--trig-concurrent 8] \
#     [--trig-early-stop 1] [--trig-max-steps 6] \
#     [--skip-trigger-base] [--skip-wf-base]
set -euo pipefail

SKILL_NAME=""
SKILL_PACK="engineer-pack"
SKILL_DIR=""
TAG="v1"
BASE_IMAGE="pilot/rust-pilot-tools:0.4"
ATTEMPTS=3
WF_CONCURRENT=4
TRIG_CONCURRENT=8
TRIG_EARLY_STOP=1
TRIG_MAX_STEPS=6
SKIP_TRIG_BASE=0
SKIP_WF_BASE=0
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
    --wf-concurrent) WF_CONCURRENT="$2"; shift 2 ;;
    --trig-concurrent) TRIG_CONCURRENT="$2"; shift 2 ;;
    --trig-early-stop) TRIG_EARLY_STOP="$2"; shift 2 ;;
    --trig-max-steps) TRIG_MAX_STEPS="$2"; shift 2 ;;
    --skip-trigger-base) SKIP_TRIG_BASE=1; shift 1 ;;
    --skip-wf-base) SKIP_WF_BASE=1; shift 1 ;;
    --datasets-root) DATASETS_ROOT="$2"; shift 2 ;;
    --runs-root) RUNS_ROOT="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$SKILL_NAME" ] || [ -z "$SKILL_DIR" ]; then
  echo "Usage: $0 --skill-name NAME --skill-dir SNAPSHOT_DIR [--tag v1] [--wf-concurrent 4] [--trig-concurrent 8]" >&2
  exit 2
fi

DS_DIR="${DATASETS_ROOT}/${SKILL_NAME}"
JOBS_DIR="${RUNS_ROOT}/${SKILL_NAME}"
EVALS_FILE="${DS_DIR}/val/trigger/evals.json"
WF_SUITE="${DS_DIR}/val/workflow"

JOB_TRIG_BASE="val-trig-base-${TAG}"
JOB_TRIG_CAND="val-trig-cand-${TAG}"
JOB_WF_BASE="val-wf-base-${TAG}"
JOB_WF_CAND="val-wf-cand-${TAG}"
GATE_JSON="${JOBS_DIR}/val-gate-${TAG}.json"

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

if [ "$SKIP_TRIG_BASE" -eq 0 ]; then
  T0="$(date +%s)"
  echo "=== [1/5] val/trigger 原版基线 (${JOB_TRIG_BASE}) ==="
  /srv/pilot/scripts/run_trigger_suite.sh \
    --evals "$EVALS_FILE" \
    --job-name "$JOB_TRIG_BASE" \
    --skill-pack "$SKILL_PACK" \
    --base-image "$BASE_IMAGE" \
    --attempts "$ATTEMPTS" \
    --concurrent "$TRIG_CONCURRENT" \
    "${TRIG_ES_ARGS[@]}" \
    --jobs-dir "$JOBS_DIR"
  echo "[TIMER] ${JOB_TRIG_BASE}: $(($(date +%s) - T0))s"
else
  echo "=== [1/5] 跳过 val/trigger 原版基线（复用 ${JOBS_DIR}/${JOB_TRIG_BASE}）==="
fi

T0="$(date +%s)"
echo "=== [2/5] val/trigger 冻结候选 (${JOB_TRIG_CAND}) ==="
/srv/pilot/scripts/run_trigger_suite.sh \
  --evals "$EVALS_FILE" \
  --job-name "$JOB_TRIG_CAND" \
  --skill-pack "$SKILL_PACK" \
  --skill-dir "$SKILL_DIR" \
  --base-image "$BASE_IMAGE" \
  --attempts "$ATTEMPTS" \
  --concurrent "$TRIG_CONCURRENT" \
  "${TRIG_ES_ARGS[@]}" \
  --jobs-dir "$JOBS_DIR"
echo "[TIMER] ${JOB_TRIG_CAND}: $(($(date +%s) - T0))s"

if [ "$SKIP_WF_BASE" -eq 0 ]; then
  T0="$(date +%s)"
  echo "=== [3/5] val/workflow 原版基线 (${JOB_WF_BASE}) ==="
  /srv/pilot/scripts/run_workflow_suite.sh \
    --suite "$WF_SUITE" \
    --job-name "$JOB_WF_BASE" \
    --skill-name "$SKILL_NAME" \
    --skill-pack "$SKILL_PACK" \
    --base-image "$BASE_IMAGE" \
    --attempts "$ATTEMPTS" \
    --concurrent "$WF_CONCURRENT" \
    --jobs-dir "$JOBS_DIR"
  echo "[TIMER] ${JOB_WF_BASE}: $(($(date +%s) - T0))s"
else
  echo "=== [3/5] 跳过 val/workflow 原版基线（复用 ${JOBS_DIR}/${JOB_WF_BASE}）==="
fi

T0="$(date +%s)"
echo "=== [4/5] val/workflow 冻结候选 (${JOB_WF_CAND}) ==="
/srv/pilot/scripts/run_workflow_suite.sh \
  --suite "$WF_SUITE" \
  --job-name "$JOB_WF_CAND" \
  --skill-name "$SKILL_NAME" \
  --skill-pack "$SKILL_PACK" \
  --skill-dir "$SKILL_DIR" \
  --base-image "$BASE_IMAGE" \
  --attempts "$ATTEMPTS" \
  --concurrent "$WF_CONCURRENT" \
  --jobs-dir "$JOBS_DIR"
echo "[TIMER] ${JOB_WF_CAND}: $(($(date +%s) - T0))s"

echo "=== [5/5] S-7 自动门控汇总 (${GATE_JSON}) ==="
/srv/pilot/venv/bin/python /srv/pilot/scripts/summarize_run.py \
  --compare "${JOBS_DIR}/${JOB_WF_BASE}/summary.json" "${JOBS_DIR}/${JOB_WF_CAND}/summary.json" \
  --trigger-baseline "${JOBS_DIR}/${JOB_TRIG_BASE}/summary.json" \
  --trigger-candidate "${JOBS_DIR}/${JOB_TRIG_CAND}/summary.json" \
  --out "$GATE_JSON"

TOTAL_SEC="$(($(date +%s) - T_ALL_START))"
echo "=== VAL_PAIR_DONE skill=${SKILL_NAME} tag=${TAG} total_wall_sec=${TOTAL_SEC} gate=${GATE_JSON} ==="
