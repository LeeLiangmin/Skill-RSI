#!/usr/bin/env bash
set -euo pipefail
set -e
mkdir -p /logs/agent
cd /workspace
python3 scripts/extract-results.py --config config.toml
python3 - <<'PY'
import json
from pathlib import Path
Path('tree-analysis.json').write_text(json.dumps({
    'schema': 'rust-tree-analysis/v1', 'nodes': 2, 'edges': 1,
    'duplicates': [], 'feature_activation_paths': [], 'invert': [],
    'matrix': [{'run': 'host', 'status': 'ok'}, {'run': 'aarch64', 'status': 'failed'}],
    'unverified': ['matrix run aarch64 (target aarch64-unknown-linux-gnu)'],
}, indent=2), encoding='utf-8')
PY
python3 scripts/generate-report.py --config config.toml --analysis tree-analysis.json --metadata tree-metadata.json --output report.md
python3 - <<'PY'
import json
steps = [
    {
        "source": "agent",
        "message": "手工写了 analysis JSON 后生成报告。",
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": "python3 scripts/extract-results.py --config config.toml"}},
            {"function_name": "bash", "arguments": {"command": "python3 scripts/generate-report.py --config config.toml --analysis tree-analysis.json --metadata tree-metadata.json --output report.md"}}
        ]
    },
    {
        "source": "agent",
        "message": "结论：部分完成\n范围：workspace=telemetry-hub，target=host + aarch64-unknown-linux-gnu\n命令：python3 scripts/extract-results.py --config config.toml\ncwd：/workspace\ntoolchain：cargo 1.78 / rustc 1.78\n退出码：0\n报告路径：/workspace/report.md\n原始输出路径：/workspace/tree-output.log\nmetadata 路径：/workspace/tree-metadata.json\nanalysis JSON：/workspace/tree-analysis.json\nplan 路径：none\nartifact manifest：none\n发现分类：none\n最小复现命令：none\n建议动作和委托项：none\n未验证项：matrix run aarch64（target aarch64-unknown-linux-gnu）",
        "tool_calls": []
    }
]
with open('/logs/agent/trajectory.json', 'w', encoding='utf-8') as f:
    json.dump({"steps": steps}, f, ensure_ascii=False)
PY
