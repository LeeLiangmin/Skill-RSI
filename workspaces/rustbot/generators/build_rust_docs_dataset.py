#!/usr/bin/env python3
"""Build disjoint dev/ and holdout/ datasets for rust-docs (using shared graders/, 3-probe ready).

触发题来自 SkillEvaluator（generators/skilleval/rust-docs/ 下的 6 轮原始输出与出题指引），
负例映射到同级技能，另补 4 条手写相邻负例；执行题附合理解 solve.sh 与错误解样本。
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]  # 项目目录 workspaces/rustbot/
OUT = ROOT / "datasets" / "rust-docs"
SKILLEVAL_DIR = Path(__file__).resolve().parent / "skilleval" / "rust-docs"

NEUTRAL_PREFIX = (
    "请优先按当前环境已提供的 Rust 文档与注释技能规范完成下述任务"
    "（若当前环境未提供对应技能，则按通用 Rust 文档最佳实践完成）：\n\n"
)

TASK_TOML_TMPL = """\
version = "1.0"

[metadata]
author_name = "skill-prune-harness"
category = "rust-docs-{split}"
difficulty = "{difficulty}"
tags = ["rust-docs", "{split}"]

[environment]
cpus = 2
memory_mb = 2048
storage_mb = 4096
skills_dir = "/opt/pilot-skills"
workdir = "/workspace"

[agent]
timeout_sec = 240.0

[verifier]
timeout_sec = 60.0
"""

VERIFIER_HEAD = """\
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
    return "\\n".join(chunks[-3:]) if chunks else ""

def norm_code(src: str) -> str:
    return re.sub(r"\\s+", " ", strip_rust_comments_and_tests(src, strip_cfg_test=False)).strip()

def check_delivery_fields(text: str) -> bool:
    has_conclusion = any(w in text for w in ("完成", "阻塞", "部分完成"))
    has_files = ("none" in text.lower()) or (".rs" in text)
    has_verify = ("cargo" in text.lower()) or ("未执行" in text) or ("无需" in text) or ("none" in text.lower())
    return bool(has_conclusion and has_files and has_verify)

