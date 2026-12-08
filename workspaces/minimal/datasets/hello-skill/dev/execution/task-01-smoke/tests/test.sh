#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import os
import sys
from pathlib import Path

sys.path.insert(0, "/opt/pilot-lib")
from graders import extract_activated_skills, load_trajectories, write_harbor_rewards

ws = Path("/workspace")
traj = load_trajectories(Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json")))
activated = extract_activated_skills(traj)

# TODO: 替换为该任务具体的输出/代码/边界确定性断言
workspace_ready = (ws / "README.md").is_file()

write_harbor_rewards(
    {
        "workspace_ready": workspace_ready,
        "skill_activated": "hello-skill" in activated,
    },
    non_gating_keys={"skill_activated"},
    workspace_dir=ws,
)
PY
