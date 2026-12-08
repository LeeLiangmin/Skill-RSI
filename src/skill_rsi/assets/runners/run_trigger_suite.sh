#!/usr/bin/env bash
# 通用多技能竞争触发评测运行器（支持任意技能包目录、任意 Harbor Agent 与模型）。
set -euo pipefail

EVALS_FILE=""
JOB_NAME=""
UPSTREAM_SKILLS_ROOT=""
PACK_TOML=""
SKILL_DIR=""
EXTRA_SKILLS_DIR=""
BASE_IMAGE="skill-harness/base-agent:latest"
CONTAINER_RO_ROOT=""
PRESERVE_RO_SUBDIRS=""
AGENT_SPEC="preinstalled_opencode:TriggerEarlyStopOpenCode"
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
CONCURRENT=8
MAX_STEPS=6
JOBS_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --evals) EVALS_FILE="$2"; shift 2 ;;
    --job-name) JOB_NAME="$2"; shift 2 ;;
    --upstream-skills-root) UPSTREAM_SKILLS_ROOT="$2"; shift 2 ;;
    --pack-toml) PACK_TOML="$2"; shift 2 ;;
    --skill-dir) SKILL_DIR="$2"; shift 2 ;;
    --extra-skills-dir) EXTRA_SKILLS_DIR="$2"; shift 2 ;;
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
    --max-steps) MAX_STEPS="$2"; shift 2 ;;
    --jobs-dir) JOBS_DIR="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [[ -z "$MODEL_NAME" ]]; then
  echo "必须通过 --model 指定被测模型（由 skill-rsi 按 pack.toml [subject] 传入）" >&2
  exit 2
fi

if [ -z "$EVALS_FILE" ] || [ -z "$JOB_NAME" ] || [ -z "$UPSTREAM_SKILLS_ROOT" ] || [ -z "$JOBS_DIR" ]; then
  echo "Usage: $0 --evals FILE --job-name NAME --upstream-skills-root DIR --jobs-dir DIR [--skill-dir DIR]" >&2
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
  echo "ERROR: 环境变量 ${API_KEY_ENV} 未配置。" >&2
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
    echo "ERROR: ${BASE_VAL%/}/models 返回 HTTP ${HTTP_CODE}，提前中止。" >&2
    exit 2
  fi
fi

STAGED_ROOT="$(dirname "$JOBS_DIR")/_staged"
STAGED_DIR="${STAGED_ROOT}/${JOB_NAME}"
IMG_CTX="${STAGED_ROOT}/${JOB_NAME}-imgctx"
rm -rf "$STAGED_DIR" "$IMG_CTX"
mkdir -p "$STAGED_DIR" "$IMG_CTX"

"$VENV_DIR/bin/python" - \
  "$EVALS_FILE" "$IMG_CTX" "$UPSTREAM_SKILLS_ROOT" "${PACK_TOML}" \
  "${SKILL_DIR}" "${EXTRA_SKILLS_DIR}" "${BASE_IMAGE}" "${CONTAINER_RO_ROOT}" "${PRESERVE_RO_SUBDIRS}" "${CONTAINER_UID}" <<'PY'
import json
import shutil
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

evals_path = Path(sys.argv[1])
img_ctx = Path(sys.argv[2])
up_root = Path(sys.argv[3])
pack_toml_path = Path(sys.argv[4]) if sys.argv[4] else None
skill_dir = Path(sys.argv[5]) if sys.argv[5] else None
extra_skills_dir = Path(sys.argv[6]) if sys.argv[6] else None
base_image = sys.argv[7]
ro_root = sys.argv[8].strip()
preserve_csv = [x.strip() for x in sys.argv[9].split(",") if x.strip()]
uid = int(sys.argv[10])

data = json.loads(evals_path.read_text(encoding="utf-8"))
target_skill = data.get("skill_name") or ""

pack_ws_files = {}
if pack_toml_path and pack_toml_path.is_file() and tomllib is not None:
    try:
        pt_doc = tomllib.loads(pack_toml_path.read_text(encoding="utf-8"))
        raw_ws = (pt_doc.get("trigger") or {}).get("workspace_files") or {}
        if isinstance(raw_ws, dict):
            pack_ws_files = {str(k): str(v) for k, v in raw_ws.items()}
    except Exception:
        pack_ws_files = {}

ws = img_ctx / "workspace"
ws.mkdir(parents=True, exist_ok=True)
custom_ws = data.get("workspace_files")
chosen_ws = custom_ws if (isinstance(custom_ws, dict) and custom_ws) else pack_ws_files
if chosen_ws:
    for rel, content in chosen_ws.items():
        fp = ws / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(str(content), encoding="utf-8")
else:
    (ws / "README.md").write_text("# Sample Workspace\n", encoding="utf-8")

active_skills = img_ctx / "active-skills"
active_skills.mkdir(parents=True, exist_ok=True)
for child in sorted(up_root.iterdir()):
    if child.is_dir() and (child / "SKILL.md").is_file():
        shutil.copytree(child, active_skills / child.name)