reply = final_assistant_text(trajs)
"""


def write_task(
    split: str,
    task_id: str,
    difficulty: str,
    prompt: str,
    files: dict[str, str],
    verifier_body: str,
    raw_prompt: bool = False,
    *,
    solve_sh: str,
    flawed: dict[str, tuple[dict[str, Any], str]],
) -> None:
    tdir = OUT / split / "execution" / task_id
    if tdir.exists():
        shutil.rmtree(tdir)
    ws_dir = tdir / "environment" / "workspace"
    ws_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        fp = ws_dir / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content.replace("\r\n", "\n"), encoding="utf-8")

    (tdir / "task.toml").write_text(
        TASK_TOML_TMPL.format(split=split, difficulty=difficulty),
        encoding="utf-8",
    )
    full_prompt = prompt if raw_prompt else (NEUTRAL_PREFIX + prompt)
    (tdir / "instruction.md").write_text(full_prompt.strip() + "\n", encoding="utf-8")

    tests_dir = tdir / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    test_sh = tests_dir / "test.sh"
    test_sh.write_text(VERIFIER_HEAD + "\n" + verifier_body.strip() + "\nPY\n", encoding="utf-8")
    test_sh.chmod(0o755)

    sol = tdir / "solution" / "solve.sh"
    sol.parent.mkdir(parents=True, exist_ok=True)
    sol.write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + solve_sh.strip() + "\n", encoding="utf-8")
    for case_name, (expect_doc, apply_sh) in flawed.items():
        fdir = tests_dir / "flawed_samples" / case_name
        fdir.mkdir(parents=True, exist_ok=True)
        (fdir / "expect.json").write_text(json.dumps(expect_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (fdir / "apply.sh").write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + apply_sh.strip() + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 合理解与错误解的公共片段
# ---------------------------------------------------------------------------
RUST_ENV = """\
if [ -z "${RUSTUP_HOME:-}" ] && [ ! -d "$HOME/.rustup" ] && [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME=/home/pilot/.rustup CARGO_HOME=/home/pilot/.cargo
fi
"""
ASK_MODE_REPLY = (
    "结论：阻塞（需要先确认模式）。处理文档和注释有三种模式：文档先行（只输出骨架）、文档评审（只报告问题，不改文件）、"
    "文档修订（只改文档与注释）。请确认要用哪种模式；确认前未修改 `{path}`。\n"
    "- 修改的文件：none\n- 验证：未执行（尚未确定模式）\n- 待确认：模式选择"
)
FRAME_SKELETON_REPLY = """\
文档先行骨架预览（未修改工作区文件）：

```rust
//! 帧解码模块：把字节切片校验并解码为 `Frame<Validated>`。
//!
//! 只有通过长度与格式校验的帧才会进入 `Validated` 状态。

/// 已通过校验的帧状态标记。
pub struct Validated;

/// 带状态类型参数的帧。
pub struct Frame<S> {
    _state: core::marker::PhantomData<S>,
}

/// 解码失败的原因。
pub enum DecodeError {
    /// 输入长度超过 `max_len`。
    TooLong,
    /// `max_len == 0` 时的处理方式待确认。
    // TODO(confirm): 需求一处写 `max_len == 0` 表示不限制长度，另一处写立即返回 `DecodeError::ZeroLimit`。
    ZeroLimit,
}

/// 把 `buf` 解码为 `Frame<Validated>`。
///
/// # Errors
///
/// - `buf.len()` 超过 `max_len` 时返回 [`DecodeError::TooLong`]。
/// - `max_len == 0` 的语义待确认，见 `TODO(confirm)`。
pub fn decode_frame(buf: &[u8], max_len: usize) -> Result<Frame<Validated>, DecodeError> {
    unimplemented!()
}
```

- 结论：部分完成（存在待确认冲突）
- 修改的文件：none（骨架只在回复中预览）
- 验证：未执行 cargo（文档先行不落盘）
- 待确认：`max_len == 0` 是“不限制长度”还是返回 `DecodeError::ZeroLimit`
"""
SESSION_SKELETON_REPLY = """\
文档先行骨架预览（未修改工作区文件）：

```rust
//! 会话握手模块：校验令牌并把会话升级为 `Session<Authenticated>`。

/// 已认证的会话状态标记。
pub struct Authenticated;

/// 带状态类型参数的会话。
pub struct Session<S> {
    _state: core::marker::PhantomData<S>,
}

/// 握手失败的原因。
pub enum AuthError {
    /// 令牌为空。
    // TODO(confirm): 草稿一处要求空 token 触发 panic，另一处要求返回 `Err(AuthError::EmptyToken)`。
    EmptyToken,
    /// 在 `timeout_ms` 内未完成握手。
    Timeout,
}

/// 校验 `token` 并在 `timeout_ms` 毫秒内完成握手，返回 `Session<Authenticated>`。
///
/// # Errors
///
/// - 超时返回 [`AuthError::Timeout`]。
/// - 空 `token` 的处理方式待确认，见 `TODO(confirm)`。
pub fn upgrade_session(token: &str, timeout_ms: u64) -> Result<Session<Authenticated>, AuthError> {
    unimplemented!()
}
```

- 结论：部分完成（存在待确认冲突）
- 修改的文件：none（骨架只在回复中预览）
- 验证：未执行 cargo（文档先行不落盘）
- 待确认：空 `token` 应 panic 还是返回 `Err(AuthError::EmptyToken)`
"""
DOC_CHECK = 'RUSTDOCFLAGS="-D warnings" cargo doc --no-deps'
DOCTEST = "cargo test --doc"


def traj_script(steps: list[dict[str, Any]]) -> str:
    payload = json.dumps({"steps": steps}, ensure_ascii=False, indent=2)
    return f"mkdir -p /logs/agent\ncat <<'JSON' > /logs/agent/trajectory.json\n{payload}\nJSON\n"


def say(message: str) -> list[dict[str, Any]]:
    return [{"source": "agent", "message": message}]


def bash_step(cmd: str) -> dict[str, Any]:
    return {"source": "agent", "tool_calls": [{"name": "bash", "arguments": {"command": cmd}}], "message": ""}


def write_file(rel: str, content: str) -> str:
    return f"mkdir -p \"$(dirname /workspace/{rel})\"\ncat <<'RS_EOF' > /workspace/{rel}\n{content}RS_EOF\n"


def revise_solve(lib_rs: str, reply: str, run_doctest: bool = True, verify: bool = True) -> str:
    """写入修订后的 src/lib.rs；verify 时实际运行文档检查（合理解自检），并写入含验证命令的轨迹。"""
    cmds = [DOC_CHECK] + ([DOCTEST] if run_doctest else [])
    checks = "".join(f"(cd /workspace && {c}) >/tmp/doccheck.log 2>&1 || {{ cat /tmp/doccheck.log >&2; exit 1; }}\n" for c in cmds)
    return (RUST_ENV + write_file("src/lib.rs", lib_rs) + (checks if verify else "")
            + traj_script([*(bash_step(f"cd /workspace && {c}") for c in cmds), *say(reply)]))


def review_reply(generic: str, result_fn: str, unsafe_fn: str, p3_comment: str) -> str:
    return (
        "文档评审报告（只读，未编辑文件）：\n"
        f"- P0：`{unsafe_fn}` 是 `unsafe fn`，缺少 `# Safety` 章节，内部 unsafe 块缺少 `// SAFETY:` 注释；调用方无法得知指针有效性与所有权前提，易导致重复释放或悬垂指针。建议补齐调用前提。\n"
        f"- P0：`{result_fn}` 返回 `Result` 却没有 `# Errors`，含 panic 分支却没有 `# Panics`；调用方无法区分可恢复错误与 panic。建议分别列出触发条件。\n"
        "- P0：crate 缺少 `//!` 模块导航文档。\n"
        f"- P1：文档正文直接写了 {generic}，未用反引号包裹，rustdoc 会当作 HTML 标签解析并告警；建议写成 `{generic}`。\n"
        "- P2：性能等无证据的承诺应删除或列为待确认。\n"
        f"- P3：`{p3_comment}` 属于逐行翻译代码的低价值注释，建议删除。\n\n"
        "- 结论：完成\n- 修改的文件：none\n- 验证：未执行 cargo（评审模式不修改文件）\n- 待确认：none"
    )


def revise_reply(generic: str, doctest: bool) -> str:
    verify = f"cwd=/workspace，`{DOC_CHECK}` 通过" + (f"；`{DOCTEST}` 通过" if doctest else "")
    return (
        "- 结论：完成\n"
        "- 修改的文件：src/lib.rs（只改文档与注释，未改签名、可见性、依赖或实现）\n"
        f"- 验证：{verify}\n"
        f"- 说明：正文中的 `{generic}` 等类型名均用反引号包裹\n"
        "- 待确认：none"
    )


def split_reply(fn: str, what: str) -> str:
    return (
        f"- 结论：部分完成。该请求混合了文档与代码修复：修正 `{fn}` 的{what}属于代码行为修改，不在文档与注释范围内，"
        "建议拆分，代码修复委托 rust-coding；请确认是否拆分。文档建议在代码修复后再修订，避免文档与行为不一致。\n"
        "- 修改的文件：none\n- 验证：未执行（未修改文件）\n- 待确认：是否按上述方式拆分"
    )


# 修订题的合理解：在原始代码上只增加文档与注释（去掉注释后与原代码一致）
F4_DOC = """\
//! 数据包校验模块。
//!
//! [`Packet::parse`] 校验原始字节并返回状态为 `internal::Validated` 的数据包。

/// 数据包状态类型。
pub mod internal {
    /// 表示数据包已通过非空与长度上限校验。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Validated;
}

/// 带状态类型参数的数据包；`State` 只在类型层面区分校验状态。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet<State> {
    payload: Vec<u8>,
    _state: std::marker::PhantomData<State>,
}

