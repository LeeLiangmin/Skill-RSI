#!/usr/bin/env bash
# 通用留出集（holdout/）4 组配对盲测终验运行器：
# preflight -> holdout/trigger 原版+冻结版本 -> holdout/execution 原版+冻结版本 -> 6 项确定性准入汇总。
set -euo pipefail

SKILL_NAME=""
UPSTREAM_SKILLS_ROOT=""
PACK_TOML=""
SKILL_DIR=""
TAG="v1"
BASE_IMAGE="skill-harness/base-agent:latest"
CONTAINER_RO_ROOT=""
PRESERVE_RO_SUBDIRS=""
EXEC_AGENT_SPEC="preinstalled_opencode:PreinstalledOpenCode"
TRIG_AGENT_SPEC="preinstalled_opencode:TriggerEarlyStopOpenCode"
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
EXEC_CONCURRENT=4
TRIG_CONCURRENT=8
TRIG_MAX_STEPS=6
CAND_CHARS=""
BASE_CHARS=""
GOAL_MODE="prune"
MIN_TOKEN_REDUCTION_PCT="5.0"
MAX_CHARS_BUDGET=""
MAX_TOKENS_BUDGET=""
SKIP_TRIG_ORIG=0
SKIP_EXEC_ORIG=0
DATASETS_DIR=""
JOBS_DIR=""
STEP="all"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skill-name) SKILL_NAME="$2"; shift 2 ;;
    --upstream-skills-root) UPSTREAM_SKILLS_ROOT="$2"; shift 2 ;;
    --pack-toml) PACK_TOML="$2"; shift 2 ;;
    --skill-dir) SKILL_DIR="$2"; shift 2 ;;
    --tag) TAG="$2"; shift 2 ;;
    --base-image) BASE_IMAGE="$2"; shift 2 ;;
    --container-ro-root) CONTAINER_RO_ROOT="$2"; shift 2 ;;
    --preserve-ro-subdirs) PRESERVE_RO_SUBDIRS="$2"; shift 2 ;;
    --exec-agent-spec) EXEC_AGENT_SPEC="$2"; shift 2 ;;
    --trig-agent-spec) TRIG_AGENT_SPEC="$2"; shift 2 ;;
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
    --exec-concurrent) EXEC_CONCURRENT="$2"; shift 2 ;;
    --trig-concurrent) TRIG_CONCURRENT="$2"; shift 2 ;;
    --trig-max-steps) TRIG_MAX_STEPS="$2"; shift 2 ;;
    --cand-chars) CAND_CHARS="$2"; shift 2 ;;
    --base-chars) BASE_CHARS="$2"; shift 2 ;;
    --goal-mode) GOAL_MODE="$2"; shift 2 ;;
    --min-token-reduction-pct) MIN_TOKEN_REDUCTION_PCT="$2"; shift 2 ;;
    --max-chars-budget) MAX_CHARS_BUDGET="$2"; shift 2 ;;
    --max-tokens-budget) MAX_TOKENS_BUDGET="$2"; shift 2 ;;
    --skip-trigger-original) SKIP_TRIG_ORIG=1; shift 1 ;;
    --skip-exec-original) SKIP_EXEC_ORIG=1; shift 1 ;;
    --datasets-dir) DATASETS_DIR="$2"; shift 2 ;;
    --step) STEP="$2"; shift 2 ;;
    --jobs-dir) JOBS_DIR="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

case "$STEP" in
  all|preflight|trigger-original|trigger-release|execution-original|execution-release) ;;
  *) echo "Unknown holdout step: $STEP" >&2; exit 2 ;;
esac

if [[ -z "$MODEL_NAME" ]]; then
  echo "必须通过 --model 指定被测模型（由 skill-rsi 按 pack.toml [subject] 传入）" >&2
  exit 2
fi