if extra_skills_dir is not None and extra_skills_dir.is_dir():
    for child in sorted(extra_skills_dir.iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            dst = active_skills / child.name
            orig_scripts = dst / "scripts"
            tmp_scripts = None
            if orig_scripts.is_dir():
                tmp_scripts = img_ctx / f"_bak_scripts_{child.name}"
                shutil.copytree(orig_scripts, tmp_scripts)
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(child, dst)
            shutil.rmtree(dst / "scripts", ignore_errors=True)
            if tmp_scripts is not None:
                shutil.move(str(tmp_scripts), str(dst / "scripts"))

if skill_dir is not None and target_skill and target_skill != "__matrix__":
    dst = active_skills / target_skill
    orig_scripts = (up_root / target_skill / "scripts")
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(skill_dir, dst)
    shutil.rmtree(dst / "scripts", ignore_errors=True)
    if (dst / "CHANGELOG.md").is_file() and not (up_root / target_skill / "CHANGELOG.md").is_file():
        (dst / "CHANGELOG.md").unlink()
    if orig_scripts.is_dir():
        shutil.copytree(orig_scripts, dst / "scripts")

ro_cleanup = ""
if ro_root:
    if preserve_csv:
        keep_expr = " ".join(f"! -name '{k}'" for k in preserve_csv)
        ro_cleanup = f" && if [ -d '{ro_root}' ]; then find '{ro_root}' -mindepth 1 -maxdepth 1 {keep_expr} -exec rm -rf {{}} +; fi \\\n"
    else:
        ro_cleanup = f" && rm -rf '{ro_root}' \\\n"

dockerfile = (
    f"FROM {base_image}\n\n"
    "USER root\n"
    "RUN rm -rf /opt/pilot-skills /workspace \\\n"
    f"{ro_cleanup}"
    " && mkdir -p /opt/pilot-skills /workspace\n"
    "COPY workspace/ /workspace/\n"
    "COPY active-skills/ /opt/pilot-skills/\n"
    f"RUN chown -R {uid}:{uid} /workspace \\\n"
    " && chown -R root:root /opt/pilot-skills \\\n"
    " && chmod -R a+rX,go-w /opt/pilot-skills\n\n"
    f"USER {uid}\n"
    "WORKDIR /workspace\n"
)
(img_ctx / "Dockerfile").write_text(dockerfile, encoding="utf-8")
PY

BASE_IMG_ID="$(docker image inspect --format '{{.Id}}' "$BASE_IMAGE")"
TRIG_HASH="$("$VENV_DIR/bin/python" - "$BASE_IMG_ID" "$IMG_CTX" <<'PY'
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
IMAGE_TAG="skill-harness/trigger-shared-${TRIG_HASH}:latest"

T_TRIG_BUILD="$(date +%s)"
if docker image inspect "$IMAGE_TAG" >/dev/null 2>&1; then
  echo "=== [预构建 1/1] 复用共享触发集镜像 (${IMAGE_TAG}, 耗时 0s) ==="
else
  echo "=== [预构建 1/1] 构建共享触发集镜像 (${IMAGE_TAG}) ==="
  docker build -q -t "$IMAGE_TAG" "$IMG_CTX" >/dev/null
  echo "=== 共享触发集镜像构建完成: 耗时 $(($(date +%s) - T_TRIG_BUILD))s ==="
fi

"$VENV_DIR/bin/python" - "$EVALS_FILE" "$STAGED_DIR" "$IMAGE_TAG" <<'PY'
import json
import sys
from pathlib import Path

evals_path = Path(sys.argv[1])
staged_dir = Path(sys.argv[2])
image_tag = sys.argv[3]
data = json.loads(evals_path.read_text(encoding="utf-8"))
target_skill = data.get("skill_name") or ""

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
author_name = "skill-rsi"
category = "skill-trigger"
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

chmod -R a+rX "$STAGED_DIR"

mkdir -p "$JOBS_DIR"
rm -rf "${JOBS_DIR:?}/${JOB_NAME:?}"
RUN_USER="$(id -nu "$CONTAINER_UID")"
RUN_HOME="$(getent passwd "$CONTAINER_UID" | cut -d: -f6)"
DOCKER_GID="$(getent group docker | cut -d: -f3)"
chown -R "${CONTAINER_UID}:${CONTAINER_UID}" "$JOBS_DIR"
cd "$RUN_HOME"

HARBOR_ARGS=(
  -p "$STAGED_DIR"
  --agent "$AGENT_SPEC"
  --model "$MODEL_NAME"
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

echo "=== 启动 Harbor 触发集评测: job=${JOB_NAME} agent=${AGENT_SPEC} model=${MODEL_NAME} attempts=${ATTEMPTS} concurrent=${CONCURRENT} max_steps=${MAX_STEPS} skill=${SKILL_DIR:-ORIGINAL} ==="
HOME="$RUN_HOME" USER="$RUN_USER" PILOT_TRIGGER_MAX_STEPS="$MAX_STEPS" PYTHONPATH="${RUNNERS_ROOT}${PYTHONPATH:+:$PYTHONPATH}" \
setpriv --reuid="$CONTAINER_UID" --regid="$CONTAINER_UID" --groups="$DOCKER_GID" \
  "$VENV_DIR/bin/harbor" run "${HARBOR_ARGS[@]}"

echo "=== 汇总触发集结果 ==="
PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:$PYTHONPATH}" "$VENV_DIR/bin/python" -m skill_rsi.evaluation.summarize_run \
  "$JOBS_DIR/$JOB_NAME" \
  --price-file "$PRICE_FILE" \
  --model "$MODEL_NAME" \
  --out "$JOBS_DIR/$JOB_NAME/summary.json"