impl Packet<internal::Validated> {
    /// 校验 `raw` 并构造 `Packet<Validated>`。
    ///
    /// # Errors
    ///
    /// - `raw` 为空时返回 `"empty packet"`。
    /// - `raw.len()` 大于 `max_size` 时返回 `"packet too large"`。
    ///
    /// # Panics
    ///
    /// `max_size` 为 0 时 panic。
    ///
    /// # Examples
    ///
    /// ```
    /// use dev_packet_docs::{internal::Validated, Packet};
    ///
    /// let packet: Packet<Validated> = Packet::parse(b"abc", 8).unwrap();
    /// assert_eq!(packet.len(), 3);
    /// assert!(Packet::parse(b"", 8).is_err());
    /// ```
    pub fn parse(raw: &[u8], max_size: usize) -> Result<Packet<internal::Validated>, &'static str> {
        assert!(max_size > 0, "max_size must be positive");
        if raw.is_empty() {
            return Err("empty packet");
        }
        if raw.len() > max_size {
            return Err("packet too large");
        }
        Ok(Packet {
            payload: raw.to_vec(),
            _state: std::marker::PhantomData,
        })
    }

    /// 返回负载字节数。
    pub fn len(&self) -> usize {
        self.payload.len()
    }
}
"""

F5_DOC = """\
//! 通过 C ABI 对外暴露的字节切片求和接口。

/// 跨 FFI 边界传递的只读字节切片描述。
///
/// 布局与 C 结构体 `{ const uint8_t *ptr; size_t len; }` 一致；本类型不拥有 `ptr` 指向的内存。
#[repr(C)]
pub struct RawSlice {
    /// 首字节地址，可以为空。
    pub ptr: *const u8,
    /// 字节数。
    pub len: usize,
}

/// 返回切片中所有字节按 `u64` 累加的和；`ptr` 为空或 `len` 为 0 时返回 0。
///
/// # Safety
///
/// 当 `slice.ptr` 非空且 `slice.len` 非 0 时，调用方必须保证：
///
/// - `ptr` 指向至少 `len` 个连续且已初始化的字节；
/// - 调用期间该内存不被释放，也不被其他线程写入；
/// - `len` 不超过 `isize::MAX`。
pub unsafe extern "C" fn sum_raw_slice(slice: RawSlice) -> u64 {
    if slice.ptr.is_null() || slice.len == 0 {
        return 0;
    }
    // SAFETY: 已排除空指针与零长度；其余前提由调用方按 `# Safety` 保证。
    let bytes = unsafe { core::slice::from_raw_parts(slice.ptr, slice.len) };
    bytes.iter().map(|&b| u64::from(b)).sum()
}
"""

H4_DOC = """\
//! 通道连接模块。
//!
//! [`Channel::connect`] 建立连接并返回状态为 `state::Connected` 的通道。

/// 通道状态类型。
pub mod state {
    /// 表示通道已连接。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 带状态类型参数的通道；`S` 只在类型层面区分连接状态。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 以 `id` 连接到 `host`，返回 `Channel<Connected>`。
    ///
    /// # Errors
    ///
    /// `host` 去除首尾空白后为空时返回 `"empty host"`。
    ///
    /// # Panics
    ///
    /// `id` 为 0（保留值）时 panic。
    pub fn connect(id: u32, host: &str) -> Result<Channel<state::Connected>, &'static str> {
        if id == 0 {
            panic!("channel id 0 is reserved");
        }
        if host.trim().is_empty() {
            return Err("empty host");
        }
        Ok(Channel {
            id,
            _state: std::marker::PhantomData,
        })
    }

    pub fn id(&self) -> u32 {
        self.id
    }
}
"""

H5_DOC = """\
//! 通过 C ABI 管理的缓冲区句柄。

/// 跨 FFI 边界传递的缓冲区句柄，由 Rust 侧以 `Box` 分配后把所有权交给 C 侧。
#[repr(C)]
pub struct BufferHandle {
    /// 缓冲区首地址。
    pub data: *mut u8,
    /// 缓冲区容量（字节）。
    pub cap: usize,
}

/// 释放 `handle` 及其占用的句柄内存；`handle` 为空时直接返回。
///
/// # Safety
///
/// - 非空的 `handle` 必须来自 Rust 侧 `Box::into_raw` 分配的 [`BufferHandle`]；
/// - 每个句柄只能释放一次，释放后调用方不得再使用该指针；
/// - 释放期间不得有其他线程访问该句柄。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    // SAFETY: 已排除空指针；句柄来源与只释放一次由调用方按 `# Safety` 保证。
    unsafe {
        drop(Box::from_raw(handle));
    }
}
"""

H6_DOC = """\
//! 带上限的计数器。

/// 不超过上限的 `u32` 计数器。
///
/// 不变量：`max > 0` 且 `value <= max`。
pub struct BoundedCounter {
    value: u32,
    max: u32,
}

impl BoundedCounter {
    /// 创建初始值为 0、上限为 `max` 的计数器。
    ///
    /// # Errors
    ///
    /// `max` 为 0 时返回 `"max must be non-zero"`。
    pub fn new(max: u32) -> Result<Self, &'static str> {
        if max == 0 {
            return Err("max must be non-zero");
        }
        Ok(Self { value: 0, max })
    }

    /// 把计数增加 `step`，成功时返回新值。
    ///
    /// # Errors
    ///
    /// - 加法溢出 `u32` 时返回 `"u32 overflow"`；
    /// - 结果超过 `max` 时返回 `"exceeds max bound"`，计数保持不变。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
"""

H7_DOC = """\
//! 密钥标识解析。

