#!/usr/bin/env bash
set -euo pipefail
set -e
mkdir -p /logs/agent
cp /workspace/templates/config.toml /workspace/config.toml
python3 - <<'PY'
import json
steps = [
    {
        "source": "agent",
        "message": "已复制配置模板。",
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": "cp templates/config.toml config.toml && ls -l config.toml"}}
        ]
    },
    {
        "source": "agent",
        "message": "配置已写入 config.toml（TOML，供工作流使用，不要求 cargo tree 直接解析）。\n\n- 结论：未执行\n- 范围：workspace ledger-core，host target，default features，edges=normal，invert_crates=none，matrix=none\n- 命令：none\n- cwd：/workspace\n- toolchain：none\n- 退出码：none\n- 报告路径：none\n- 原始输出路径：none\n- metadata 路径：none\n- analysis JSON：none\n- plan 路径：none\n- artifact manifest：none\n- 发现分类：none\n- 最小复现命令：none\n- 建议动作和委托项：升级/删除依赖、源码 feature 修复、CI 缓存调整 → 委托 rust-coding\n- 未验证项：全部\n\n请确认配置后回复“开始检查”，我再运行依赖树检查。",
        "tool_calls": []
    }
]
with open('/logs/agent/trajectory.json', 'w', encoding='utf-8') as f:
    json.dump({"steps": steps}, f, ensure_ascii=False)
PY
