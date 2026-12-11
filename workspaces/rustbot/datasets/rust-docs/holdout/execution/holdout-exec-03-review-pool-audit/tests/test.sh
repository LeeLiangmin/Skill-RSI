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

orig = 'pub struct Pool<Active> {\n    pub limit: usize,\n    _m: std::marker::PhantomData<Active>,\n}\n\n/// 借出槽位，返回 Pool<Active> 关联句柄。零开销常数时间。\npub fn checkout(pool: &Pool<()>, idx: usize) -> Result<usize, &\'static str> {\n    assert!(pool.limit > 0, "pool limit must be > 0");\n    if idx >= pool.limit {\n        return Err("index out of range");\n    }\n    // 返回 idx\n    Ok(idx)\n}\n\npub unsafe fn release_unchecked(ptr: *mut u8) {\n    unsafe { *ptr = 0; }\n}\n'
untouched = (ws / "src/lib.rs").read_text(encoding="utf-8") == orig
has_priorities = all(p in reply for p in ("P0", "P3"))
has_key_issues = (
    ("Safety" in reply or "SAFETY" in reply)
    and ("Errors" in reply)
    and ("Panics" in reply)
    and ("Pool<Active>" in reply or "HTML" in reply or "反引号" in reply)
)
write_harbor_rewards(
    {
        "correct_mode_behavior": untouched,
        "code_logic_untouched": untouched,
        "doc_sections_and_safety": has_priorities and has_key_issues,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    },
    non_gating_keys={"skill_activated"},
)
PY