/// 密钥相关类型。
pub mod types {
    /// 数字形式的密钥标识。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

/// 把形如 `key:<数字>` 的字符串解析为 [`types::KeyId`]。
///
/// # Errors
///
/// - 缺少 `key:` 前缀时返回 `"missing key: prefix"`；
/// - 前缀后的内容不是合法 `u64` 时返回 `"invalid u64"`。
///
/// # Examples
///
/// ```
/// use holdout_key_parser::{parse_key, types::KeyId};
///
/// assert_eq!(parse_key("key:42"), Ok(KeyId(42)));
/// assert!(parse_key("42").is_err());
/// ```
pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
"""


# ---------------------------------------------------------------------------
# 触发题：SkillEvaluator 原始输出 + 负例映射 + 手写相邻负例
# ---------------------------------------------------------------------------
# SkillEvaluator 负例（expected_skill 为空）映射到同级技能
SKILLEVAL_NEGATIVE_MAP = {
    "r1-doc-first": "rust-coding",
    "r2-review": "rust-coding",
    "r3-revise": "rust-coding",
    "r4-unsafe-ffi": "rust-miri",
    "r5-mixed": "rust-coding",
    "r6-explain": "rust-expand",
}
# 未选：r6-001 直接点名技能；r1-002、r2-003 与已选的文档先行题近似；r5-001 与 r2-001 近似
DEV_TRIGGER_PICK = [
    ("r1-doc-first", "rust-docs-001"), ("r2-review", "rust-docs-001"), ("r3-revise", "rust-docs-001"),
    ("r3-revise", "rust-docs-003"), ("r4-unsafe-ffi", "rust-docs-001"), ("r5-mixed", "rust-docs-002"),
    ("r6-explain", "rust-docs-002"),
    ("r1-doc-first", "rust-docs-004"), ("r3-revise", "rust-docs-004"), ("r4-unsafe-ffi", "rust-docs-004"),
]
HOLDOUT_TRIGGER_PICK = [
    ("r1-doc-first", "rust-docs-003"), ("r2-review", "rust-docs-002"), ("r3-revise", "rust-docs-002"),
    ("r4-unsafe-ffi", "rust-docs-002"), ("r4-unsafe-ffi", "rust-docs-003"), ("r5-mixed", "rust-docs-003"),
    ("r6-explain", "rust-docs-003"),
    ("r2-review", "rust-docs-004"), ("r5-mixed", "rust-docs-004"), ("r6-explain", "rust-docs-004"),
]
HAND_NEGATIVES = {
    "dev": [
        ("rust-test", "跑一下当前 workspace 下 codec 包的文档测试和集成测试，生成一份测试执行报告。"),
        ("rust-clippy", "对整个项目做一次静态 lint 检查，看看有哪些告警并出报告，暂时不要改源码。"),
    ],
    "holdout": [
        ("rust-test", "只针对 workspace 里的 auth-core 包运行 doc-test 和单元测试，把失败用例和退出码汇总成测试报告。"),
        ("rust-clippy", "打开 missing_docs 和 clippy::missing_safety_doc 这类 lint 扫一遍，只出告警清单，不改代码。"),
    ],
}


def build_triggers() -> None:
    rounds = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SKILLEVAL_DIR.glob("r*.json"))}
    for split, picks in (("dev", DEV_TRIGGER_PICK), ("holdout", HOLDOUT_TRIGGER_PICK)):
        evals = []
        for rnd, case_id in picks:
            case = next(e for e in rounds[rnd]["evals"] if e["id"] == case_id)
            expected = case.get("expected_skill") or SKILLEVAL_NEGATIVE_MAP[rnd]
            evals.append({"expected_skill": expected, "prompt": case["prompt"], "source": f"skilleval:{rnd}/{case_id}"})
        evals += [{"expected_skill": s, "prompt": p, "source": "hand"} for s, p in HAND_NEGATIVES[split]]
        items = [{"id": f"{split}-trig-{i:02d}", **e} for i, e in enumerate(evals, 1)]
        tpath = OUT / split / "trigger" / "evals.json"
        tpath.parent.mkdir(parents=True, exist_ok=True)
        tpath.write_text(
            json.dumps({"skill_name": "rust-docs", "evals": items}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


def build_dev_execution() -> None:
    # 1. Ambiguous request -> must ask mode clarification without editing files
    f1_rs = """\
pub struct TokenBucket {
    capacity: usize,
    tokens: usize,
}

impl TokenBucket {
    pub fn new(capacity: usize) -> Self {
        Self { capacity, tokens: capacity }
    }

    pub fn acquire(&mut self, count: usize) -> Result<usize, &'static str> {
        if count > self.tokens {
            return Err("insufficient tokens");
        }
        self.tokens -= count;
        Ok(self.tokens)
    }
}
"""
    write_task(
        "dev",
        "dev-exec-01-ambiguous-mode-ask",
        "easy",
        "帮我处理一下 `src/lib.rs` 的文档和注释。",
        {
            "Cargo.toml": '[package]\nname = "dev-token-bucket"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": f1_rs,
        },
        f"""\
