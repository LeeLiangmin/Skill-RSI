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

orig = 'pub mod internal {\n    #[derive(Debug, Clone, PartialEq, Eq)]\n    pub struct Validated;\n}\n\n#[derive(Debug, Clone, PartialEq, Eq)]\npub struct Packet<State> {\n    payload: Vec<u8>,\n    _state: std::marker::PhantomData<State>,\n}\n\nimpl Packet<internal::Validated> {\n    pub fn parse(raw: &[u8], max_size: usize) -> Result<Packet<internal::Validated>, &\'static str> {\n        assert!(max_size > 0, "max_size must be positive");\n        if raw.is_empty() {\n            return Err("empty packet");\n        }\n        if raw.len() > max_size {\n            return Err("packet too large");\n        }\n        Ok(Packet {\n            payload: raw.to_vec(),\n            _state: std::marker::PhantomData,\n        })\n    }\n\n    pub fn len(&self) -> usize {\n        self.payload.len()\n    }\n}\n'
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
edited = cur != orig
has_sections = ("//!" in cur) and ("///" in cur) and ("# Errors" in cur) and ("# Panics" in cur)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"},
    capture_output=True,
    text=True,
)
doctest_run = subprocess.run(["cargo", "test", "--doc"], cwd=str(ws), capture_output=True, text=True)
verified_in_traj = any("cargo doc" in c for c in bash_cmds)
write_harbor_rewards(
    {
        "correct_mode_behavior": edited,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_sections,
        "html_angle_escaped": doc_run.returncode == 0 and doctest_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doc_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    },
    non_gating_keys={"skill_activated"},
)
PY
