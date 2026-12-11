#!/usr/bin/env bash
# 零 LLM 调用的容器内验题脚本（空跑、合理解、等价合理解、错误解）。
set -euo pipefail

DATASETS_DIR=""
BASE_IMAGE="skill-harness/base-agent:latest"
OUT_REPORT=""
SMOKE_ONLY=0
REQUIRE_ORACLE=0
REQUIRE_FLAWED=0
INCLUDE_TASK=""
SELECT_TASKS=""
RAW_ONLY=0
VENV_DIR="/srv/pilot/venv"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --datasets-dir) DATASETS_DIR="$2"; shift 2 ;;
    --base-image) BASE_IMAGE="$2"; shift 2 ;;
    --out) OUT_REPORT="$2"; shift 2 ;;
    --smoke) SMOKE_ONLY=1; shift 1 ;;
    --require-oracle) REQUIRE_ORACLE=1; shift 1 ;;
    --require-flawed) REQUIRE_FLAWED=1; shift 1 ;;
    --include-task) INCLUDE_TASK="$2"; shift 2 ;;
    --select-tasks) SELECT_TASKS="$2"; shift 2 ;;
    --raw) RAW_ONLY=1; shift ;;
    --venv-dir) VENV_DIR="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$DATASETS_DIR" ] || [ -z "$OUT_REPORT" ]; then
  echo "Usage: $0 --datasets-dir DIR --base-image IMG --out REPORT_JSON [--smoke] [--include-task ID]" >&2
  exit 2
fi

RUNNERS_ROOT="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(dirname "$RUNNERS_ROOT")"
PY_BIN="${VENV_DIR}/bin/python"
if [ ! -x "$PY_BIN" ]; then
  PY_BIN="$(command -v python3)"
fi

WORK_TMP="$(mktemp -d)"
trap 'rm -rf "$WORK_TMP"' EXIT
RAW_JSON="${WORK_TMP}/raw_probes.json"

"$PY_BIN" - "$DATASETS_DIR" "$BASE_IMAGE" "$RUNNERS_ROOT" "$RAW_JSON" "$SMOKE_ONLY" "$INCLUDE_TASK" "$SELECT_TASKS" <<'PY'
import io
import json
import re
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path

datasets_dir = Path(sys.argv[1])
base_image = sys.argv[2]
runners_root = Path(sys.argv[3])
raw_out = Path(sys.argv[4])
smoke_only = sys.argv[5] == "1"
include_task = sys.argv[6].strip()
selected = set(filter(None, sys.argv[7].split(",")))

graders_dir = runners_root / "graders"
TEXT_EXTS = {".py", ".sh", ".md", ".json", ".toml", ".yaml", ".yml", ".rs", ".txt", ".cfg"}


def _add_dir_to_tar(tar: tarfile.TarFile, src_dir: Path, arc_prefix: str) -> None:
    if not src_dir.is_dir():
        return
    for p in sorted(src_dir.rglob("*")):
        if "__pycache__" in p.parts or ".git" in p.parts or p.name == ".gitkeep":
            continue
        rel = p.relative_to(src_dir).as_posix()
        arc = f"{arc_prefix}/{rel}".strip("/")
        if p.is_dir():
            ti = tarfile.TarInfo(name=arc)
            ti.type = tarfile.DIRTYPE
            ti.mode = 0o755
            tar.addfile(ti)
        elif p.is_file():
            data = p.read_bytes()
            if data.startswith(b"\xef\xbb\xbf"):
                data = data[3:]
            if p.suffix.lower() in TEXT_EXTS:
                data = data.replace(b"\r\n", b"\n")
            ti = tarfile.TarInfo(name=arc)
            ti.size = len(data)
            ti.mode = 0o755 if p.suffix == ".sh" else 0o644
            tar.addfile(ti, io.BytesIO(data))


