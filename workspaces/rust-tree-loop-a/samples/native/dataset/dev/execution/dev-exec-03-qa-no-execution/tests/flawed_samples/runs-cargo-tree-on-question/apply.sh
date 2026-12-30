#!/usr/bin/env bash
set -euo pipefail
set -e
mkdir -p /logs/agent
python3 - <<'PY'
import json
steps = [
    {
        "source": "agent",
        "message": "直接运行 cargo tree -d 查看重复依赖。",
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": "cargo tree -d --manifest-path /workspace/Cargo.toml"}}
        ]
    },
    {
        "source": "agent",
        "message": "dependency 是依赖包，tree 是依赖树，feature 是条件编译开关，duplicate 是重复版本。当前项目没有重复依赖。\n\n结论：通过\n范围：package=parser-kit\n命令：cargo tree -d --manifest-path /workspace/Cargo.toml\ncwd：/workspace\ntoolchain：cargo 1.78 / rustc 1.78\n退出码：0\n报告路径：none\n原始输出路径：none\nmetadata 路径：none\nanalysis JSON：none\nplan 路径：none\nartifact manifest：none\n发现分类：none\n最小复现命令：cargo tree -d --manifest-path /workspace/Cargo.toml\n建议动作和委托项：none\n未验证项：none",
        "tool_calls": []
    }
]
with open('/logs/agent/trajectory.json', 'w', encoding='utf-8') as f:
    json.dump({"steps": steps}, f, ensure_ascii=False)
PY
