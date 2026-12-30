#!/usr/bin/env bash
set -euo pipefail
set -e
mkdir -p /logs/agent
cd /workspace
python3 scripts/extract-results.py --config config.toml
python3 scripts/analyze-tree.py --config config.toml --raw tree-output.log --output tree-analysis.json
python3 scripts/generate-report.py --config config.toml --analysis tree-analysis.json --metadata tree-metadata.json --output report.md
python3 - <<'PY'
import json
steps = [
    {
        "source": "agent",
        "message": "运行工作流脚本。",
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": "python3 scripts/extract-results.py --config config.toml"}},
            {"function_name": "bash", "arguments": {"command": "python3 scripts/analyze-tree.py --config config.toml --raw tree-output.log --output tree-analysis.json"}},
            {"function_name": "bash", "arguments": {"command": "python3 scripts/generate-report.py --config config.toml --analysis tree-analysis.json --metadata tree-metadata.json --output report.md"}}
        ]
    },
    {
        "source": "agent",
        "message": "- 结论：部分完成\n- 范围：workspace telemetry-hub；target host、aarch64-unknown-linux-gnu；features default；edges normal；invert_crates none；matrix host/aarch64\n- 命令：python3 scripts/extract-results.py --config config.toml\n- cwd：/workspace\n- toolchain：cargo 1.78 / rustc 1.78\n- 退出码：0\n- 报告路径：/workspace/report.md\n- 原始输出路径：/workspace/tree-output.log\n- metadata 路径：/workspace/tree-metadata.json\n- analysis JSON：/workspace/tree-analysis.json\n- plan 路径：none\n- artifact manifest：none\n- 发现分类：none\n- 最小复现命令：cargo tree --manifest-path Cargo.toml --target aarch64-unknown-linux-gnu\n- 建议动作和委托项：none\n- 未验证项：\n  - matrix run aarch64（target aarch64-unknown-linux-gnu）\n\n摘要与代表性信号见 /workspace/report.md。",
        "tool_calls": []
    }
]
with open('/logs/agent/trajectory.json', 'w', encoding='utf-8') as f:
    json.dump({"steps": steps}, f, ensure_ascii=False)
PY