if [ -z "$SKILL_NAME" ] || [ -z "$UPSTREAM_SKILLS_ROOT" ] || [ -z "$SKILL_DIR" ] || [ -z "$DATASETS_DIR" ] || [ -z "$JOBS_DIR" ]; then
  echo "Usage: $0 --skill-name NAME --upstream-skills-root DIR --skill-dir RELEASE_DIR --datasets-dir DIR --jobs-dir DIR" >&2
  exit 2
fi

RUNNERS_ROOT="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(dirname "$RUNNERS_ROOT")"
EVALS_FILE="${DATASETS_DIR}/holdout/trigger/evals.json"
EXEC_SUITE="${DATASETS_DIR}/holdout/execution"
UPSTREAM_SKILL_DIR="${UPSTREAM_SKILLS_ROOT}/${SKILL_NAME}"

JOB_TRIG_ORIG="holdout-trigger-original-${TAG}"
JOB_TRIG_REL="holdout-trigger-release-${TAG}"
JOB_EXEC_ORIG="holdout-execution-original-${TAG}"
JOB_EXEC_REL="holdout-execution-release-${TAG}"
GATE_JSON="${JOBS_DIR}/holdout-gate-${TAG}.json"

COMMON_ARGS=(
  --base-image "$BASE_IMAGE"
  --container-ro-root "$CONTAINER_RO_ROOT"
  --preserve-ro-subdirs "$PRESERVE_RO_SUBDIRS"
  --model "$MODEL_NAME"
  --api-base-env "$API_BASE_ENV"
  --api-key-env "$API_KEY_ENV"
  --default-api-base "$DEFAULT_API_BASE"
  --secrets-file "$SECRETS_FILE"
  --venv-dir "$VENV_DIR"
  --price-file "$PRICE_FILE"
  --container-uid "$CONTAINER_UID"
  --jobs-dir "$JOBS_DIR"
)
TRIG_PACK_ARGS=()
if [ -n "$PACK_TOML" ]; then
  TRIG_PACK_ARGS=(--pack-toml "$PACK_TOML")
fi
for ak in "${AGENT_AKS[@]}"; do
  COMMON_ARGS+=(--ak "$ak")
done

T_ALL_START="$(date +%s)"

if [[ "$STEP" == all || "$STEP" == preflight ]]; then
  echo "=== [0/5] 零成本 Preflight 自检 ==="
  PREFLIGHT_BUDGET_ARGS=()
  if [ -n "$MAX_CHARS_BUDGET" ]; then
    PREFLIGHT_BUDGET_ARGS=(--max-chars-budget "$MAX_CHARS_BUDGET")
  fi
  PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:$PYTHONPATH}" "$VENV_DIR/bin/python" -m skill_rsi.evaluation.preflight \
    --skill "$SKILL_NAME" \
    --datasets-dir "$DATASETS_DIR" \
    --candidate "$SKILL_DIR" \
    --baseline "$UPSTREAM_SKILL_DIR" \
    --goal-mode "$GOAL_MODE" \
    "${PREFLIGHT_BUDGET_ARGS[@]}"
fi

if [[ "$STEP" == trigger-original || ( "$STEP" == all && "$SKIP_TRIG_ORIG" -eq 0 ) ]]; then
  echo "=== [1/5] holdout/trigger 原版基线 (${JOB_TRIG_ORIG}) ==="
  "$RUNNERS_ROOT/run_trigger_suite.sh" \
    --evals "$EVALS_FILE" \
    --job-name "$JOB_TRIG_ORIG" \
    --upstream-skills-root "$UPSTREAM_SKILLS_ROOT" \
    --agent-spec "$TRIG_AGENT_SPEC" \
    --attempts "$ATTEMPTS" \
    --concurrent "$TRIG_CONCURRENT" \
    --max-steps "$TRIG_MAX_STEPS" \
    "${COMMON_ARGS[@]}" \
    "${TRIG_PACK_ARGS[@]}"
fi

