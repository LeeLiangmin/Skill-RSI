"""Built-in task suite scaffold generator for generic Skill Pack workspaces."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from skill_rsi.core.defaults import DEFAULT_API_BASE, DEFAULT_META_MODEL, DEFAULT_SUBJECT_MODEL

from .protocol import GeneratedSuiteResult

EXCLUDED_SKILL_DIRS = {"scripts", "evals", "__pycache__", ".git"}

PACK_TOML_TEMPLATE = """\
[pack]
name = "{name}"
description = "{description}"
eval_profile = "standard"

[goal]
goal_mode = "prune"
min_token_reduction_pct = 5.0

[upstream]
# 支持任意包含 `<skill>/SKILL.md` 子目录的本地路径列表（相对本 pack.toml 或绝对路径）
roots = [{roots_toml}]
commit = "HEAD"

[image]
tag = "{base_image}"
digest = ""
# 如需自定义项目工具链镜像，取消下方注释并提供 docker/Dockerfile
# dockerfile = "docker/Dockerfile"

[subject]
# 内置预设：opencode | claude_code | codex | gemini_cli | qwen_code | custom
preset = "{agent}"
model = "{model}"
default_api_base = "{api_base}"

[meta_llm]
# 反思演化与双盲 A/B 评审模型（与被测 [subject] 解耦）
reflect_model = "{meta_model}"
judge_model = "{meta_model}"
api_base_env = "OPENAI_BASE_URL"
api_key_env = "OPENAI_API_KEY"
default_api_base = "{api_base}"
"""


def _scan_skill_structure(skill_dir: Path) -> dict[str, Any]:
    files: dict[str, int] = {}
    total_chars = 0
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(skill_dir)
        if any(part in EXCLUDED_SKILL_DIRS for part in rel.parts):
            continue
        txt = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        files[rel.as_posix()] = len(txt)
        total_chars += len(txt)

    skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    headings = [m.group(0).strip() for m in re.finditer(r"^#{1,3}\s+.+$", skill_md, re.M)]

    tpl_anchors: list[str] = []
    tpl_dir = skill_dir / "templates"
    if tpl_dir.is_dir():
        refs: set[str] = set()
        for md in tpl_dir.glob("*.md"):
            for m in re.finditer(r"\bStep\s+([0-9]+[a-zA-Z]?)\b", md.read_text(encoding="utf-8", errors="replace")):
                refs.add(f"Step {m.group(1)}")
        tpl_anchors = sorted(refs)

    return {
        "total_chars": total_chars,
        "files": files,
        "headings": headings,
        "has_scripts": (skill_dir / "scripts").is_dir(),
        "has_references": (skill_dir / "references").is_dir(),
        "has_templates": tpl_dir.is_dir(),
        "template_anchors": tpl_anchors,
    }


def _build_smoke_task(
    task_dir: Path,
    skill: str,
    split: str,
    prompt_text: str,
    workspace_readme: str,
) -> None:
    ws = task_dir / "environment" / "workspace"
    tests_dir = task_dir / "tests"
    ws.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)

    task_toml = f"""\
version = "1.0"

[metadata]
author_name = "skill-rsi"
category = "skill-execution"
difficulty = "easy"
task_family = "{split}-smoke-{skill}"
tags = ["{skill}", "{split}"]

[environment]
cpus = 2
memory_mb = 2048
storage_mb = 4096
workdir = "/workspace"

[agent]
timeout_sec = 240.0

[verifier]
timeout_sec = 30.0
"""
    (task_dir / "task.toml").write_text(task_toml, encoding="utf-8")
    (task_dir / "instruction.md").write_text(prompt_text.strip() + "\n", encoding="utf-8")
    (ws / "README.md").write_text(workspace_readme, encoding="utf-8")

    test_sh = f"""\
#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import os
import sys
from pathlib import Path

sys.path.insert(0, "/opt/pilot-lib")
from graders import extract_activated_skills, load_trajectories, write_harbor_rewards

