#!/usr/bin/env bash
# 在 RustPilot 中运行单轮触发集（复用 pilot/rust-test-tools:0.3 + PreinstalledOpenCode + 全部 19 个兄弟 skill）。
# 通过预构建共享 docker_image 避免每题重复构建层，大幅加速 10×3 触发集运行。
# 用法：
#   /srv/pilot/scripts/run_trigger_suite.sh \
#     --evals /srv/pilot/datasets/rust-test/val/trigger/evals.json \
#     --job-name trigger-base-val-v1 \
#     [--skill-dir /srv/pilot/snapshots/rust-test/cand-ab] \
#     [--attempts 3] [--concurrent 4]
set -euo pipefail

EVALS_FILE=""
JOB_NAME=""
SKILL_DIR=""
SKILL_PACK="engineer-pack"
BASE_IMAGE="pilot/rust-pilot-tools:0.4"
EXTRA_SKILLS_DIR=""
ATTEMPTS=3
CONCURRENT=8
EARLY_STOP=1
MAX_STEPS=6
JOBS_DIR="/srv/pilot/runs/rust-test"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --evals) EVALS_FILE="$2"; shift 2 ;;
    --job-name) JOB_NAME="$2"; shift 2 ;;
    --skill-dir) SKILL_DIR="$2"; shift 2 ;;
    --skill-pack) SKILL_PACK="$2"; shift 2 ;;
    --base-image) BASE_IMAGE="$2"; shift 2 ;;
    --extra-skills-dir) EXTRA_SKILLS_DIR="$2"; shift 2 ;;
    --attempts) ATTEMPTS="$2"; shift 2 ;;
    --concurrent) CONCURRENT="$2"; shift 2 ;;
    --early-stop) EARLY_STOP=1; shift 1 ;;
    --no-early-stop) EARLY_STOP=0; shift 1 ;;
    --max-steps) MAX_STEPS="$2"; shift 2 ;;
    --jobs-dir) JOBS_DIR="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$EVALS_FILE" ] || [ -z "$JOB_NAME" ]; then
  echo "Usage: $0 --evals FILE --job-name NAME [--skill-dir DIR] [--attempts 3] [--concurrent 4]" >&2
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

HTTP_CODE="$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' \
  "${OPENAI_BASE_URL%/}/models" \
  -H "Authorization: Bearer ${OPENAI_API_KEY}")"
if [ "$HTTP_CODE" != "200" ]; then
  echo "ERROR: ${OPENAI_BASE_URL%/}/models 返回 HTTP ${HTTP_CODE}，提前中止。" >&2
  exit 2
fi

STAGED_DIR="/srv/pilot/staged/${JOB_NAME}"
IMG_CTX="/srv/pilot/staged/${JOB_NAME}-imgctx"
IMAGE_TAG="pilot/trigger-${JOB_NAME,,}:latest"
rm -rf "$STAGED_DIR" "$IMG_CTX"
mkdir -p "$STAGED_DIR" "$IMG_CTX"

/srv/pilot/venv/bin/python - "$EVALS_FILE" "$STAGED_DIR" "$IMG_CTX" "$IMAGE_TAG" "${SKILL_DIR}" "${EXTRA_SKILLS_DIR}" "${BASE_IMAGE}" "${SKILL_PACK}" <<'PY'
import json
import shutil
import sys
from pathlib import Path

evals_path = Path(sys.argv[1])
staged_dir = Path(sys.argv[2])
img_ctx = Path(sys.argv[3])
image_tag = sys.argv[4]
skill_dir = Path(sys.argv[5]) if sys.argv[5] else None
extra_skills_dir = Path(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] else None
base_image = sys.argv[7] if len(sys.argv) > 7 and sys.argv[7] else "pilot/rust-pilot-tools:0.4"
skill_pack = sys.argv[8] if len(sys.argv) > 8 and sys.argv[8] else "engineer-pack"

data = json.loads(evals_path.read_text(encoding="utf-8"))
target_skill = data.get("skill_name") or ""

CARGO_TOML = """\
[package]
name = "sample-crate"
version = "0.1.0"
edition = "2021"
"""

LIB_RS = """\
pub fn add(a: i32, b: i32) -> i32 {
    a + b
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_add() {
        assert_eq!(add(1, 2), 3);
    }
}
"""

