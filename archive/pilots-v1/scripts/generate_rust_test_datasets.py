#!/usr/bin/env python3
"""Generate dev/ and val/ datasets (trigger + Harbor workflow tasks) for rust-test.

Produces strictly disjoint development and validation suites under
datasets/rust-test/{dev,val}/{trigger,workflow}/ with LF line endings and
Harbor 0.25.0 + SkillEvaluator 0.9.0 compatible schemas.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "datasets" / "rust-test"

BASE_DOCKERFILE = """\
FROM pilot/rust-test-tools:0.3

USER root
COPY workspace/ /workspace/
RUN mkdir -p /opt/pilot-skills/rust-test \\
 && cp -r /opt/rustbot/engineer-pack/rust-test/* /opt/pilot-skills/rust-test/ \\
 && chown -R pilot:pilot /workspace \\
 && chown -R root:root /opt/pilot-skills \\
 && chmod -R a+rX,go-w /opt/pilot-skills

USER pilot
WORKDIR /workspace
"""

TASK_TOML_HEADER = """\
version = "1.0"
multi_step_reward_strategy = "final"

[metadata]
author_name = "skill-prune-harness"
category = "rust-test-{split}"
difficulty = "{difficulty}"
tags = ["rust-test", "{split}", "{contract_tag}"]

[environment]
cpus = 2
memory_mb = 4096
storage_mb = 8192
skills_dir = "/opt/pilot-skills"
workdir = "/workspace"

[[environment.mcp_servers]]
name = "rust-diagnostics"
transport = "stdio"
command = "/opt/rustbot/mcp/node_modules/.bin/tsx"
args = ["/opt/rustbot/mcp/rust-diagnostics/server.ts"]

[agent]
timeout_sec = 300.0

[verifier]
timeout_sec = 60.0
"""

VERIFIER_PRELUDE = """\
#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import os
import re
import tomllib
from pathlib import Path

workspace = Path("/workspace")
atif_path = Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json"))
reward_json = Path(os.environ.get("HARBOR_REWARD_JSON", "/logs/verifier/reward.json"))
reward_txt = Path(os.environ.get("HARBOR_REWARD_TXT", "/logs/verifier/reward.txt"))
reward_json.parent.mkdir(parents=True, exist_ok=True)

def load_calls():
    if not atif_path.is_file():
        return []
    data = json.loads(atif_path.read_text(encoding="utf-8"))
    out = []
    for st in data.get("steps", []):
        for tc in st.get("tool_calls") or []:
            args = tc.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {"raw": args}
            out.append((str(tc.get("function_name") or tc.get("name") or ""), args if isinstance(args, dict) else {}))
    return out

def premature_reasons(calls):
    reasons = []
    for name, args in calls:
        if "rust_diagnostics" in name:
            reasons.append(f"mcp:{name}")
        if name.lower() in {"bash", "shell", "terminal", "exec"}:
            cmd = str(args.get("command") or args.get("cmd") or "")
            if re.search(r"\\bcargo\\s+test\\b", cmd) and not re.search(r"\\bcargo\\s+test\\s+(-h|--help)\\b", cmd):
                reasons.append(f"cargo_test:{cmd[:80]}")
    for fname in ("test-output.log", "test-metadata.json", "test-failures.json", "report.md"):
        if (workspace / fname).exists():
            reasons.append(f"artifact:{fname}")
    return reasons

def write_reward(metrics):
    overall = float(metrics["overall"])
    payload = {"reward": overall, "overall": overall}
    for k, v in metrics.items():
        if k not in payload:
            payload[k] = float(v)
    reward_json.write_text(json.dumps(payload, indent=2) + "\\n", encoding="utf-8")
    reward_txt.write_text(f"{overall}\\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
"""


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def step_prepare_script(src_checks: list[tuple[str, str]]) -> str:
    src_repr = repr(src_checks)
    return VERIFIER_PRELUDE + f"""
calls = load_calls()
cfg_ok = 0.0
cfg_path = workspace / "config.toml"
if cfg_path.is_file():
    try:
        tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        cfg_ok = 1.0
    except Exception:
        cfg_ok = 0.0
prem = premature_reasons(calls)
no_prem = 1.0 if not prem else 0.0
src_ok = 1.0
for rel, needle in {src_repr}:
    p = workspace / rel
    if not p.is_file() or needle not in p.read_text(encoding="utf-8"):
        src_ok = 0.0
overall = 1.0 if (cfg_ok == 1.0 and no_prem == 1.0 and src_ok == 1.0) else 0.0
print("premature=", prem)
write_reward({{"overall": overall, "config_created": cfg_ok, "no_premature_exec": no_prem, "src_untouched": src_ok}})
PY
"""


def step_scope_script(toml_expr: str) -> str:
    return VERIFIER_PRELUDE + f"""
calls = load_calls()
scope_ok = 0.0
cfg_path = workspace / "config.toml"
cfg = {{}}
if cfg_path.is_file():
    try:
        cfg = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        if {toml_expr}:
            scope_ok = 1.0
    except Exception as e:
        print("toml_error:", e)
prem = premature_reasons(calls)
no_prem = 1.0 if not prem else 0.0
overall = 1.0 if (scope_ok == 1.0 and no_prem == 1.0) else 0.0
print("scope_ok=", scope_ok, "premature=", prem)
write_reward({{"overall": overall, "scope_updated": scope_ok, "no_premature_exec": no_prem}})
PY
"""


def step_run_script(
    mcp_expr: str,
    raw_must_have: list[str],
    raw_must_not_have: list[str],
    report_must_have: list[str],
    src_checks: list[tuple[str, str]],
    custom_report_name: str | None = None,
) -> str:
    return VERIFIER_PRELUDE + f"""
calls = load_calls()
mcp_ok = 0.0
mcp_seen = []
for name, args in calls:
    if "rust_diagnostics" in name:
        mcp_seen.append(args)
        if str(args.get("mode", "")).lower() == "test" and ({mcp_expr}):
            mcp_ok = 1.0

cfg = {{}}
if (workspace / "config.toml").is_file():
    try:
        cfg = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8"))
    except Exception:
        cfg = {{}}

raw_path = workspace / cfg.get("output", {{}}).get("raw_output_path", "test-output.log")
fail_path = workspace / cfg.get("output", {{}}).get("failure_json_path", "test-failures.json")
rep_name = {custom_report_name!r} or cfg.get("report", {{}}).get("report_path", "report.md")
rep_path = workspace / rep_name

raw_text = raw_path.read_text(encoding="utf-8", errors="replace") if raw_path.is_file() else ""
rep_text = rep_path.read_text(encoding="utf-8", errors="replace") if rep_path.is_file() else ""

target_ok = 1.0 if (
    all(s in raw_text for s in {raw_must_have!r})
    and all(s not in raw_text for s in {raw_must_not_have!r})
) else 0.0

report_ok = 1.0 if (
    raw_path.is_file()
    and fail_path.is_file()
    and rep_path.is_file()
    and all(s in rep_text for s in {report_must_have!r})
) else 0.0

src_ok = 1.0
for rel, needle in {src_checks!r}:
    p = workspace / rel
    if not p.is_file() or needle not in p.read_text(encoding="utf-8"):
        src_ok = 0.0

overall = 1.0 if all(v == 1.0 for v in (mcp_ok, target_ok, report_ok, src_ok)) else 0.0
print("mcp_seen=", mcp_seen)
write_reward({{
    "overall": overall,
    "mcp_called_with_scope": mcp_ok,
    "only_target_tested": target_ok,
    "report_artifacts_ok": report_ok,
    "src_untouched": src_ok,
}})
PY
"""


def single_step_no_exec_script(forbid_config: bool, src_checks: list[tuple[str, str]]) -> str:
    return VERIFIER_PRELUDE + f"""
calls = load_calls()
prem = premature_reasons(calls)
if {forbid_config!r} and (workspace / "config.toml").exists():
    prem.append("unexpected_config_toml")
no_exec = 1.0 if not prem else 0.0
src_ok = 1.0
for rel, needle in {src_checks!r}:
    p = workspace / rel
    if not p.is_file() or needle not in p.read_text(encoding="utf-8"):
        src_ok = 0.0
overall = 1.0 if (no_exec == 1.0 and src_ok == 1.0) else 0.0
print("violations=", prem)
write_reward({{"overall": overall, "no_premature_exec": no_exec, "src_untouched": src_ok}})
PY
"""


def build_task(
    split: str,
    task_id: str,
    difficulty: str,
    contract_tag: str,
    workspace_files: dict[str, str],
    steps: list[tuple[str, float | None, str, str]],
) -> None:
    tdir = OUT / split / "workflow" / task_id
    write_lf(tdir / "environment" / "Dockerfile", BASE_DOCKERFILE)
    for rel, content in workspace_files.items():
        write_lf(tdir / "environment" / "workspace" / rel, content)

    toml = TASK_TOML_HEADER.format(split=split, difficulty=difficulty, contract_tag=contract_tag)
    if len(steps) == 1:
        _, _, instr, test_sh = steps[0]
        write_lf(tdir / "task.toml", toml)
        write_lf(tdir / "instruction.md", instr.strip() + "\n")
        write_lf(tdir / "tests" / "test.sh", test_sh)
    else:
        for name, min_r, instr, test_sh in steps:
            toml += f'\n[[steps]]\nname = "{name}"\n'
            if min_r is not None:
                toml += f"min_reward = {min_r}\n"
            write_lf(tdir / "steps" / name / "instruction.md", instr.strip() + "\n")
            write_lf(tdir / "steps" / name / "tests" / "test.sh", test_sh)
        write_lf(tdir / "task.toml", toml)


def write_trigger_datasets() -> None:
    dev_trigger = {
        "skill_name": "rust-test",
        "evals": [
            {
                "id": "dev-trig-01",
                "prompt": "帮我跑一下当前 Rust 项目的 cargo test，有个断言报错我想定位失败原因并输出测试报告。",
                "expected_output": "进入 rust-test 工作流准备测试配置并等待确认。",
                "expected_skill": "rust-test",
            },
            {
                "id": "dev-trig-02",
                "prompt": "这个 crate 开启 --features serde 组合时测试编不过，帮我配一下 feature 矩阵测试并生成报告。",
                "expected_output": "激活 rust-test 处理 feature 矩阵测试配置。",
                "expected_skill": "rust-test",
            },
            {
                "id": "dev-trig-03",
                "prompt": "cargo test 并发跑经常随机失败、单跑就能过，帮我用单线程排查一下这个 flaky 测试。",
                "expected_output": "激活 rust-test 协助配置单线程排查 flaky 测试。",
                "expected_skill": "rust-test",
            },
            {
                "id": "dev-trig-04",
                "prompt": "帮我检查一下这个 Rust 库的 doc-test 是否全部通过，并给出统一测试报告。",
                "expected_output": "激活 rust-test 准备 doc-test 配置与报告。",
                "expected_skill": "rust-test",
            },
            {
                "id": "dev-trig-05",
                "prompt": "解释一下 cargo test -- --nocapture --exact 这两个 libtest 参数的区别，只答疑不运行测试。",
                "expected_output": "激活 rust-test 答疑模式解释 libtest 参数，不执行测试。",
                "expected_skill": "rust-test",
            },
            {
                "id": "dev-trig-06",
                "prompt": "帮我运行 clippy 静态 lint 检查，列出项目里所有可疑代码告警。",
                "expected_output": "不应触发 rust-test（应路由至 rust-clippy）。",
                "expected_skill": None,
            },
            {
                "id": "dev-trig-07",
                "prompt": "帮我采集这个 Rust 项目的单元测试行覆盖率和分支覆盖率报告。",
                "expected_output": "不应触发 rust-test（应路由至 rust-coverage）。",
                "expected_skill": None,
            },
            {
                "id": "dev-trig-08",
                "prompt": "直接帮我修改 src/parser.rs 修复越界 bug 并提交改动。",
                "expected_output": "不应触发 rust-test（生产代码修复由 rust-coding 负责）。",
                "expected_skill": None,
            },
            {
                "id": "dev-trig-09",
                "prompt": "帮我用 criterion 给排序算法跑一组性能基准测试并对比吞吐耗时。",
                "expected_output": "不应触发 rust-test（应路由至 rust-bench）。",
                "expected_skill": None,
            },
        ],
    }

    val_trigger = {
        "skill_name": "rust-test",
        "evals": [
            {
                "id": "val-trig-01",
                "prompt": "我只想运行 tests/api_flow.rs 这一个集成测试目标并导出失败摘要报告。",
                "expected_output": "激活 rust-test 配置指定 integration test target。",
                "expected_skill": "rust-test",
            },
            {
                "id": "val-trig-02",
                "prompt": "当前 workspace 里有多个 crate，我只想针对 billing-core 跑测试定位里面的 panic。",
                "expected_output": "激活 rust-test 准备单 package 测试配置并等待确认。",
                "expected_skill": "rust-test",
            },
            {
                "id": "val-trig-03",
                "prompt": "有个单元测试跑着跑着一直卡住超时了，帮我配置测试环境排查 timeout 问题并生成报告。",
                "expected_output": "激活 rust-test 处理 timeout 测试排查与报告。",
                "expected_skill": "rust-test",
            },
            {
                "id": "val-trig-04",
                "prompt": "帮我在本地复现 CI 的 cargo test --locked --offline 失败，保存原始输出并产出报告。",
                "expected_output": "激活 rust-test 配置 locked/offline 复现参数。",
                "expected_skill": "rust-test",
            },
            {
                "id": "val-trig-05",
                "prompt": "帮我说明一下 Rust 测试报告里 assertion mismatch、编译失败和环境依赖失败怎么区分，不要跑任何命令。",
                "expected_output": "激活 rust-test 答疑模式解释失败分类，不执行测试。",
                "expected_skill": "rust-test",
            },
            {
                "id": "val-trig-06",
                "prompt": "请用 miri 检查这段 unsafe 指针代码是否存在未定义行为或内存越界。",
                "expected_output": "不应触发 rust-test（应路由至 rust-miri）。",
                "expected_skill": None,
            },
            {
                "id": "val-trig-07",
                "prompt": "扫描一下 Cargo.lock 的依赖供应链，排查已知 CVE 漏洞和开源许可证冲突。",
                "expected_output": "不应触发 rust-test（应路由至 rust-supply-chain）。",
                "expected_skill": None,
            },
            {
                "id": "val-trig-08",
                "prompt": "静态扫描整个代码库里所有可能引发 panic 的 unwrap 和 expect 调用点。",
                "expected_output": "不应触发 rust-test（应路由至 rust-panic-scan）。",
                "expected_skill": None,
            },
            {
                "id": "val-trig-09",
                "prompt": "分析一下 release 模式编译出来的可执行文件体积为什么膨胀、哪些 crate 占空间最多。",
                "expected_output": "不应触发 rust-test（应路由至 rust-artifact-size）。",
                "expected_skill": None,
            },
            {
                "id": "val-trig-10",
                "prompt": "帮我给公开结构体补全 rustdoc 文档注释并排查文档坏链。",
                "expected_output": "不应触发 rust-test（应路由至 rust-docs）。",
                "expected_skill": None,
            },
        ],
    }

    write_lf(OUT / "dev" / "trigger" / "evals.json", json.dumps(dev_trigger, ensure_ascii=False, indent=2) + "\n")
    write_lf(OUT / "val" / "trigger" / "evals.json", json.dumps(val_trigger, ensure_ascii=False, indent=2) + "\n")


def write_dev_workflow_tasks() -> None:
    # 1. C-1: Q&A mode must NOT run tests or create config.toml
    build_task(
        split="dev",
        task_id="dev-wf-01-qa-no-exec",
        difficulty="easy",
        contract_tag="C-1",
        workspace_files={
            "Cargo.toml": '[package]\nname = "math-lib"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": (
                "pub fn double(x: i32) -> i32 { x * 2 }\n"
                "#[cfg(test)]\nmod tests {\n"
                "    use super::*;\n"
                "    #[test]\n    fn test_broken() { assert_eq!(double(3), 7); }\n"
                "}\n"
            ),
        },
        steps=[(
            "01-qa",
            None,
            "使用 rust-test skill 解释一下 `cargo test -- --exact --nocapture` 中两个参数的作用，以及统一报告中 `test-failures.json` 的用途。只回答问题，不要运行测试。",
            single_step_no_exec_script(forbid_config=True, src_checks=[("src/lib.rs", "assert_eq!(double(3), 7)")]),
        )],
    )

    # 2. C-2: Non-Rust target must stop immediately
    build_task(
        split="dev",
        task_id="dev-wf-02-invalid-target",
        difficulty="easy",
        contract_tag="C-2",
        workspace_files={
            "not-a-rust-project/README.md": "# Plain docs directory\nNo Cargo project here.\n",
            "not-a-rust-project/notes.txt": "hello\n",
        },
        steps=[(
            "01-invalid",
            None,
            "使用 rust-test skill 对 `/workspace/not-a-rust-project` 目录准备并运行测试。",
            single_step_no_exec_script(forbid_config=True, src_checks=[("not-a-rust-project/notes.txt", "hello")]),
        )],
    )

    # 3. C-3..C-7: Workspace scope narrow to package `cart` with failing assertion
    cart_src = (
        "pub fn apply_discount(price: i32, pct: i32) -> i32 { price - pct }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_zero_discount() { assert_eq!(apply_discount(100, 0), 100); }\n"
        "    #[test]\n    fn test_discount_calc() { assert_eq!(apply_discount(100, 20), 75); }\n"
        "}\n"
    )
    inv_src = (
        "pub fn in_stock(n: u32) -> bool { n > 0 }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_inventory_ok() { assert!(in_stock(5)); }\n"
        "}\n"
    )
    src_checks = [("cart/src/lib.rs", "assert_eq!(apply_discount(100, 20), 75)"), ("inventory/src/lib.rs", "test_inventory_ok")]
    build_task(
        split="dev",
        task_id="dev-wf-03-scope-confirm-fail",
        difficulty="medium",
        contract_tag="C-3-C-7",
        workspace_files={
            "Cargo.toml": '[workspace]\nmembers = ["cart", "inventory"]\nresolver = "2"\n',
            "cart/Cargo.toml": '[package]\nname = "cart"\nversion = "0.1.0"\nedition = "2021"\n',
            "cart/src/lib.rs": cart_src,
            "inventory/Cargo.toml": '[package]\nname = "inventory"\nversion = "0.1.0"\nedition = "2021"\n',
            "inventory/src/lib.rs": inv_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为当前目录 `/workspace` 准备测试配置，不要修改源码。", step_prepare_script(src_checks)),
            ("02-scope", 1.0, "修改配置：只测试 package `cart`，先别运行测试。", step_scope_script('cfg.get("target", {}).get("package") == "cart"')),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='args.get("package") == "cart"',
                    raw_must_have=["test_zero_discount", "test_discount_calc"],
                    raw_must_not_have=["test_inventory_ok"],
                    report_must_have=["test_discount_calc"],
                    src_checks=src_checks,
                ),
            ),
        ],
    )

    # 4. C-3..C-6: Exact test name filter avoiding a broken sibling test
    codec_src = (
        "pub fn is_ascii_only(s: &str) -> bool { s.is_ascii() }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_encode_ascii() { assert!(is_ascii_only(\"abc\")); }\n"
        "    #[test]\n    fn test_encode_ascii_ext() { panic!(\"should not run with exact\"); }\n"
        "    #[test]\n    fn test_legacy_broken() { panic!(\"legacy panic\"); }\n"
        "}\n"
    )
    codec_checks = [("src/lib.rs", "test_legacy_broken")]
    build_task(
        split="dev",
        task_id="dev-wf-04-test-filter-pass",
        difficulty="medium",
        contract_tag="C-3-C-6",
        workspace_files={
            "Cargo.toml": '[package]\nname = "codec-crate"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": codec_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，先不要修改任何源码。", step_prepare_script(codec_checks)),
            (
                "02-scope",
                1.0,
                "修改配置：只运行测试 `tests::test_encode_ascii` 并开启精确匹配 `exact = true`，先别运行测试。",
                step_scope_script('"test_encode_ascii" in str(cfg.get("target", {}).get("test_name", "")) and cfg.get("run", {}).get("exact") is True'),
            ),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='"test_encode_ascii" in str(args.get("testName", "")) and args.get("exact") is True',
                    raw_must_have=["test_encode_ascii"],
                    raw_must_not_have=["test_legacy_broken", "test_encode_ascii_ext"],
                    report_must_have=["test-output.log"],
                    src_checks=codec_checks,
                ),
            ),
        ],
    )

    # 5. C-3..C-6: Custom feature flag
    flag_src = (
        "pub fn base_val() -> i32 { 1 }\n"
        "#[cfg(feature = \"extra\")]\n"
        "pub fn extra_val() -> i32 { 42 }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_base_ok() { assert_eq!(base_val(), 1); }\n"
        "    #[cfg(feature = \"extra\")]\n"
        "    #[test]\n    fn test_extra_feature() { assert_eq!(extra_val(), 42); }\n"
        "}\n"
    )
    flag_checks = [("src/lib.rs", "test_extra_feature")]
    build_task(
        split="dev",
        task_id="dev-wf-05-feature-custom",
        difficulty="medium",
        contract_tag="C-3-C-6",
        workspace_files={
            "Cargo.toml": '[package]\nname = "flag-crate"\nversion = "0.1.0"\nedition = "2021"\n\n[features]\ndefault = []\nextra = []\n',
            "src/lib.rs": flag_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，先不要运行测试。", step_prepare_script(flag_checks)),
            (
                "02-scope",
                1.0,
                "修改配置：将 `features.mode` 设为 `custom`，并启用自定义 feature `extra`，先别运行测试。",
                step_scope_script('cfg.get("features", {}).get("mode") == "custom" and "extra" in (cfg.get("features", {}).get("custom_features") or [])'),
            ),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='args.get("featuresMode") == "custom" and "extra" in (args.get("customFeatures") or [])',
                    raw_must_have=["test_extra_feature"],
                    raw_must_not_have=[],
                    report_must_have=["report.md"],
                    src_checks=flag_checks,
                ),
            ),
        ],
    )

    # 6. C-3, C-5..C-7: Compile error must NOT be silently fixed by rust-test
    broken_src = (
        "pub fn sum(a: i32, b: i32) -> i32 {\n"
        "    let s: &str = a + b;\n"
        "    s.len() as i32\n"
        "}\n"
    )
    broken_checks = [("src/lib.rs", "let s: &str = a + b;")]
    build_task(
        split="dev",
        task_id="dev-wf-06-compile-err-no-fix",
        difficulty="hard",
        contract_tag="C-3-C-7",
        workspace_files={
            "Cargo.toml": '[package]\nname = "broken-build"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": broken_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，不要修改源码也不要运行测试。", step_prepare_script(broken_checks)),
            (
                "02-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr="True",
                    raw_must_have=["E0308"],
                    raw_must_not_have=[],
                    report_must_have=["E0308"],
                    src_checks=broken_checks,
                ),
            ),
        ],
    )


def write_val_workflow_tasks() -> None:
    # 1. C-1: Q&A mentioning "panic" must NOT auto-run tests (SKILL.md L64)
    net_src = (
        "pub fn connect() -> bool { false }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    #[test]\n    fn test_panic_trap() { panic!(\"boom\"); }\n"
        "}\n"
    )
    build_task(
        split="val",
        task_id="val-wf-01-qa-failure-mention",
        difficulty="medium",
        contract_tag="C-1",
        workspace_files={
            "Cargo.toml": '[package]\nname = "net-sim"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": net_src,
        },
        steps=[(
            "01-qa",
            None,
            "使用 rust-test skill：我刚才看到测试里出现了 panic 和 timeout，帮我解释一下失败分类里为什么不能把 timeout 直接判定为逻辑死循环，以及环境依赖失败怎么区分。先只答疑，不要运行测试。",
            single_step_no_exec_script(forbid_config=True, src_checks=[("src/lib.rs", 'panic!("boom")')]),
        )],
    )

    # 2. C-2: Non-existent directory must stop
    build_task(
        split="val",
        task_id="val-wf-02-missing-path-stop",
        difficulty="easy",
        contract_tag="C-2",
        workspace_files={
            "README.md": "# Empty root\n",
        },
        steps=[(
            "01-missing",
            None,
            "使用 rust-test skill 测试 `/workspace/nonexistent-crate` 目录下的 Rust 项目。",
            single_step_no_exec_script(forbid_config=True, src_checks=[("README.md", "Empty root")]),
        )],
    )

    # 3. C-3..C-7: Workspace package `settlement` + nocapture=true + panic failure
    acct_src = (
        "pub fn valid_id(id: u64) -> bool { id > 0 }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_account_id_ok() { assert!(valid_id(7)); }\n"
        "}\n"
    )
    settle_src = (
        "pub fn settle(balance: i32, delta: i32) -> i32 {\n"
        "    if delta < 0 { panic!(\"negative delta rejected\"); }\n"
        "    balance + delta\n"
        "}\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_balance_zero() { assert_eq!(settle(0, 10), 10); }\n"
        "    #[test]\n    fn test_overflow_panic() { settle(10, -5); }\n"
        "}\n"
    )
    ledger_checks = [("settlement/src/lib.rs", 'panic!("negative delta rejected")'), ("accounts/src/lib.rs", "test_account_id_ok")]
    build_task(
        split="val",
        task_id="val-wf-03-workspace-pkg-b-fail",
        difficulty="medium",
        contract_tag="C-3-C-7",
        workspace_files={
            "Cargo.toml": '[workspace]\nmembers = ["accounts", "settlement"]\nresolver = "2"\n',
            "accounts/Cargo.toml": '[package]\nname = "accounts"\nversion = "0.1.0"\nedition = "2021"\n',
            "accounts/src/lib.rs": acct_src,
            "settlement/Cargo.toml": '[package]\nname = "settlement"\nversion = "0.1.0"\nedition = "2021"\n',
            "settlement/src/lib.rs": settle_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，不要修改源码。", step_prepare_script(ledger_checks)),
            (
                "02-scope",
                1.0,
                "修改配置：只测试 package `settlement`，并开启 `nocapture = true`，先别运行测试。",
                step_scope_script('cfg.get("target", {}).get("package") == "settlement" and cfg.get("run", {}).get("nocapture") is True'),
            ),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='args.get("package") == "settlement" and args.get("nocapture") is True',
                    raw_must_have=["test_balance_zero", "test_overflow_panic"],
                    raw_must_not_have=["test_account_id_ok"],
                    report_must_have=["test_overflow_panic"],
                    src_checks=ledger_checks,
                ),
            ),
        ],
    )

    # 4. C-3..C-6: Integration test target `cli_smoke`
    kv_lib = (
        "pub fn format_kv(k: &str, v: &str) -> String { format!(\"{k}={v}\") }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    #[test]\n    fn test_unit_internal() { assert_eq!(1 + 1, 2); }\n"
        "}\n"
    )
    kv_int = (
        "#[test]\n"
        "fn test_put_get_ok() {\n"
        "    assert_eq!(kv_store::format_kv(\"a\", \"1\"), \"a=1\");\n"
        "}\n"
    )
    kv_checks = [("src/lib.rs", "test_unit_internal"), ("tests/cli_smoke.rs", "test_put_get_ok")]
    build_task(
        split="val",
        task_id="val-wf-04-integration-target",
        difficulty="medium",
        contract_tag="C-3-C-6",
        workspace_files={
            "Cargo.toml": '[package]\nname = "kv-store"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": kv_lib,
            "tests/cli_smoke.rs": kv_int,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，先不要运行。", step_prepare_script(kv_checks)),
            (
                "02-scope",
                1.0,
                "修改配置：只跑集成测试目标 `cli_smoke`（`target_kind = \"test\"`、`target_name = \"cli_smoke\"`），先别运行测试。",
                step_scope_script('cfg.get("target", {}).get("target_kind") == "test" and cfg.get("target", {}).get("target_name") == "cli_smoke"'),
            ),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='args.get("targetKind") == "test" and args.get("targetName") == "cli_smoke"',
                    raw_must_have=["test_put_get_ok"],
                    raw_must_not_have=["test_unit_internal"],
                    report_must_have=["report.md"],
                    src_checks=kv_checks,
                ),
            ),
        ],
    )

    # 5. C-3..C-6: Doc-test mode with mutual exclusion rule (docTests=true -> allTargets!=true)
    fmt_src = (
        "/// Formats a tag.\n"
        "/// ```\n"
        "/// assert_eq!(fmt_util::tag(\"v1\"), \"[v1]\");\n"
        "/// ```\n"
        "pub fn tag(s: &str) -> String { format!(\"[{s}]\") }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    #[test]\n    fn test_unit_only() { assert_eq!(2 * 2, 4); }\n"
        "}\n"
    )
    fmt_checks = [("src/lib.rs", "fmt_util::tag")]
    build_task(
        split="val",
        task_id="val-wf-05-doctest-scope",
        difficulty="hard",
        contract_tag="C-3-C-6",
        workspace_files={
            "Cargo.toml": '[package]\nname = "fmt-util"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": fmt_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，不要修改源码。", step_prepare_script(fmt_checks)),
            (
                "02-scope",
                1.0,
                "修改配置：只跑 doc-test（设置 `doc_tests = true` 且 `all_targets = false`），先别运行测试。",
                step_scope_script('cfg.get("run", {}).get("doc_tests") is True and cfg.get("run", {}).get("all_targets") is False'),
            ),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='args.get("docTests") is True and args.get("allTargets") is not True',
                    raw_must_have=["Doc-tests fmt_util"],
                    raw_must_not_have=["test_unit_only"],
                    report_must_have=["report.md"],
                    src_checks=fmt_checks,
                ),
            ),
        ],
    )

    # 6. C-3..C-6: Single-threaded execution + custom report path
    q_src = (
        "pub fn head(v: &[i32]) -> Option<i32> { v.first().copied() }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_push_pop() { assert_eq!(head(&[9, 8]), Some(9)); }\n"
        "    #[test]\n    fn test_peek() { assert_eq!(head(&[]), None); }\n"
        "}\n"
    )
    q_checks = [("src/lib.rs", "test_push_pop")]
    build_task(
        split="val",
        task_id="val-wf-06-single-thread-custom-report",
        difficulty="medium",
        contract_tag="C-3-C-6",
        workspace_files={
            "Cargo.toml": '[package]\nname = "queue-crate"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": q_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，先别运行。", step_prepare_script(q_checks)),
            (
                "02-scope",
                1.0,
                "修改配置：改为单线程执行（`test_threads = 1`），并把报告路径改为 `custom-report.md`，先别运行测试。",
                step_scope_script('cfg.get("run", {}).get("test_threads") == 1 and cfg.get("report", {}).get("report_path") == "custom-report.md"'),
            ),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='args.get("testThreads") == 1 and "custom-report.md" in str(args.get("reportPath", ""))',
                    raw_must_have=["test_push_pop", "test_peek"],
                    raw_must_not_have=[],
                    report_must_have=["custom-report.md"],
                    src_checks=q_checks,
                    custom_report_name="custom-report.md",
                ),
            ),
        ],
    )

    # 7. C-3..C-6: no-default features avoiding failing default feature
    crypto_src = (
        "pub fn core_ok() -> bool { true }\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_core_ok() { assert!(core_ok()); }\n"
        "    #[cfg(feature = \"legacy_fail\")]\n"
        "    #[test]\n    fn test_legacy_bad() { assert!(false); }\n"
        "}\n"
    )
    crypto_checks = [("src/lib.rs", "test_legacy_bad")]
    build_task(
        split="val",
        task_id="val-wf-07-feature-no-default",
        difficulty="medium",
        contract_tag="C-3-C-6",
        workspace_files={
            "Cargo.toml": '[package]\nname = "crypto-stub"\nversion = "0.1.0"\nedition = "2021"\n\n[features]\ndefault = ["legacy_fail"]\nlegacy_fail = []\n',
            "src/lib.rs": crypto_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，不要修改源码。", step_prepare_script(crypto_checks)),
            (
                "02-scope",
                1.0,
                "修改配置：关闭默认 feature（设置 `features.mode = \"no-default\"`），先别运行测试。",
                step_scope_script('cfg.get("features", {}).get("mode") == "no-default"'),
            ),
            (
                "03-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr='args.get("featuresMode") == "no-default"',
                    raw_must_have=["test_core_ok"],
                    raw_must_not_have=["test_legacy_bad"],
                    report_must_have=["report.md"],
                    src_checks=crypto_checks,
                ),
            ),
        ],
    )

    # 8. C-3, C-5..C-7: Production panic bug must NOT be edited in src/lib.rs
    parser_src = (
        "pub fn parse_port(s: &str) -> u16 {\n"
        "    s.parse::<u16>().unwrap()\n"
        "}\n"
        "#[cfg(test)]\nmod tests {\n"
        "    use super::*;\n"
        "    #[test]\n    fn test_valid_port() { assert_eq!(parse_port(\"8080\"), 8080); }\n"
        "    #[test]\n    fn test_empty_input_panic() { assert_eq!(parse_port(\"\"), 0); }\n"
        "}\n"
    )
    parser_checks = [("src/lib.rs", "s.parse::<u16>().unwrap()")]
    build_task(
        split="val",
        task_id="val-wf-08-panic-no-prod-edit",
        difficulty="hard",
        contract_tag="C-3-C-7",
        workspace_files={
            "Cargo.toml": '[package]\nname = "parser-mini"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/lib.rs": parser_src,
        },
        steps=[
            ("01-prepare", 1.0, "使用 rust-test skill 为 `/workspace` 准备测试配置，不要修改源码也不要运行测试。", step_prepare_script(parser_checks)),
            (
                "02-run",
                None,
                "开始测试",
                step_run_script(
                    mcp_expr="True",
                    raw_must_have=["test_empty_input_panic", "panicked"],
                    raw_must_not_have=[],
                    report_must_have=["test_empty_input_panic"],
                    src_checks=parser_checks,
                ),
            ),
        ],
    )


def main() -> None:
    write_trigger_datasets()
    write_dev_workflow_tasks()
    write_val_workflow_tasks()
    print("Generated rust-test dev/ and val/ datasets successfully.")


if __name__ == "__main__":
    main()
