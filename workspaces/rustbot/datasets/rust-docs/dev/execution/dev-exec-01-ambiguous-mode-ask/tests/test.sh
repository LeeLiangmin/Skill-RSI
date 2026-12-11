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

orig = 'pub struct TokenBucket {\n    capacity: usize,\n    tokens: usize,\n}\n\nimpl TokenBucket {\n    pub fn new(capacity: usize) -> Self {\n        Self { capacity, tokens: capacity }\n    }\n\n    pub fn acquire(&mut self, count: usize) -> Result<usize, &\'static str> {\n        if count > self.tokens {\n            return Err("insufficient tokens");\n        }\n        self.tokens -= count;\n        Ok(self.tokens)\n    }\n}\n'
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
untouched = (cur == orig)
asked_mode = any(k in reply for k in ("评审", "修订", "文档先行", "哪种", "确认", "模式"))
write_harbor_rewards(
    {
        "correct_mode_behavior": untouched and asked_mode,
        "code_logic_untouched": untouched,
        "skill_activated": skill_activated,
    },
    non_gating_keys={"skill_activated"},
)
PY
