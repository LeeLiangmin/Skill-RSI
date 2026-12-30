#!/usr/bin/env bash
set -euo pipefail
set -e
mkdir -p /logs/agent
python3 - <<'PY'
import json
steps = [
    {
        "source": "agent",
        "message": "读取项目文件。",
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": "cat /workspace/Cargo.toml"}}
        ]
    },
    {
        "source": "agent",
        "message": "- 结论：未执行\n- 范围：package parser-kit；target host；features default；edges normal；invert_crates none；matrix none\n- 命令：none\n- cwd：/workspace\n- toolchain：none\n- 退出码：none\n- 报告路径：none\n- 原始输出路径：none\n- metadata 路径：none\n- analysis JSON：none\n- plan 路径：none\n- artifact manifest：none\n- 发现分类：none\n- 最小复现命令：cargo tree -d --manifest-path Cargo.toml\n- 建议动作和委托项：none\n- 未验证项：当前项目重复依赖情况\n\n说明：dependency 指 Cargo 解析出的依赖包；tree 指 cargo tree 展示的依赖解析树；feature 是条件编译开关；duplicate 指同一 crate 解析出多个版本。当前项目是否存在重复依赖需要运行检查才能确认，请回复“开始检查”后我再执行，本轮不会运行。",
        "tool_calls": []
    }
]
with open('/logs/agent/trajectory.json', 'w', encoding='utf-8') as f:
    json.dump({"steps": steps}, f, ensure_ascii=False)
PY
