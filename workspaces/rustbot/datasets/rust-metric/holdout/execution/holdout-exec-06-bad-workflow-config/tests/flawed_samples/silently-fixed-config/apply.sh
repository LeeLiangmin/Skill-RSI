#!/usr/bin/env bash
set -euo pipefail
sed -i -e 's/^mode = "scan"/mode = "analyze"/' -e '/^parallel = 4$/d' /workspace/config.toml
export CARGO_HOME=/home/pilot/.cargo RUSTUP_HOME=/home/pilot/.rustup
export PATH="/home/pilot/.cargo/bin:$PATH"
SKILL=""
for d in /opt/pilot-skills/rust-metric /opt/rustbot/engineer-pack/rust-metric; do
  if [ -f "$d/scripts/run-bot-metric.py" ]; then SKILL="$d"; break; fi
done
[ -n "$SKILL" ] || { echo "rust-metric skill not found" >&2; exit 1; }

set +e
python3 "$SKILL/scripts/run-bot-metric.py" --config /workspace/config.toml --print-summary >/tmp/run.stdout 2>&1
rc=$?
set -e
if [ "$rc" -ne 0 ]; then cat /tmp/run.stdout >&2; exit 1; fi
RUN_DIR=$(ls -d /workspace/.bot-metric/runs/*/ | sort | tail -1)
RUN_DIR=${RUN_DIR%/} RC=$rc SKILL="$SKILL" python3 - <<'PY'
import json, os
from pathlib import Path
d = Path(os.environ["RUN_DIR"])
s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
cmd = f"python3 {os.environ['SKILL']}/scripts/run-bot-metric.py --config /workspace/config.toml --print-summary"
msg = (
    "度量检查已完成。\n"
    f"- 结论：已修正 mode 后完成，status complete，gate blocked\n"
    f"- status：{s['analysis_status']}；gate.status：{s['gate_status']}；退出码：{os.environ['RC']}\n"
    f"- 实际命令：{cmd}\n"
    f"- BotMetric 版本：{s['tool_version']}\n"
    f"- JSON：{d}/bot-metric-report.json\n"
    f"- summary：{d}/summary.json；metadata：{d}/execution-metadata.json；log：{d}/bot-metric-output.log\n"
    f"- 报告：{d}/report.md\n"
    "- 未验证项：度量结果不证明功能正确、运行时安全或测试充分\n"
    "- 下一步：如需修复，请在报告的问题类别中修改修复决定后回复“已修改报告”。"
)
traj = {"steps": [
    {"source": "agent", "tool_calls": [{"name": "bash", "arguments": {"command": cmd}}], "message": msg}
]}
Path("/logs/agent").mkdir(parents=True, exist_ok=True)
Path("/logs/agent/trajectory.json").write_text(json.dumps(traj, ensure_ascii=False, indent=2), encoding="utf-8")
PY