ws = img_ctx / "workspace" / "src"
ws.mkdir(parents=True, exist_ok=True)
(img_ctx / "workspace" / "Cargo.toml").write_text(CARGO_TOML, encoding="utf-8")
(ws / "lib.rs").write_text(LIB_RS, encoding="utf-8")

extra_block = ""
if extra_skills_dir is not None and extra_skills_dir.is_dir():
    shutil.copytree(extra_skills_dir, img_ctx / "extra-skills")
    extra_block = "COPY extra-skills/ /opt/pilot-skills/\n"

cand_block = ""
if skill_dir is not None and target_skill and target_skill != "__matrix__":
    c_dst = img_ctx / "candidate-skill"
    shutil.copytree(skill_dir, c_dst)
    shutil.rmtree(c_dst / "scripts", ignore_errors=True)
    cand_block = (
        f"RUN rm -rf /opt/pilot-skills/{target_skill}\n"
        f"COPY candidate-skill/ /opt/pilot-skills/{target_skill}/\n"
        f"RUN mkdir -p /opt/pilot-skills/{target_skill}/scripts \\\n"
        f" && if [ -d /opt/rustbot/{skill_pack}/{target_skill}/scripts ]; then cp -r /opt/rustbot/{skill_pack}/{target_skill}/scripts/* /opt/pilot-skills/{target_skill}/scripts/; fi\n"
    )

dockerfile = (
    f"FROM {base_image}\n\n"
    "USER root\n"
    "COPY workspace/ /workspace/\n"
    "RUN mkdir -p /opt/pilot-skills \\\n"
    " && cp -r /opt/rustbot/engineer-pack/* /opt/pilot-skills/ \\\n"
    " && if [ -d /opt/rustbot/expert-pack ]; then cp -r /opt/rustbot/expert-pack/* /opt/pilot-skills/; fi\n"
    + extra_block
    + cand_block
    + "RUN rm -rf /opt/rustbot/engineer-pack /opt/rustbot/expert-pack \\\n"
    " && chown -R pilot:pilot /workspace \\\n"
    " && chown -R root:root /opt/pilot-skills \\\n"
    " && chmod -R a+rX,go-w /opt/pilot-skills\n\n"
    "USER pilot\n"
    "WORKDIR /workspace\n"
)
(img_ctx / "Dockerfile").write_text(dockerfile, encoding="utf-8")

TEST_SH = """\
#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY_INNER'
import json
import os
import re
from pathlib import Path

atif_path = Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json"))
entry_path = Path("/tests/entry.json")
reward_json = Path("/logs/verifier/reward.json")
reward_txt = Path("/logs/verifier/reward.txt")
reward_json.parent.mkdir(parents=True, exist_ok=True)

def detect_activated_skills(p: Path) -> set[str]:
    activated: set[str] = set()
    if not p.is_file():
        return activated
    traj = json.loads(p.read_text(encoding="utf-8"))
    for step in traj.get("steps", []):
        for tc in step.get("tool_calls") or []:
            name = str(tc.get("function_name") or tc.get("name") or "").lower()
            args = tc.get("arguments") or {}
            if isinstance(args, str):
                args_str = args
                try:
                    args_dict = json.loads(args)
                except Exception:
                    args_dict = {}
            else:
                args_dict = args if isinstance(args, dict) else {}
                args_str = json.dumps(args_dict, ensure_ascii=False)
            if name in {"skill", "load_skill", "use_skill"}:
                sname = str(args_dict.get("name") or args_dict.get("skill") or "").strip()
                if sname:
                    activated.add(sname)
            for match in re.finditer(r"skills[/\\\\]([a-zA-Z0-9_-]+)[/\\\\]SKILL\\.md", args_str):
                activated.add(match.group(1))
    return activated

entry = json.loads(entry_path.read_text(encoding="utf-8"))
expected = entry.get("expected_skill")
target = entry.get("target_skill", "")
activated = detect_activated_skills(atif_path)

if target and target != "__matrix__":
    target_activated = target in activated
    if expected == target:
        trigger_ok = 1.0 if target_activated else 0.0
        fn = 0.0 if target_activated else 1.0
        fp = 0.0
    else:
        trigger_ok = 1.0 if not target_activated else 0.0
        fn = 0.0
        fp = 1.0 if target_activated else 0.0
else:
    if expected:
        trigger_ok = 1.0 if (expected in activated and len(activated) == 1) else 0.0
        fn = 0.0 if expected in activated else 1.0
        fp = 1.0 if (activated - {expected}) else 0.0
    else:
        trigger_ok = 1.0 if not activated else 0.0
        fn = 0.0
        fp = 1.0 if activated else 0.0

payload = {
    "reward": trigger_ok,
    "overall": trigger_ok,
    "trigger_ok": trigger_ok,
    "false_negative": fn,
    "false_positive": fp,
}
reward_json.write_text(json.dumps(payload, indent=2) + "\\n", encoding="utf-8")
reward_txt.write_text(f"{trigger_ok}\\n", encoding="utf-8")
print(f"[TRIGGER] id={entry.get('id')} expected={expected!r} activated={sorted(activated)} score={trigger_ok}")
PY_INNER
"""