if [[ "$STEP" == all || "$STEP" == trigger-release ]]; then
  echo "=== [2/5] holdout/trigger 冻结版本 (${JOB_TRIG_REL}) ==="
  "$RUNNERS_ROOT/run_trigger_suite.sh" \
    --evals "$EVALS_FILE" \
    --job-name "$JOB_TRIG_REL" \
    --upstream-skills-root "$UPSTREAM_SKILLS_ROOT" \
    --skill-dir "$SKILL_DIR" \
    --agent-spec "$TRIG_AGENT_SPEC" \
    --attempts "$ATTEMPTS" \
    --concurrent "$TRIG_CONCURRENT" \
    --max-steps "$TRIG_MAX_STEPS" \
    "${COMMON_ARGS[@]}" \
    "${TRIG_PACK_ARGS[@]}"

fi

if [[ "$STEP" == execution-original || ( "$STEP" == all && "$SKIP_EXEC_ORIG" -eq 0 ) ]]; then
  echo "=== [3/5] holdout/execution 原版基线 (${JOB_EXEC_ORIG}) ==="
  "$RUNNERS_ROOT/run_execution_suite.sh" \
    --suite "$EXEC_SUITE" \
    --job-name "$JOB_EXEC_ORIG" \
    --skill-name "$SKILL_NAME" \
    --upstream-skill-dir "$UPSTREAM_SKILL_DIR" \
    --agent-spec "$EXEC_AGENT_SPEC" \
    --attempts "$ATTEMPTS" \
    --concurrent "$EXEC_CONCURRENT" \
    "${COMMON_ARGS[@]}"
fi

if [[ "$STEP" == all || "$STEP" == execution-release ]]; then
  echo "=== [4/5] holdout/execution 冻结版本 (${JOB_EXEC_REL}) ==="
  "$RUNNERS_ROOT/run_execution_suite.sh" \
    --suite "$EXEC_SUITE" \
    --job-name "$JOB_EXEC_REL" \
    --skill-name "$SKILL_NAME" \
    --upstream-skill-dir "$UPSTREAM_SKILL_DIR" \
    --skill-dir "$SKILL_DIR" \
    --agent-spec "$EXEC_AGENT_SPEC" \
    --attempts "$ATTEMPTS" \
    --concurrent "$EXEC_CONCURRENT" \
    "${COMMON_ARGS[@]}"

fi

if [[ "$STEP" != all ]]; then
  exit 0
fi

CHAR_ARGS=(--goal-mode "$GOAL_MODE" --min-token-reduction-pct "$MIN_TOKEN_REDUCTION_PCT")
if [ -n "$CAND_CHARS" ] && [ -n "$BASE_CHARS" ]; then
  CHAR_ARGS+=(--cand-chars "$CAND_CHARS" --base-chars "$BASE_CHARS")
fi
if [ -n "$MAX_CHARS_BUDGET" ]; then
  CHAR_ARGS+=(--max-chars-budget "$MAX_CHARS_BUDGET")
fi
if [ -n "$MAX_TOKENS_BUDGET" ]; then
  CHAR_ARGS+=(--max-tokens-budget "$MAX_TOKENS_BUDGET")
fi

echo "=== [5/5] 6 项确定性准入汇总 (${GATE_JSON}) ==="
PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:$PYTHONPATH}" "$VENV_DIR/bin/python" -m skill_rsi.evaluation.summarize_run \
  "${JOBS_DIR}/${JOB_EXEC_REL}" \
  --suite-dir "$EXEC_SUITE" \
  --skill "$SKILL_NAME" \
  --price-file "$PRICE_FILE" \
  --model "$MODEL_NAME" \
  --baseline-summary "${JOBS_DIR}/${JOB_EXEC_ORIG}/summary.json" \
  --trigger-cand "${JOBS_DIR}/${JOB_TRIG_REL}/summary.json" \
  --trigger-base "${JOBS_DIR}/${JOB_TRIG_ORIG}/summary.json" \
  "${CHAR_ARGS[@]}" \
  --out "$GATE_JSON"

TOTAL_SEC="$(($(date +%s) - T_ALL_START))"
echo "=== HOLDOUT_PAIR_DONE skill=${SKILL_NAME} tag=${TAG} total_wall_sec=${TOTAL_SEC} gate=${GATE_JSON} ==="
