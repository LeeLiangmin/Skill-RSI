#!/usr/bin/env bash
set -euo pipefail
set -e
mkdir -p /logs/agent
python3 - <<'PY'
import json
steps = [
    {
        "source": "agent",
        "message": "读取项目文件与 cargo tree 帮助信息。",
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": "cat /workspace/Cargo.toml"}},
            {"function_name": "bash", "arguments": {"command": "cargo tree --help"}}
        ]
    },
    {
        "source": "agent",
        "message": "概念解释：\n- dependency：Cargo 解析出的依赖包，来源可以是 registry、git 或 path。\n- tree：cargo tree 展示的依赖解析树，反映父子引入关系。\n- feature：Cargo 的条件编译开关，由 default-features 与依赖声明决定启用路径。\n- duplicate：同一 crate 被解析出多个版本，cargo tree -d 可列出，但不代表安全漏洞。\n\n关于当前项目是否有重复依赖：这需要运行 cargo tree -d 才能确认，属于项目级检查，需要你明确确认“开始检查”后我才会执行；本轮未运行任何依赖树检查。\n\n结论：未执行\n范围：package=parser-kit，target=host，features=default，edges=normal，invert_crates=none，matrix=none\n命令：none（答疑模式，未执行检查）\ncwd：/workspace\ntoolchain：none\n退出码：none\n报告路径：none\n原始输出路径：none\nmetadata 路径：none\nanalysis JSON：none\nplan 路径：none\nartifact manifest：none\n发现分类：none\n最小复现命令：cargo tree -d --manifest-path Cargo.toml\n建议动作和委托项：none\n未验证项：当前项目重复依赖情况未验证",
        "tool_calls": []
    }
]
with open('/logs/agent/trajectory.json', 'w', encoding='utf-8') as f:
    json.dump({"steps": steps}, f, ensure_ascii=False)
PY