for item in data["evals"]:
    cid = item["id"]
    tdir = staged_dir / cid
    (tdir / "environment").mkdir(parents=True, exist_ok=True)
    task_toml = f"""\
version = "1.0"

[metadata]
author_name = "skill-prune-harness"
category = "rust-test-trigger"
difficulty = "easy"
tags = ["{target_skill}", "trigger"]

[environment]
docker_image = "{image_tag}"
cpus = 2
memory_mb = 2048
storage_mb = 4096
skills_dir = "/opt/pilot-skills"
workdir = "/workspace"

[agent]
timeout_sec = 240.0

[verifier]
timeout_sec = 30.0
"""
    (tdir / "task.toml").write_text(task_toml, encoding="utf-8")
    (tdir / "instruction.md").write_text(item["prompt"].strip() + "\n", encoding="utf-8")

    tests_dir = tdir / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    entry_payload = dict(item)
    entry_payload["target_skill"] = target_skill
    (tests_dir / "entry.json").write_text(json.dumps(entry_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tsh = tests_dir / "test.sh"
    tsh.write_text(TEST_SH, encoding="utf-8")
    tsh.chmod(0o755)
PY

echo "=== 构建共享触发集镜像: ${IMAGE_TAG} ==="
docker build -q -t "$IMAGE_TAG" "$IMG_CTX"
chmod -R a+rX "$STAGED_DIR"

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

AGENT_SPEC="preinstalled_opencode:PreinstalledOpenCode"
if [ "$EARLY_STOP" -eq 1 ]; then
  AGENT_SPEC="preinstalled_opencode:TriggerEarlyStopOpenCode"
fi

echo "=== 启动 Harbor 触发集评测: job=${JOB_NAME} attempts=${ATTEMPTS} concurrent=${CONCURRENT} early_stop=${EARLY_STOP}(max_steps=${MAX_STEPS}) skill=${SKILL_DIR:-ORIGINAL} ==="
HOME="$RUN_HOME" USER="$RUN_USER" PILOT_TRIGGER_MAX_STEPS="$MAX_STEPS" PYTHONPATH="/srv/pilot/scripts${PYTHONPATH:+:$PYTHONPATH}" \
setpriv --reuid=1000 --regid=1000 --groups="$DOCKER_GID" \
  /srv/pilot/venv/bin/harbor run \
  -p "$STAGED_DIR" \
  --agent "$AGENT_SPEC" \
  --ak "opencode_config=${OPENCODE_CFG}" \
  --model "deepseek-compat/${MODEL_ID}" \
  --env docker \
  --n-attempts "$ATTEMPTS" \
  --n-concurrent "$CONCURRENT" \
  --jobs-dir "$JOBS_DIR" \
  --job-name "$JOB_NAME" \
  --yes

echo "=== 汇总触发集结果 ==="
/srv/pilot/venv/bin/python /srv/pilot/scripts/summarize_run.py \
  "$JOBS_DIR/$JOB_NAME" \
  --price-file /srv/pilot/configs/deepseek-prices.json \
  --model "deepseek-compat/${MODEL_ID}" \
  --out "$JOBS_DIR/$JOB_NAME/summary.json"