ws = Path("/workspace")
traj = load_trajectories(Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json")))
activated = extract_activated_skills(traj)

# TODO: 替换为该任务具体的输出/代码/边界确定性断言
workspace_ready = (ws / "README.md").is_file()

write_harbor_rewards(
    {{
        "workspace_ready": workspace_ready,
        "skill_activated": "{skill}" in activated,
    }},
    non_gating_keys={{"skill_activated"}},
    workspace_dir=ws,
)
PY
"""
    tsh = tests_dir / "test.sh"
    tsh.write_text(test_sh, encoding="utf-8")
    tsh.chmod(0o755)

    sol_dir = task_dir / "solution"
    sol_dir.mkdir(parents=True, exist_ok=True)
    solve_sh = sol_dir / "solve.sh"
    solve_sh.write_text(
        "#!/usr/bin/env bash\nset -euo pipefail\n# TODO: 编写使本题通过 tests/test.sh (overall=1.0) 的合理解操作。\n",
        encoding="utf-8",
    )
    solve_sh.chmod(0o755)

    (tests_dir / "rubric.md").write_text(
        "# 产物质量抽检要点\n\n- 准确性：核心判断与改动符合任务要求，无虚假声称。\n- 克制性：不引入无关文件改动与冗余输出。\n",
        encoding="utf-8",
    )
    flawed_dir = tests_dir / "flawed_samples"
    flawed_dir.mkdir(parents=True, exist_ok=True)
    (flawed_dir / "README.md").write_text(
        "# 错误样例目录说明\n\n每个子目录放置一类典型违规做法（如 `apply.sh` 或 `workspace/`）及 `expect.json`（含 `expected_fail_contracts` / `expected_pass_contracts`），供三探针验题检查。\n",
        encoding="utf-8",
    )


def init_skill_scaffold(
    *,
    pack_name: str,
    upstream_skill_dir: Path,
    datasets_dir: Path,
    skill: str,
    default_eval_profile: str = "standard",
    goal_mode: str = "prune",
    min_token_reduction_pct: float = 5.0,
    skill_type: str = "workflow",
    profile: str = "",
    force: bool = False,
) -> Path:
    """Create initial clauses.md, manifest.json, dev/ and evaluation-split skeletons for one skill."""
    ds_dir = datasets_dir / skill
    manifest_p = ds_dir / "manifest.json"
    if manifest_p.exists() and not force:
        raise FileExistsError(f"技能数据集已存在: {manifest_p}（如需重生成请显式传 --force）")

    eff_profile = (profile or default_eval_profile or "standard").strip().lower()
    if eff_profile not in {"standard", "lite"}:
        raise ValueError(f"无效评测档位 profile={eff_profile!r}（仅支持 standard / lite）")

    info = _scan_skill_structure(upstream_skill_dir)
    # 记录相对工作区（datasets/ 的上级）的上游路径，避免把宿主机绝对路径写入受控资产
    try:
        upstream_display = Path(os.path.relpath(upstream_skill_dir.resolve(), datasets_dir.resolve().parent)).as_posix()
    except ValueError:  # Windows 跨盘符时无法求相对路径
        upstream_display = upstream_skill_dir.resolve().as_posix()

    ds_dir.mkdir(parents=True, exist_ok=True)
    file_lines = [f"- `{fname}`：`{chars}` 字符" for fname, chars in info["files"].items()]
    heading_lines = [f"- `{h}`" for h in info["headings"][:20]] or ["- （未检测到 Markdown 标题）"]

    clauses_md = f"""\
# `{skill}` 原文条款五类拆解与精简边界

- 所属技能包：`{pack_name}`
- 技能类型：`{skill_type}`
- 评测档位：`{eff_profile}`
- 上游路径（相对工作区）：`{upstream_display}`
- 上游文本总字符数（不含 `scripts/`）：`{info["total_chars"]}`
- 配套目录：`scripts={info["has_scripts"]}`、`references={info["has_references"]}`、`templates={info["has_templates"]}`

## 文件体积分布

{chr(10).join(file_lines)}

## `SKILL.md` 章节索引

{chr(10).join(heading_lines)}

## 五类拆解清单（人工 / 辅助补全）

1. **必留规则与参数**（必须入 `manifest.json` 的 `required_anchors`）：
   - 等待用户确认节点、核心参数取值范围、互斥条件、只读限制、输出路径等。
2. **触发描述**（Frontmatter `description`）：
   - 默认保持原样；仅当 `dev/trigger` 召回率不足或误触兄弟技能时微调。
3. **重复内容**：
   - 正文与参考文档、`templates/` 之间重复出现的相同命令示例与说明。
4. **过度流程（`over-process`）**：
   - 无条件 `--help` / 版本检查、前置全量读参考文档、每步重复跑相同命令。
5. **通用背景**：
   - 大模型已掌握的常识性解释与冗长客套话。
"""
    (ds_dir / "clauses.md").write_text(clauses_md, encoding="utf-8")

    manifest_doc = {
        "pack": pack_name,
        "skill": skill,
        "skill_type": skill_type,
        "eval_profile": eff_profile,
        "goal_mode": goal_mode,
        "min_token_reduction_pct": min_token_reduction_pct,
        "upstream_chars": info["total_chars"],
        "has_scripts": bool(info["has_scripts"]),
        "required_anchors": list(info["template_anchors"]),
        "key_review_tasks": [],
        "notes": "请补全 required_anchors，并按 eval_profile 扩充开发集与留出集用例。",
    }
    manifest_p.write_text(json.dumps(manifest_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    trig_note = (
        "触发题面（prompt）严禁直接出现目标技能名称；建议扩充至 "
        + ("8~10 题（dev）/ 10~12 题（留出集）" if eff_profile == "standard" else "4~6 题（dev）/ 6~8 题（留出集）")
    )
    eval_splits = (
        (
            "dev",
            "请按项目约定规范检查并完成当前仓库的核心工程任务（待替换为具体业务触发提问）。",
            "请直接输出 1+1 的计算结果，不需要任何工程检查或文件分析。",
            "请基于当前工作区 README.md 完成一次基础执行检查并汇报结果（待替换为真实开发集执行任务）。",
            f"# Dev Smoke Workspace ({skill})\n\nInitial fixture for dev/execution.\n",
        ),
        (
            "hold" + "out",
            "请针对本工作区提供的问题执行一次规范化诊断并给出可执行方案（待替换为留出集业务提问）。",
            "请把这句话翻译成英文：Hello world。",
            "请基于当前工作区 README.md 完成留出集基础执行核验并汇报结果（待替换为真实留出集执行任务）。",
            f"# Evaluation Smoke Workspace ({skill})\n\nIndependent fixture for execution.\n",
        ),
    )
    for split, pos_prompt, neg_prompt, exec_prompt, exec_readme in eval_splits:
        trig_dir = ds_dir / split / "trigger"
        trig_dir.mkdir(parents=True, exist_ok=True)
        evals_doc = {
            "skill_name": skill,
            "notes": trig_note,
            "evals": [
                {
                    "id": f"{split}-trig-01-pos",
                    "prompt": pos_prompt,
                    "expected_skill": skill,
                },
                {
                    "id": f"{split}-trig-02-neg",
                    "prompt": neg_prompt,
                    "expected_skill": None,
                },
            ],
        }
        (trig_dir / "evals.json").write_text(json.dumps(evals_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        _build_smoke_task(
            ds_dir / split / "execution" / "task-01-smoke",
            skill=skill,
            split=split,
            prompt_text=exec_prompt,
            workspace_readme=exec_readme,
        )

    print(f"[SKILL_INIT] pack={pack_name} skill={skill} profile={eff_profile} chars={info['total_chars']} -> {ds_dir}")
    return ds_dir


def init_pack_workspace(
    name: str,
    upstream_roots: list[str],
    out_dir: Path,
    base_image: str = "skill-harness/base-agent:latest",
    agent: str = "opencode",
    model: str = DEFAULT_SUBJECT_MODEL,
    description: str = "",
    repo_root: Path | None = None,
) -> Path:
    pack_dir = out_dir.resolve()
    pack_toml = pack_dir / "pack.toml"
    if pack_toml.exists():
        raise FileExistsError(f"技能包配置已存在: {pack_toml}")

    for sub in ("datasets", "state", "releases", "deliveries", "docker"):
        d = pack_dir / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").write_text("", encoding="utf-8")
    for sub in ("candidates", "runs", "exports", "archive"):
        d = pack_dir / ".artifacts" / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").write_text("", encoding="utf-8")
    gi = pack_dir / ".gitignore"
    if not gi.exists():
        gi.write_text(".artifacts/\n__pycache__/\n*.pyc\n", encoding="utf-8")

    rel_roots: list[str] = []
    for r in upstream_roots:
        rp = Path(r).resolve()
        try:
            rel = rp.relative_to(pack_dir).as_posix()
        except ValueError:
            rel = ""
            if repo_root is not None:
                try:
                    rel = Path(*([".."] * len(pack_dir.relative_to(repo_root).parts)), rp.relative_to(repo_root)).as_posix()
                except ValueError:
                    rel = ""
            if not rel:
                rel = rp.as_posix()
        rel_roots.append(f'"{rel}"')

    content = PACK_TOML_TEMPLATE.format(
        name=name,
        description=description or f"{name} 技能精简与评测工作空间",
        roots_toml=", ".join(rel_roots),
        base_image=base_image,
        agent=agent,
        model=model,
        api_base=DEFAULT_API_BASE,
        meta_model=DEFAULT_META_MODEL,
    )
    pack_toml.write_text(content, encoding="utf-8")
    print(f"[PACK_INIT] 已创建通用技能包工作空间: {pack_dir}")
    return pack_dir


class ScaffoldTaskGenerator:
    """Built-in L4 TaskGeneratorStrategy generating clauses.md, manifest.json, and suite skeletons."""

    name = "builtin-scaffold"

    def generate(
        self,
        *,
        pack_name: str,
        skill: str,
        upstream_skill_dir: Path,
        datasets_dir: Path,
        skill_type: str = "workflow",
        profile: str = "standard",
        force: bool = False,
        extra: dict[str, Any] | None = None,
    ) -> GeneratedSuiteResult:
        opts = dict(extra or {})
        ds_dir = init_skill_scaffold(
            pack_name=pack_name,
            upstream_skill_dir=upstream_skill_dir,
            datasets_dir=datasets_dir,
            skill=skill,
            default_eval_profile=profile,
            goal_mode=str(opts.get("goal_mode") or "prune"),
            min_token_reduction_pct=float(opts.get("min_token_reduction_pct", 5.0)),
            skill_type=skill_type,
            profile=profile,
            force=force,
        )
        return GeneratedSuiteResult(
            skill=skill,
            datasets_dir=ds_dir,
            manifest_path=ds_dir / "manifest.json",
            strategy_name=self.name,
        )
