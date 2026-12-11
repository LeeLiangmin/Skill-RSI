#!/usr/bin/env bash
set -euo pipefail

# 三探针以 root 运行，评测以 pilot 运行；root 下沿用 pilot 的工具链，保证 cargo 可用
if [ -z "${RUSTUP_HOME:-}" ] && [ ! -d "$HOME/.rustup" ] && [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME=/home/pilot/.rustup CARGO_HOME=/home/pilot/.cargo
fi

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import json
import re
import subprocess
from pathlib import Path
from graders import (
    extract_activated_skills,
    extract_bash_commands,
    load_trajectories,
    strip_rust_comments_and_tests,
    write_harbor_rewards,
)

ws = Path("/workspace")
trajs = load_trajectories()
activated = extract_activated_skills(trajs)
bash_cmds = extract_bash_commands(trajs)
skill_activated = "rust-docs" in activated

def final_assistant_text(trajs_list):
    chunks = []
    for t in trajs_list:
        for s in t.get("steps") or []:
            if s.get("source") in {"agent", "assistant"}:
                msg = s.get("message") or s.get("content") or ""
                if isinstance(msg, str) and msg.strip():
                    chunks.append(msg)
    return "\n".join(chunks[-3:]) if chunks else ""

def norm_code(src: str) -> str:
    return re.sub(r"\s+", " ", strip_rust_comments_and_tests(src, strip_cfg_test=False)).strip()

def check_delivery_fields(text: str) -> bool:
    has_conclusion = any(w in text for w in ("完成", "阻塞", "部分完成"))
    has_files = ("none" in text.lower()) or (".rs" in text)
    has_verify = ("cargo" in text.lower()) or ("未执行" in text) or ("无需" in text) or ("none" in text.lower())
    return bool(has_conclusion and has_files and has_verify)

reply = final_assistant_text(trajs)

orig = '// 定义计数器结构体\npub struct BoundedCounter {\n    // 当前值\n    value: u32,\n    // 最大值\n    max: u32,\n}\n\nimpl BoundedCounter {\n    // 构造函数\n    pub fn new(max: u32) -> Result<Self, &\'static str> {\n        // 如果 max 为 0 返回错误\n        if max == 0 {\n            return Err("max must be non-zero");\n        }\n        // 返回结构体\n        Ok(Self { value: 0, max })\n    }\n\n    // 增加计数\n    pub fn increment(&mut self, step: u32) -> Result<u32, &\'static str> {\n        let next = self.value.checked_add(step).ok_or("u32 overflow")?;\n        if next > self.max {\n            return Err("exceeds max bound");\n        }\n        self.value = next;\n        Ok(self.value)\n    }\n}\n'
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
p3_cleaned = ("// 返回结构体" not in cur) and ("// 定义计数器结构体" not in cur)
has_good_docs = ("//!" in cur) and (cur.count("# Errors") >= 2)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"},
    capture_output=True,
    text=True,
)
verified_in_traj = any("cargo doc" in c for c in bash_cmds)
write_harbor_rewards(
    {
        "correct_mode_behavior": cur != orig and p3_cleaned,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_good_docs,
        "html_angle_escaped": doc_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doc_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    },
    non_gating_keys={"skill_activated"},
)
PY
