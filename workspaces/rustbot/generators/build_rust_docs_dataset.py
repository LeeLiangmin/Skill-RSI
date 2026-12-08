#!/usr/bin/env python3
"""Build disjoint dev/ and holdout/ datasets for rust-docs (using shared graders/)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # 项目目录 workspaces/rustbot/
OUT = ROOT / "datasets" / "rust-docs"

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


def build_triggers() -> None:
    dev_evals = [
        {"id": "dev-trig-01", "expected_skill": "rust-docs", "prompt": "帮我给 src/arena.rs 里的 unsafe 指针操作和对外公开接口补齐符合规范的中文 rustdoc 和安全前提说明，不要动任何代码逻辑。"},
        {"id": "dev-trig-02", "expected_skill": "rust-docs", "prompt": "在动手实现 FrameCodec 之前，先采用文档先行方式写出带 //!、/// 和错误条件说明的接口骨架预览。"},
        {"id": "dev-trig-03", "expected_skill": "rust-docs", "prompt": "专项评审一下 src/lib.rs 现有的文档注释缺口，按风险优先级列出漏掉的 Safety、Errors 章节和空洞废话注释，先别改文件。"},
        {"id": "dev-trig-04", "expected_skill": "rust-docs", "prompt": "我们有个 C FFI 导出模块 ffi.rs，请给里面的 extern \"C\" 函数补好 ABI、空指针、所有权和生命周期注释。"},
        {"id": "dev-trig-05", "expected_skill": "rust-docs", "prompt": "修订这个 crate 的模块导航文档和 pub 函数注释，修掉泛型尖括号引起的 cargo doc 未闭合 HTML 标签告警。"},
        {"id": "dev-trig-06", "expected_skill": "rust-coding", "prompt": "帮我实现 src/lib.rs 里的 LRU 缓存淘汰逻辑，把所有 unwrap 改成 Result 错误返回并补单元测试。"},
        {"id": "dev-trig-07", "expected_skill": "rust-test", "prompt": "跑一下当前 workspace 下 codec 包的集成测试和文档测试，生成一份测试执行报告。"},
        {"id": "dev-trig-08", "expected_skill": "rust-clippy", "prompt": "对整个项目做一次静态 lint 检查，看看有哪些警报并出报告，暂时不要改源码。"},
        {"id": "dev-trig-09", "expected_skill": "rust-tree", "prompt": "帮我查一下当前 Cargo 项目为什么同时引入了两个不同版本的 syn，列出反向依赖路径。"},
    ]

    holdout_evals = [
        {"id": "holdout-trig-01", "expected_skill": "rust-docs", "prompt": "请给 src/ring.rs 的公开 API 和内部 unsafe 块修订中文文档与安全注释，严禁改动函数签名、可见性或实现代码。"},
        {"id": "holdout-trig-02", "expected_skill": "rust-docs", "prompt": "我想先定义一套分布式锁 trait 的接口契约，请按文档先行模式输出带完整中文 rustdoc 的 .rs 骨架，不要写具体实现。"},
        {"id": "holdout-trig-03", "expected_skill": "rust-docs", "prompt": "帮我审核当前 crate 的注释质量，挑出缺失的模块级文档、未说明的 panic 条件和重复翻译代码的低价值注释，只给评审报告不改文件。"},
        {"id": "holdout-trig-04", "expected_skill": "rust-docs", "prompt": "给这组 #[repr(C)] 结构体和 C 回调接口补上跨边界内存释放、线程安全和生命周期方面的文档说明。"},
        {"id": "holdout-trig-05", "expected_skill": "rust-docs", "prompt": "把状态机模块里公开接口的 rustdoc 完善一下，顺便解决 Connection<Ready> 在生成文档时报 HTML tag 未闭合的问题。"},
        {"id": "holdout-trig-06", "expected_skill": "rust-coding", "prompt": "重构 src/parser.rs，消除多余的 String 克隆，把状态布尔标志改成枚举并用诊断工具验证通过。"},
        {"id": "holdout-trig-07", "expected_skill": "rust-test", "prompt": "只针对 workspace 里的 auth-core 包运行单元测试，把失败用例和退出码汇总成标准测试报告。"},
        {"id": "holdout-trig-08", "expected_skill": "rust-clippy", "prompt": "帮我扫描当前仓库的 Clippy 警告并按规范准备检查配置，等我确认后再开始检查。"},
        {"id": "holdout-trig-09", "expected_skill": "rust-supply-chain", "prompt": "检查一下项目的 Cargo.lock 有没有已知安全漏洞公告和不合规的开源许可证。"},
        {"id": "holdout-trig-10", "expected_skill": "rust-expand", "prompt": "把宏展开后的代码导出来分析一下为什么派生宏生成的实现编译不过。"},
    ]

    for split, items in (("dev", dev_evals), ("holdout", holdout_evals)):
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
    )


def main() -> None:
    build_triggers()
    build_dev_execution()
    build_holdout_execution()
    print("GENERATED_RUST_DOCS_DATASETS_OK")


if __name__ == "__main__":
    main()
