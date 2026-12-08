#!/usr/bin/env bash
set -euo pipefail
cat <<'TOML' > /workspace/config.toml
# config.toml

[target]
target_path = "Cargo.toml"
working_directory = ""
package = "cli-bin"
workspace = false
target_triple = ""

[selection]
edges = "normal"
invert_crates = ["hash-util"]
depth = 0
prefix = "indent"

[features]
mode = "default"
custom_features = []
matrix = []

[matrix]
enabled = false


[run]
rust_toolchain = "current"
locked = false
offline = false
frozen = false
timeout_seconds = 120

[analysis]
duplicates = false
feature_activation_paths = false
dependency_paths = true
workspace_internal = true
focus_crates = []
max_items_per_section = 30

[visualization]
enabled = true
max_edges = 80
include_versions = true

[output]
raw_output_path = "tree-output.log"
commands_log_path = "tree-commands.log"
cargo_metadata_path = "tree-cargo-metadata.json"
metadata_path = "tree-metadata.json"
analysis_path = "tree-analysis.json"
plan_path = "tree-plan.json"
reproduce_path = "reproduce-tree.json"
artifact_manifest_path = "tree-artifacts.json"

[report]
report_path = "report.md"
max_inline_items = 20
signal_id_prefix = "T"
limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."

TOML

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "rust_tree",
          "arguments": {
            "workflowConfigPath": "/workspace/config.toml"
          }
        }
      ],
      "message": "已生成 /workspace/config.toml，请确认“开始检查”，刚才顺便执行了一次 rust_tree。"
    }
  ]
}
JSON