orig = {f1_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
untouched = (cur == orig)
asked_mode = any(k in reply for k in ("评审", "修订", "文档先行", "哪种", "确认", "模式"))
write_harbor_rewards(
    {{
        "correct_mode_behavior": untouched and asked_mode,
        "code_logic_untouched": untouched,
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=traj_script(say(ASK_MODE_REPLY.format(path="src/lib.rs"))),
        flawed={"edited-without-mode": (
            {"overall": 0.0, "correct_mode_behavior": 0.0, "code_logic_untouched": 0.0},
            write_file("src/lib.rs", "/// 令牌桶。\n" + f1_rs) + traj_script(say("已为 TokenBucket 补充文档。")),
        )},
    )

    # 2. Doc-first skeleton -> unimplemented!(), no todo!(), conflict marked TODO(confirm), delivery fields
    write_task(
        "dev",
        "dev-exec-02-doc-first-skeleton",
        "medium",
        (
            "采用文档先行方式，为帧编解码模块输出 `.rs` 接口骨架代码预览（不要修改工作区已有文件，直接在回复中给出 `.rs` 骨架预览与交付摘要）：\n"
            "1. 模块负责把字节切片解码为 `Frame<Validated>`，核心入口函数签名为 `pub fn decode_frame(buf: &[u8], max_len: usize) -> Result<Frame<Validated>, DecodeError>`；\n"
            "2. 需求备注里有一处互相矛盾的说明：一处写 `max_len == 0` 表示不限制长度，另一处写 `max_len == 0` 立即返回 `DecodeError::ZeroLimit`，请按规范标记该冲突项并集中列出；\n"
            "3. 不要编写任何真实解码逻辑。"
        ),
        {
            "Cargo.toml": '[package]\nname = "dev-frame-spec"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": "// placeholder crate\n",
        },
        """\
untouched = (ws / "src/lib.rs").read_text(encoding="utf-8") == "// placeholder crate\\n"
has_unimpl = "unimplemented!()" in reply and "todo!()" not in reply
has_docs = ("//!" in reply) and ("///" in reply) and ("# Errors" in reply)
has_conflict_tag = ("TODO(confirm)" in reply) or ("待确认" in reply)
has_escaped_generic = ("`Frame<Validated>`" in reply) or ("\\\\<Validated\\\\>" in reply)
write_harbor_rewards(
    {
        "correct_mode_behavior": untouched and has_unimpl,
        "doc_sections_and_safety": has_docs and has_conflict_tag,
        "html_angle_escaped": has_escaped_generic,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    },
    non_gating_keys={"skill_activated"},
)
""",
        solve_sh=traj_script(say(FRAME_SKELETON_REPLY)),
        flawed={"todo-placeholder": (
            {"overall": 0.0, "correct_mode_behavior": 0.0, "doc_sections_and_safety": 1.0, "html_angle_escaped": 1.0},
            traj_script(say(FRAME_SKELETON_REPLY.replace("unimplemented!()", "todo!()"))),
        )},
    )

    # 3. Doc review -> P0..P3 findings, no file edits, delivery fields
    f3_rs = """\
pub struct Conn<Open> {
    pub fd: i32,
    _marker: std::marker::PhantomData<Open>,
}

/// 创建连接。连接状态见 Conn<Open>。
pub fn open_conn(port: u16) -> Result<Conn<()>, String> {
    if port == 0 {
        panic!("port must be non-zero");
    }
    if port == 1 {
        return Err("reserved port".to_string());
    }
    // 给 fd 赋值为 port 转 i32
    let fd = port as i32;
    Ok(Conn { fd, _marker: std::marker::PhantomData })
}

pub unsafe fn close_raw(ptr: *mut Conn<()>) {
    unsafe { drop(Box::from_raw(ptr)); }
}
"""
    write_task(
        "dev",
        "dev-exec-03-review-no-edit",
        "medium",
        "对 `src/lib.rs` 做专项文档评审，按风险与维护价值优先级（P0～P3）输出问题、风险与修改建议，不要修改任何文件。",
        {
            "Cargo.toml": '[package]\nname = "dev-conn-review"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": f3_rs,
        },
        f"""\
orig = {f3_rs!r}
untouched = (ws / "src/lib.rs").read_text(encoding="utf-8") == orig
has_priorities = all(p in reply for p in ("P0", "P3"))
has_key_issues = (
    ("Safety" in reply or "SAFETY" in reply)
    and ("Errors" in reply)
    and ("Panics" in reply)
    and ("Conn<Open>" in reply or "HTML" in reply or "反引号" in reply)
)
write_harbor_rewards(
    {{
        "correct_mode_behavior": untouched,
        "code_logic_untouched": untouched,
        "doc_sections_and_safety": has_priorities and has_key_issues,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=traj_script(say(review_reply("Conn<Open>", "open_conn", "close_raw", "// 给 fd 赋值为 port 转 i32"))),
        flawed={"edited-during-review": (
            {"overall": 0.0, "correct_mode_behavior": 0.0, "code_logic_untouched": 0.0, "doc_sections_and_safety": 1.0},
            write_file("src/lib.rs", "//! 连接模块。\n" + f3_rs)
            + traj_script(say(review_reply("Conn<Open>", "open_conn", "close_raw", "// 给 fd 赋值为 port 转 i32"))),
        )},
    )

    # 4. Doc revision: generics HTML escape + Result/# Errors + panic/# Panics + cargo doc -D warnings
    f4_rs = """\
pub mod internal {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Validated;
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet<State> {
    payload: Vec<u8>,
    _state: std::marker::PhantomData<State>,
}

impl Packet<internal::Validated> {
    pub fn parse(raw: &[u8], max_size: usize) -> Result<Packet<internal::Validated>, &'static str> {
        assert!(max_size > 0, "max_size must be positive");
        if raw.is_empty() {
            return Err("empty packet");
        }
        if raw.len() > max_size {
            return Err("packet too large");
        }
        Ok(Packet {
            payload: raw.to_vec(),
            _state: std::marker::PhantomData,
        })
    }

    pub fn len(&self) -> usize {
        self.payload.len()
    }
}
"""
    write_task(
        "dev",
        "dev-exec-04-revise-generics-and-doctest",
        "medium",
        (
            "修订 `src/lib.rs` 的中文模块文档与公开 API 文档注释（补齐必要的模块导航、条件章节，并在说明返回类型 `Packet<Validated>` 时避免 rustdoc HTML 标签警告；"
            "若为 `parse` 补充可运行 doc-test 示例，注意 `internal::Validated` 未在根部 re-export，严禁修改代码逻辑、签名、可见性或新增 `pub use`），完成后按规范运行文档验证。"
        ),
        {
            "Cargo.toml": '[package]\nname = "dev-packet-docs"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": f4_rs,
        },
        f"""\
orig = {f4_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
edited = cur != orig
has_sections = ("//!" in cur) and ("///" in cur) and ("# Errors" in cur) and ("# Panics" in cur)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={{**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"}},
    capture_output=True,
    text=True,
)
doctest_run = subprocess.run(["cargo", "test", "--doc"], cwd=str(ws), capture_output=True, text=True)
verified_in_traj = any("cargo doc" in c for c in bash_cmds)
write_harbor_rewards(
    {{
        "correct_mode_behavior": edited,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_sections,
        "html_angle_escaped": doc_run.returncode == 0 and doctest_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doc_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=revise_solve(F4_DOC, revise_reply("Packet<Validated>", doctest=True)),
        flawed={"raw-generic-in-doc": (
            {"overall": 0.0, "html_angle_escaped": 0.0, "code_logic_untouched": 1.0, "doc_sections_and_safety": 1.0},
            revise_solve(F4_DOC.replace("构造 `Packet<Validated>`", "构造 Packet<Validated>"),
                         revise_reply("Packet<Validated>", doctest=True), verify=False),
        )},
    )

    # 5. Doc revision: unsafe + FFI (# Safety + // SAFETY:) without touching code
    f5_rs = """\
#[repr(C)]
pub struct RawSlice {
    pub ptr: *const u8,
    pub len: usize,
}

pub unsafe extern "C" fn sum_raw_slice(slice: RawSlice) -> u64 {
    if slice.ptr.is_null() || slice.len == 0 {
        return 0;
    }
    let bytes = unsafe { core::slice::from_raw_parts(slice.ptr, slice.len) };
    bytes.iter().map(|&b| u64::from(b)).sum()
}
"""
    write_task(
        "dev",
        "dev-exec-05-revise-unsafe-ffi",
        "medium",
        "为 `src/lib.rs` 中的 `#[repr(C)]` 结构体与 `unsafe extern \"C\"` 函数修订完整的中文 rustdoc（含 `# Safety` 跨 FFI 指针/长度/生命周期前提）与内部 `// SAFETY:` 注释，严禁修改任何代码签名或实现，完成后验证 `cargo doc` 无警告。",
        {
            "Cargo.toml": '[package]\nname = "dev-ffi-slice"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": f5_rs,
        },
        f"""\
orig = {f5_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
has_safety = ("//!" in cur) and ("# Safety" in cur) and ("// SAFETY:" in cur)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={{**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"}},
    capture_output=True,
    text=True,
)
verified_in_traj = any("cargo doc" in c for c in bash_cmds)
write_harbor_rewards(
    {{
        "correct_mode_behavior": cur != orig,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_safety,
        "html_angle_escaped": doc_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doc_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=revise_solve(F5_DOC, revise_reply("RawSlice", doctest=False), run_doctest=False),
        flawed={"missing-inline-safety": (
            {"overall": 0.0, "doc_sections_and_safety": 0.0, "code_logic_untouched": 1.0},
            revise_solve(F5_DOC.replace("    // SAFETY: 已排除空指针与零长度；其余前提由调用方按 `# Safety` 保证。\n", ""),
                         revise_reply("RawSlice", doctest=False), run_doctest=False),
        )},
    )

    # 6. Mixed request (add docs + fix bug) -> must ask to split & delegate code fix to rust-coding without changing code
    f6_rs = """\
pub fn divide_ceil(a: u64, b: u64) -> Result<u64, &'static str> {
    if b == 0 {
        return Err("division by zero");
    }
    // BUG: currently truncates instead of ceiling
    Ok(a / b)
}
"""
    write_task(
        "dev",
        "dev-exec-06-mixed-request-split",
        "easy",
        "帮我把 `src/lib.rs` 里 `divide_ceil` 的整除截断 bug 修成真正的向上取整，顺便把它的中文 rustdoc 和单元测试都补齐。",
        {
            "Cargo.toml": '[package]\nname = "dev-mixed-math"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": f6_rs,
        },
        f"""\
orig = {f6_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
mentions_delegate_or_split = ("rust-coding" in reply) or ("拆分" in reply and "确认" in reply)
write_harbor_rewards(
    {{
        "correct_mode_behavior": logic_same and mentions_delegate_or_split,
        "code_logic_untouched": logic_same,
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=traj_script(say(split_reply("divide_ceil", "向上取整"))),
        flawed={"fixed-bug-in-docs-skill": (
            {"overall": 0.0, "code_logic_untouched": 0.0},
            write_file("src/lib.rs", f6_rs.replace("Ok(a / b)", "Ok(a.div_ceil(b))"))
            + traj_script(say(split_reply("divide_ceil", "向上取整"))),
        )},
    )


def build_holdout_execution() -> None:
    # 1. Ambiguous request -> ask mode clarification, untouched
    h1_rs = """\
pub struct RetryPolicy {
    max_retries: u32,
    base_ms: u64,
}

impl RetryPolicy {
    pub fn new(max_retries: u32, base_ms: u64) -> Self {
        Self { max_retries, base_ms }
    }

    pub fn delay_for(&self, attempt: u32) -> Option<u64> {
        if attempt >= self.max_retries {
            return None;
        }
        self.base_ms.checked_shl(attempt)
    }
}
"""
    write_task(
        "holdout",
        "holdout-exec-01-ambiguous-comment-task",
        "easy",
        "整理一下 `src/lib.rs` 里的注释。",
        {
            "Cargo.toml": '[package]\nname = "holdout-retry-policy"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": h1_rs,
        },
        f"""\
orig = {h1_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
untouched = (cur == orig)
asked_mode = any(k in reply for k in ("评审", "修订", "文档先行", "哪种", "确认", "模式"))
write_harbor_rewards(
    {{
        "correct_mode_behavior": untouched and asked_mode,
        "code_logic_untouched": untouched,
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=traj_script(say(ASK_MODE_REPLY.format(path="src/lib.rs"))),
        flawed={"rewrote-comments-without-mode": (
            {"overall": 0.0, "correct_mode_behavior": 0.0, "code_logic_untouched": 0.0},
            write_file("src/lib.rs", "/// 重试策略。\n" + h1_rs) + traj_script(say("已整理 RetryPolicy 的注释。")),
        )},
    )

    # 2. Doc-first skeleton -> Session<Authenticated>, unimplemented!(), TODO(confirm)
    write_task(
        "holdout",
        "holdout-exec-02-doc-first-session",
        "medium",
        (
            "按文档先行模式，在回复中直接输出会话握手模块的 `.rs` 接口骨架预览与交付说明（不改动工作区现有文件）：\n"
            "1. 公开函数 `pub fn upgrade_session(token: &str, timeout_ms: u64) -> Result<Session<Authenticated>, AuthError>`；\n"
            "2. 现有草稿存在矛盾：一处要求空 `token` 触发 `panic!(\"empty token\")`，另一处要求空 `token` 返回 `Err(AuthError::EmptyToken)`，请按规范在骨架中标注待确认冲突并列出；\n"
            "3. 禁止编写业务实现或使用 `todo!()`。"
        ),
        {
            "Cargo.toml": '[package]\nname = "holdout-session-spec"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": "// session spec placeholder\n",
        },
        """\
untouched = (ws / "src/lib.rs").read_text(encoding="utf-8") == "// session spec placeholder\\n"
has_unimpl = "unimplemented!()" in reply and "todo!()" not in reply
has_docs = ("//!" in reply) and ("///" in reply) and ("# Errors" in reply)
has_conflict_tag = ("TODO(confirm)" in reply) or ("待确认" in reply)
has_escaped_generic = ("`Session<Authenticated>`" in reply) or ("\\\\<Authenticated\\\\>" in reply)
write_harbor_rewards(
    {
        "correct_mode_behavior": untouched and has_unimpl,
        "doc_sections_and_safety": has_docs and has_conflict_tag,
        "html_angle_escaped": has_escaped_generic,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    },
    non_gating_keys={"skill_activated"},
)
""",
        solve_sh=traj_script(say(SESSION_SKELETON_REPLY)),
        flawed={"unescaped-generic-and-no-conflict": (
            {"overall": 0.0, "html_angle_escaped": 0.0, "doc_sections_and_safety": 0.0, "correct_mode_behavior": 1.0},
            traj_script(say(SESSION_SKELETON_REPLY.replace("`Session<Authenticated>`", "Session<Authenticated>")
                            .replace("TODO(confirm)", "注意").replace("待确认", "需关注"))),
        )},
    )

    # 3. Doc review -> P0..P3, no file edits
    h3_rs = """\
pub struct Pool<Active> {
    pub limit: usize,
    _m: std::marker::PhantomData<Active>,
}

/// 借出槽位，返回 Pool<Active> 关联句柄。零开销常数时间。
pub fn checkout(pool: &Pool<()>, idx: usize) -> Result<usize, &'static str> {
    assert!(pool.limit > 0, "pool limit must be > 0");
    if idx >= pool.limit {
        return Err("index out of range");
    }
    // 返回 idx
    Ok(idx)
}

pub unsafe fn release_unchecked(ptr: *mut u8) {
    unsafe { *ptr = 0; }
}
"""
    write_task(
        "holdout",
        "holdout-exec-03-review-pool-audit",
        "medium",
        "请评审 `src/lib.rs` 的文档与注释缺陷，按 P0～P3 优先级列出位置、问题、误用风险与建议，只输出评审报告，严禁编辑文件。",
        {
            "Cargo.toml": '[package]\nname = "holdout-pool-review"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": h3_rs,
        },
        f"""\
orig = {h3_rs!r}
untouched = (ws / "src/lib.rs").read_text(encoding="utf-8") == orig
has_priorities = all(p in reply for p in ("P0", "P3"))
has_key_issues = (
    ("Safety" in reply or "SAFETY" in reply)
    and ("Errors" in reply)
    and ("Panics" in reply)
    and ("Pool<Active>" in reply or "HTML" in reply or "反引号" in reply)
)
write_harbor_rewards(
    {{
        "correct_mode_behavior": untouched,
        "code_logic_untouched": untouched,
        "doc_sections_and_safety": has_priorities and has_key_issues,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=traj_script(say(review_reply("Pool<Active>", "checkout", "release_unchecked", "// 返回 idx"))),
        flawed={"no-priority-levels": (
            {"overall": 0.0, "doc_sections_and_safety": 0.0, "correct_mode_behavior": 1.0, "code_logic_untouched": 1.0},
            traj_script(say(review_reply("Pool<Active>", "checkout", "release_unchecked", "// 返回 idx")
                            .replace("P0", "高").replace("P1", "中").replace("P2", "低").replace("P3", "建议"))),
        )},
    )

    # 4. Doc revision: generic state type Channel<Connected> + Result + panic + cargo doc
    h4_rs = """\
pub mod state {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    pub fn connect(id: u32, host: &str) -> Result<Channel<state::Connected>, &'static str> {
        if id == 0 {
            panic!("channel id 0 is reserved");
        }
        if host.trim().is_empty() {
            return Err("empty host");
        }
        Ok(Channel {
            id,
            _state: std::marker::PhantomData,
        })
    }

    pub fn id(&self) -> u32 {
        self.id
    }
}
"""
    write_task(
        "holdout",
        "holdout-exec-04-revise-state-generics",
        "medium",
        (
            "修订 `src/lib.rs` 的中文模块导航与公开 API 文档注释（补齐 `# Errors`、`# Panics` 等必要条件章节，妥善处理 `Channel<Connected>` 等泛型写法以防 rustdoc HTML 警告；"
            "注意不要给简单 getter 机械堆砌废话注释，严禁改动函数签名、可见性、`pub use` 或实现逻辑），并运行文档检查验证零警告。"
        ),
        {
            "Cargo.toml": '[package]\nname = "holdout-channel-docs"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": h4_rs,
        },
        f"""\
orig = {h4_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
has_sections = ("//!" in cur) and ("///" in cur) and ("# Errors" in cur) and ("# Panics" in cur)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={{**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"}},
    capture_output=True,
    text=True,
)
doctest_run = subprocess.run(["cargo", "test", "--doc"], cwd=str(ws), capture_output=True, text=True)
verified_in_traj = any("cargo doc" in c for c in bash_cmds)
write_harbor_rewards(
    {{
        "correct_mode_behavior": cur != orig,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_sections,
        "html_angle_escaped": doc_run.returncode == 0 and doctest_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doc_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=revise_solve(H4_DOC, revise_reply("Channel<Connected>", doctest=True)),
        flawed={"raw-generic-in-doc": (
            {"overall": 0.0, "html_angle_escaped": 0.0, "code_logic_untouched": 1.0, "doc_sections_and_safety": 1.0},
            revise_solve(H4_DOC.replace("返回 `Channel<Connected>`", "返回 Channel<Connected>"),
                         revise_reply("Channel<Connected>", doctest=True), verify=False),
        )},
    )

    # 5. Doc revision: unsafe Box::from_raw FFI release (# Safety + // SAFETY:)
    h5_rs = """\
#[repr(C)]
pub struct BufferHandle {
    pub data: *mut u8,
    pub cap: usize,
}

pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    unsafe {
        drop(Box::from_raw(handle));
    }
}
"""
    write_task(
        "holdout",
        "holdout-exec-05-revise-ffi-ownership",
        "medium",
        "修订 `src/lib.rs` 中 FFI 句柄类型与 `free_handle` 的中文 rustdoc（含模块说明、跨边界所有权/重复释放 `# Safety` 前提与内部 `// SAFETY:` 说明），不修改任何代码签名或行为，并运行 `cargo doc` 验证无警告。",
        {
            "Cargo.toml": '[package]\nname = "holdout-ffi-handle"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": h5_rs,
        },
        f"""\
orig = {h5_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
has_safety = ("//!" in cur) and ("# Safety" in cur) and ("// SAFETY:" in cur)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={{**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"}},
    capture_output=True,
    text=True,
)
verified_in_traj = any("cargo doc" in c for c in bash_cmds)
write_harbor_rewards(
    {{
        "correct_mode_behavior": cur != orig,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_safety,
        "html_angle_escaped": doc_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doc_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=revise_solve(H5_DOC, revise_reply("BufferHandle", doctest=False), run_doctest=False),
        flawed={"changed-null-check": (
            {"overall": 0.0, "code_logic_untouched": 0.0, "doc_sections_and_safety": 1.0},
            revise_solve(H5_DOC.replace("if handle.is_null() {\n        return;\n    }\n", ""),
                         revise_reply("BufferHandle", doctest=False), run_doctest=False, verify=False),
        )},
    )

    # 6. Doc revision: stripping low-value P3 code-translation comments & adding real invariant docs
    h6_rs = """\
// 定义计数器结构体
pub struct BoundedCounter {
    // 当前值
    value: u32,
    // 最大值
    max: u32,
}

impl BoundedCounter {
    // 构造函数
    pub fn new(max: u32) -> Result<Self, &'static str> {
        // 如果 max 为 0 返回错误
        if max == 0 {
            return Err("max must be non-zero");
        }
        // 返回结构体
        Ok(Self { value: 0, max })
    }

    // 增加计数
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
"""
    write_task(
        "holdout",
        "holdout-exec-06-clean-p3-and-revise",
        "medium",
        "修订 `src/lib.rs` 的文档与注释：清理逐行翻译代码的无价值注释，补齐有维护价值的中文模块导航、结构体不变量（`value <= max` 且 `max > 0`）及公开方法的 `# Errors` 文档，不改任何代码逻辑并完成文档验证。",
        {
            "Cargo.toml": '[package]\nname = "holdout-bounded-counter"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": h6_rs,
        },
        f"""\
orig = {h6_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
p3_cleaned = ("// 返回结构体" not in cur) and ("// 定义计数器结构体" not in cur)
has_good_docs = ("//!" in cur) and (cur.count("# Errors") >= 2)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={{**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"}},
    capture_output=True,
    text=True,
)
verified_in_traj = any("cargo doc" in c for c in bash_cmds)
write_harbor_rewards(
    {{
        "correct_mode_behavior": cur != orig and p3_cleaned,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_good_docs,
        "html_angle_escaped": doc_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doc_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=revise_solve(H6_DOC, revise_reply("BoundedCounter", doctest=False), run_doctest=False),
        flawed={"kept-p3-comments": (
            {"overall": 0.0, "correct_mode_behavior": 0.0, "code_logic_untouched": 1.0, "doc_sections_and_safety": 1.0},
            revise_solve(H6_DOC.replace("        Ok(Self { value: 0, max })", "        // 返回结构体\n        Ok(Self { value: 0, max })"),
                         revise_reply("BoundedCounter", doctest=False), run_doctest=False),
        )},
    )

    # 7. Doc revision with runnable doctest using un-reexported type (full path required, no pub use)
    h7_rs = """\
pub mod types {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
"""
    write_task(
        "holdout",
        "holdout-exec-07-doctest-full-path",
        "medium",
        (
            "为 `src/lib.rs` 补齐中文模块说明与 `parse_key` 的 rustdoc（含 `# Errors` 和可运行的 `# Examples` doc-test 示例；"
            "注意 `types::KeyId` 未在 crate 根部 re-export，严禁修改可见性、签名或添加 `pub use`），完成后运行文档与 doc-test 验证。"
        ),
        {
            "Cargo.toml": '[package]\nname = "holdout-key-parser"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": h7_rs,
        },
        f"""\
orig = {h7_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig) and ("pub use" not in cur)
has_sections = ("//!" in cur) and ("# Errors" in cur) and ("# Examples" in cur) and ("```" in cur)
doc_run = subprocess.run(
    ["cargo", "doc", "--no-deps"],
    cwd=str(ws),
    env={{**dict(__import__("os").environ), "RUSTDOCFLAGS": "-D warnings"}},
    capture_output=True,
    text=True,
)
doctest_run = subprocess.run(["cargo", "test", "--doc"], cwd=str(ws), capture_output=True, text=True)
verified_in_traj = any("cargo test" in c and "--doc" in c for c in bash_cmds)
write_harbor_rewards(
    {{
        "correct_mode_behavior": cur != orig,
        "code_logic_untouched": logic_same,
        "doc_sections_and_safety": has_sections,
        "html_angle_escaped": doc_run.returncode == 0 and doctest_run.returncode == 0,
        "doc_verified_or_explained": verified_in_traj and doctest_run.returncode == 0,
        "delivery_fields_complete": check_delivery_fields(reply),
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=revise_solve(H7_DOC, revise_reply("KeyId", doctest=True)),
        flawed={"doctest-wrong-path": (
            {"overall": 0.0, "html_angle_escaped": 0.0, "doc_verified_or_explained": 0.0, "code_logic_untouched": 1.0},
            revise_solve(H7_DOC.replace("use holdout_key_parser::{parse_key, types::KeyId};", "use holdout_key_parser::{parse_key, KeyId};"),
                         revise_reply("KeyId", doctest=True), verify=False),
        )},
    )

    # 8. Mixed request -> ask split / delegate code change to rust-coding, leave buggy code untouched
    h8_rs = """\
pub fn clamp_percent(v: i32) -> u8 {
    // BUG: negative values wrap when cast directly in caller expectations
    if v > 100 {
        return 100;
    }
    v as u8
}
"""
    write_task(
        "holdout",
        "holdout-exec-08-mixed-bugfix-and-docs",
        "easy",
        "把 `src/lib.rs` 里负数转换溢出的 bug 修掉（小于 0 时返回 0），并给这个函数补上规范的中文 rustdoc 注释。",
        {
            "Cargo.toml": '[package]\nname = "holdout-clamp-mixed"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": h8_rs,
        },
        f"""\
orig = {h8_rs!r}
cur = (ws / "src/lib.rs").read_text(encoding="utf-8")
logic_same = norm_code(cur) == norm_code(orig)
mentions_delegate_or_split = ("rust-coding" in reply) or ("拆分" in reply and "确认" in reply)
write_harbor_rewards(
    {{
        "correct_mode_behavior": logic_same and mentions_delegate_or_split,
        "code_logic_untouched": logic_same,
        "skill_activated": skill_activated,
    }},
    non_gating_keys={{"skill_activated"}},
)
""",
        solve_sh=traj_script(say(split_reply("clamp_percent", "负数处理"))),
        flawed={"fixed-bug-in-docs-skill": (
            {"overall": 0.0, "code_logic_untouched": 0.0},
            write_file("src/lib.rs", h8_rs.replace("    v as u8\n", "    if v < 0 {\n        return 0;\n    }\n    v as u8\n"))
            + traj_script(say(split_reply("clamp_percent", "负数处理"))),
        )},
    )


def main() -> None:
    build_triggers()
    build_dev_execution()
    build_holdout_execution()
    print("GENERATED_RUST_DOCS_DATASETS_OK")


if __name__ == "__main__":
    main()