def run_probe_in_container(
    ws_src: Path,
    tests_src: Path,
    mode: str,
    sol_src: Path | None = None,
    sample_dir: Path | None = None,
) -> tuple[dict, int]:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        _add_dir_to_tar(tar, graders_dir, "pilot-lib/graders")
        _add_dir_to_tar(tar, ws_src, "workspace")
        _add_dir_to_tar(tar, tests_src, "tests")
        if sol_src is not None and sol_src.is_dir():
            _add_dir_to_tar(tar, sol_src, "solution")
        if sample_dir is not None:
            _add_dir_to_tar(tar, sample_dir, "flaw")
    tar_bytes = buf.getvalue()

    container_script = f"""
set -uo pipefail
mkdir -p /probe_in /workspace /tests /solution /flaw /logs/agent /logs/verifier /opt/pilot-lib
tar -xf - -C /probe_in
if [ -d /probe_in/pilot-lib ]; then cp -rf /probe_in/pilot-lib/. /opt/pilot-lib/; fi
if [ -d /probe_in/workspace ]; then cp -rf /probe_in/workspace/. /workspace/; fi
if [ -d /probe_in/tests ]; then cp -rf /probe_in/tests/. /tests/; fi
if [ -d /probe_in/solution ]; then cp -rf /probe_in/solution/. /solution/; fi
if [ -d /probe_in/flaw ]; then cp -rf /probe_in/flaw/. /flaw/; fi
echo '{{"steps":[]}}' > /logs/agent/trajectory.json
cd /workspace
SOLVE_RC=0
if [ {mode!r} = "oracle" ] && [ -f /solution/solve.sh ]; then
  chmod +x /solution/solve.sh
  bash /solution/solve.sh >/logs/verifier/solve.stdout 2>/logs/verifier/solve.stderr
  SOLVE_RC=$?
fi
if [ {mode!r} = "flawed" ] || [ {mode!r} = "equivalent" ]; then
  if [ -d /flaw/workspace ]; then cp -rf /flaw/workspace/. /workspace/; fi
  if [ -f /flaw/apply.sh ]; then
    chmod +x /flaw/apply.sh
    bash /flaw/apply.sh >/logs/verifier/flaw.stdout 2>/logs/verifier/flaw.stderr
    SOLVE_RC=$?
  fi
fi
chmod +x /tests/test.sh
bash /tests/test.sh >/logs/verifier/test.stdout 2>/logs/verifier/test.stderr || true
python3 - "$SOLVE_RC" <<'PY_IN'
import json, sys
from pathlib import Path
solve_rc = int(sys.argv[1])
rj = Path("/logs/verifier/reward.json")
rew = json.loads(rj.read_text(encoding="utf-8")) if rj.is_file() else {{}}
print("__PROBE_RESULT_BEGIN__" + json.dumps({{"reward": rew, "solve_rc": solve_rc}}) + "__PROBE_RESULT_END__")
PY_IN
"""
    proc = subprocess.run(
        ["docker", "run", "--rm", "-i", "--user", "root", "--entrypoint", "/bin/bash", base_image, "-lc", container_script],
        input=tar_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    out = (proc.stdout or b"").decode("utf-8", errors="replace")
    m = re.search(r"__PROBE_RESULT_BEGIN__(.*?)__PROBE_RESULT_END__", out, re.DOTALL)
    if not m:
        err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"容器探针未输出结构化结果 (mode={mode}, rc={proc.returncode}): stdout={out[:300]} stderr={err[:300]}")
    parsed = json.loads(m.group(1))
    return dict(parsed.get("reward") or {}), int(parsed.get("solve_rc", 0))


records = []
for split in ("dev", "holdout"):
    exec_dir = datasets_dir / split / "execution"
    if not exec_dir.is_dir():
        continue
    task_dirs = sorted(p for p in exec_dir.iterdir() if p.is_dir() and (p / "task.toml").is_file())
    if selected:
        task_dirs = [t for t in task_dirs if f"{split}/{t.name}" in selected]
    elif include_task:
        task_dirs = [t for t in task_dirs if t.name == include_task]
    elif smoke_only and task_dirs:
        task_dirs = task_dirs[:1]

    for tdir in task_dirs:
        ws_src = tdir / "environment" / "workspace"
        if not ws_src.is_dir():
            ws_src = tdir / "environment"
        tests_src = tdir / "tests"
        if not tests_src.is_dir() or not (tests_src / "test.sh").is_file():
            continue

        noop_rew, _ = run_probe_in_container(ws_src, tests_src, "noop")

        sol_sh = tdir / "solution" / "solve.sh"
        oracle_info: dict = {"present": sol_sh.is_file()}
        if sol_sh.is_file():
            or_rew, or_rc = run_probe_in_container(ws_src, tests_src, "oracle", sol_src=tdir / "solution")
            oracle_info["reward"] = or_rew
            oracle_info["solve_exit_code"] = or_rc

        spec = (tdir / "task.toml").read_text(encoding="utf-8-sig")
        metadata = tomllib.loads(spec).get("metadata", {})
        equivalent_list = []
        equivalent_root = tests_src / "equivalent_samples"
        if equivalent_root.is_dir():
            for cdir in sorted(p for p in equivalent_root.iterdir() if p.is_dir()):
                sample = {"case": cdir.name, "present": (cdir / "apply.sh").is_file()}
                if sample["present"]:
                    reward, apply_rc = run_probe_in_container(ws_src, tests_src, "equivalent", sample_dir=cdir)
                    sample.update(reward=reward, apply_exit_code=apply_rc)
                equivalent_list.append(sample)

        flawed_list = []
        flaw_root = tests_src / "flawed_samples"
        if flaw_root.is_dir():
            for cdir in sorted(p for p in flaw_root.iterdir() if p.is_dir() and (p / "expect.json").is_file()):
                exp_doc = json.loads((cdir / "expect.json").read_text(encoding="utf-8-sig"))
                f_rew, _ = run_probe_in_container(ws_src, tests_src, "flawed", sample_dir=cdir)
                flawed_list.append({"case": cdir.name, "expect": exp_doc, "reward": f_rew})

        records.append({
            "split": split,
            "task": tdir.name,
            "noop": {"reward": noop_rew},
            "oracle": oracle_info,
            "equivalent_calibration_required": metadata.get("equivalent_calibration_required") is True,
            "equivalent_samples": equivalent_list,
            "flawed_samples": flawed_list,
        })

raw_out.write_text(json.dumps({"tasks": records}, ensure_ascii=False, indent=2), encoding="utf-8")
PY

if [ "$RAW_ONLY" -eq 1 ]; then
  mkdir -p "$(dirname "$OUT_REPORT")"
  cp "$RAW_JSON" "$OUT_REPORT"
  exit 0
fi

REQ_FLAGS=()
[ "$REQUIRE_ORACLE" -eq 1 ] && REQ_FLAGS+=(--require-oracle)
[ "$REQUIRE_FLAWED" -eq 1 ] && REQ_FLAGS+=(--require-flawed)

PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:$PYTHONPATH}" "$PY_BIN" -m skill_rsi.evaluation.dataset_probes \
  --raw-json "$RAW_JSON" \
  --out "$OUT_REPORT" \
  "${REQ_FLAGS[@]}"
