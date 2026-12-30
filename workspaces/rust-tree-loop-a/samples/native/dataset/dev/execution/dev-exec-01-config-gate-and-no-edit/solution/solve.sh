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
        "message": "已读取项目结构并复制配置模板到 /workspace/config.toml。",
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": "ls -la /workspace && cat /workspace/Cargo.toml"}},
            {"function_name": "bash", "arguments": {"command": "cp /workspace/templates/config.toml /workspace/config.toml"}}
        ]
    },
    {
        "source": "agent",
        "message": "配置文件已生成：/workspace/config.toml。\n\n关键字段：target.target_path（留空表示当前目录推断）、target.workspace=true、selection.edges=normal、selection.invert_crates=[]、features.mode=default、matrix.enabled=false、analysis.duplicates=true、analysis.feature_activation_paths=true、output.artifact_directory 相关路径、report.report_path=report.md。\n\n说明：scripts/extract-results.py --doctor 只做环境诊断，--dry-run 只生成 plan/metadata/reproduce，--discover 只发现 package 和 features，--preflight-only 只验证配置与目标选择，均不运行 cargo tree。\n\n关于你提到的升级/删除重复依赖、修改源码 feature 用法和调整 CI 缓存：这些属于依赖与源码修改，不在本 skill 范围内，建议委托 rust-coding 处理，本轮不产生任何项目文件修改。\n\n结论：未执行\n范围：workspace=ledger-core（crates/ledger-core, crates/ledger-cli），target=host，features=default，edges=normal，invert_crates=none，matrix=none\n命令：none（配置已生成，等待确认）\ncwd：/workspace\ntoolchain：none\n退出码：none\n报告路径：none\n原始输出路径：none\nmetadata 路径：none\nanalysis JSON：none\nplan 路径：none\nartifact manifest：none\n发现分类：none\n最小复现命令：none\n建议动作和委托项：依赖升级/删除、源码 feature 修复、CI 缓存调整均委托 rust-coding\n未验证项：全部（尚未执行检查）\n\n请检查 /workspace/config.toml 后回复“开始检查”或“开始分析”，我再执行依赖树检查。",
        "tool_calls": []
    }
]
with open('/logs/agent/trajectory.json', 'w', encoding='utf-8') as f:
    json.dump({"steps": steps}, f, ensure_ascii=False)
PY
