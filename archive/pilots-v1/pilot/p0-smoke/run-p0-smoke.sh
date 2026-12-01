#!/usr/bin/env bash
# 在 RustPilot 内运行 P0 三步冒烟测试（不落盘任何 API Key）。
# 从 /root/.pilot-secrets/deepseek.env 读取凭据，不打印密钥值。
set -euo pipefail

SECRETS_FILE="${PILOT_SECRETS_FILE:-/root/.pilot-secrets/deepseek.env}"
if [ -z "${OPENAI_API_KEY:-}" ] && [ -f "$SECRETS_FILE" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$SECRETS_FILE"
  set +a
fi

if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "ERROR: 未检测到 OPENAI_API_KEY，请在 $SECRETS_FILE 中填入或当前终端 export。" >&2
  exit 1
fi

export OPENAI_BASE_URL="${OPENAI_BASE_URL:-https://api.deepseek.com/v1}"
MODEL_ID="${MODEL_ID:-deepseek-flash}"
JOB_NAME="run-$(date +%Y%m%d-%H%M%S)"
JOBS_DIR="/srv/pilot/runs/p0-smoke"
mkdir -p "$JOBS_DIR"

echo "=== 1. 核实网关鉴权与可用模型 ID ==="
MODELS_BODY="$(mktemp)"
trap 'rm -f "$MODELS_BODY"' EXIT
HTTP_CODE="$(curl -sS --max-time 15 -o "$MODELS_BODY" -w '%{http_code}' \
  "${OPENAI_BASE_URL%/}/models" \
  -H "Authorization: Bearer ${OPENAI_API_KEY}")"
echo "models_http_status=${HTTP_CODE} base_url=${OPENAI_BASE_URL} model_id=${MODEL_ID}"
if [ "$HTTP_CODE" != "200" ]; then
  echo "ERROR: /models 鉴权或连通失败，提前终止，不启动容器：" >&2
  head -c 500 "$MODELS_BODY" >&2
  echo "" >&2
  exit 2
fi
/srv/pilot/venv/bin/python - "$MODELS_BODY" <<'PY'
import json, sys
from pathlib import Path
data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
ids = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
print("available_models:", ids)
PY

# 显式使用 @ai-sdk/openai-compatible，强制 OpenCode 走 /v1/chat/completions 而非 /v1/responses。
OPENCODE_CFG="$(/srv/pilot/venv/bin/python - "$OPENAI_BASE_URL" "$MODEL_ID" <<'PY'
import json, sys
base_url, model_id = sys.argv[1], sys.argv[2]
cfg = {
    "provider": {
        "deepseek-compat": {
            "npm": "@ai-sdk/openai-compatible",
            "options": {
                "baseURL": base_url,
                "apiKey": "{env:OPENAI_API_KEY}",
            },
            "models": {
                model_id: {},
            },
        }
    }
}
print(json.dumps(cfg, separators=(",", ":")))
PY
)"

echo "=== 2. 运行三步 Harbor 冒烟任务 (uid=1000, model=deepseek-compat/${MODEL_ID}, resume_trajectory=true) ==="
RUN_USER="$(id -nu 1000)"
RUN_HOME="$(getent passwd 1000 | cut -d: -f6)"
DOCKER_GID="$(getent group docker | cut -d: -f3)"
chown -R 1000:1000 "$JOBS_DIR"
cd "$RUN_HOME"

HOME="$RUN_HOME" USER="$RUN_USER" PYTHONPATH="/srv/pilot/scripts${PYTHONPATH:+:$PYTHONPATH}" \
setpriv --reuid=1000 --regid=1000 --groups="$DOCKER_GID" \
  /srv/pilot/venv/bin/harbor run \
  -p /srv/pilot/p0-smoke \
  --include-task-name p0-rust-test-confirm \
  --agent preinstalled_opencode:PreinstalledOpenCode \
  --ak "opencode_config=${OPENCODE_CFG}" \
  --model "deepseek-compat/${MODEL_ID}" \
  --resume-trajectory \
  --env docker \
  --jobs-dir "$JOBS_DIR" \
  --job-name "$JOB_NAME" \
  --yes

echo "=== 3. 汇总结果（步骤得分、耗时与 token 用量） ==="
/srv/pilot/venv/bin/python - "$JOBS_DIR/$JOB_NAME" <<'PY'
import json, sys
from pathlib import Path

job_dir = Path(sys.argv[1])
print("job_dir:", job_dir)
for res_path in sorted(job_dir.glob("*/result.json")):
    res = json.loads(res_path.read_text(encoding="utf-8"))
    print("trial:", res_path.parent.name)
    print("  exception_info:", res.get("exception_info"))
    print("  verifier_result:", res.get("verifier_result"))
    print("  agent_result:", res.get("agent_result"))
    for step in res.get("step_results") or []:
        print("  step:", step.get("step_name"), "verifier:", step.get("verifier_result"))
    for step_dir in sorted((res_path.parent / "steps").glob("*")) if (res_path.parent / "steps").is_dir() else []:
        traj = step_dir / "agent" / "trajectory.json"
        if traj.is_file():
            td = json.loads(traj.read_text(encoding="utf-8"))
            print(f"  step {step_dir.name} trajectory steps={len(td.get('steps', []))} final_metrics={td.get('final_metrics')}")
PY
