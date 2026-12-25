"""Built-in L4 LLM-assisted dataset draft generator (clauses + dev/holdout tasks)."""

from __future__ import annotations

import ast
import hashlib
import json
import re
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.defaults import DEFAULT_META_MODEL

from .protocol import GeneratedSuiteResult
from .scaffold_generator import EXCLUDED_SKILL_DIRS, _scan_skill_structure

DRAFT_SYSTEM_PROMPT = """你是资深 Agent Skill 评测工程师，负责为任意领域的技能生成规范的 dev/ 与 holdout/ 评测草案。
请先将技能文档拆解为可验证条款（clauses_md），分别列出必须保持的业务行为、可调整的实现方式，及各必保条款对应的题号，再产出严格隔离的触发题与执行题。

核心设计规则（必须严格遵守）：
1. 触发评测（dev_trigger / holdout_trigger）：
   - 正例 expected_skill 等于目标技能名；负例 expected_skill 必须来自同级竞争技能（如无同级技能，使用真实邻域技能名或 "none"）。
   - **所有触发题面 prompt 中严禁直接点名目标技能名称**，必须用自然用户需求隐含触发边界。
2. 执行评测（dev_execution / holdout_execution）：
   - dev 与 holdout 的 task_family 必须**完全不重叠**，每道题具备独立且可区分子工作区（workspace_files）。
   - workspace_files 仅使用相对路径（严禁 `..` 或绝对路径），构造最小自包含、零外网依赖的真实工作场景。
   - **每道题的 solve_sh 必须是一段可在空白容器内独立运行的 bash 脚本**，它执行合理操作并把模拟/真实对话及工具调用写入 `/logs/agent/trajectory.json`（JSON 格式 `{"steps": [{"source": "agent", "tool_calls": [...], "message": "..."}]}`），使 `test_py_body` 判分得出 `overall = 1.0`。
   - **每道题的 test_py_body 是一段直接嵌入在 `python3 - <<'PY'` 内的 Python 代码**（顶层无需缩进），环境已预设变量：`ws = Path("/workspace")`, `trajs = load_trajectories()`, `activated = extract_activated_skills(trajs)`, `bash_cmds = extract_bash_commands(trajs)`, `skill_activated`, `reply`（最终 assistant 回复文本），以及函数 `write_harbor_rewards(dict_of_scores, non_gating_keys={"skill_activated"}, workspace_dir=ws)` 与 `run_cmd(args_list, timeout=60) -> (returncode, output)`（在 `/workspace` 内真实执行命令）。
   - test_py_body 必须让「什么都不做（No-op）」时 `overall = 0.0`（因此即使是拒绝/答疑类题目，也必须检查 `reply` 中存在明确依据关键词才能给 `overall = 1.0`，这样空跑 `reply == ""` 时 `overall` 自然为 `0.0`），且运行 `solve_sh` 后 `overall = 1.0`。
   - **可构建产物必须真实执行**：任务要求产出或修改可编译、可运行的代码时，test_py_body 必须用 `run_cmd` 真实执行该领域的构建或测试命令（如 `cargo check --offline`、`cargo test --offline`、`pytest -q`、`npm test`），以退出码为 0 作为独立契约；源码字符串匹配只作辅助检查。workspace_files 必须自包含、可离线构建，不得依赖需要联网下载的第三方包；solve_sh 写出的代码必须真实通过这些命令。
   - **报告判据按字段取值判定**：技能规定了最终回复模板或结论字段时，solve_sh 中的最终回复必须逐字段遵守该模板（包括「没有则写 none」一类字段）；test_py_body 必须解析对应字段的取值（如定位「结论」所在行再判断取值），**严禁以「整段回复中不出现某词」判定**，因为合规模板本身就会包含这些词。
   - **规则只检查适用范围**：技能对不同范围规定不同规则时（如测试代码允许、生产代码禁止某写法），判卷只检查规则适用的范围，不得误伤允许的范围。
   - **判结果不判未规定的实现细节（防循环出题陷阱）**：`test_py_body` 只校验技能文档中**明确要求的业务结果与安全红线**，严禁把未在 `SKILL.md` 中锁死的私有 JSON 子键名（如强行要求 `error_count` 或限定 4 种别名之一，忽略 `first_root_cause_message` 等合法命名）、单行/多行排版格式（如列表项跨行导致单行字符串匹配失败）写死成硬失败；解析结构化 JSON 字段时应兼容常见合理键名或直接核对值内容，解析 Markdown/回复内容时允许单行与多行列表写法；涉及布尔语义标记（如 `redacted`）且技能未明确规定“无敏感词时必为 true”时，只在包含敏感数据的用例中强校验脱敏结果，不在无敏感数据的普通用例中强行判 `redacted is True`。
   - 涉及未规定的排版或结构时，设置 `equivalent_calibration_required: true`，提供至少一个 `equivalent_samples` 合理解（含 `case` 和可独立执行的 `apply_sh`），用不同的字段组织、排版或实现产出语义等价的结果。每个等价合理解都必须得到 `overall = 1.0`。
   - 为每 split 至少 1 道核心题，以及 dev 前 3 道关键产物审阅题提供 `flawed_samples` 典型违规反例（含 `case`、`expect` 与 `apply_sh`）；`expect.expected_fail_contracts` 与 `expected_pass_contracts` **必须填写 `test_py_body` 传入 `write_harbor_rewards(...)` 的精确英文 snake_case 契约键名**，严禁使用中文描述或编号。

你必须只输出合法 JSON 对象，不要包含额外解释，结构如下：
{
  "clauses_md": "# <skill> 条款清单\\n...",
  "required_anchors": ["核心词条1", "核心词条2"],
  "sibling_competitors": ["sibling-a"],
  "dev_trigger": [{"id": "dev-trig-01", "expected_skill": "...", "prompt": "..."}],
  "holdout_trigger": [{"id": "holdout-trig-01", "expected_skill": "...", "prompt": "..."}],
  "dev_execution": [
    {
      "id": "dev-exec-01-slug",
      "task_family": "dev-family-slug",
      "difficulty": "easy|medium|hard",
      "instruction": "用户任务指令正文",
      "workspace_files": {"README.md": "..."},
      "test_py_body": "ok = ...\\nwrite_harbor_rewards({\"overall\": 1.0 if ok else 0.0, \"skill_activated\": skill_activated}, non_gating_keys={\"skill_activated\"})",
      "solve_sh": "cat <<'JSON' > /logs/agent/trajectory.json\\n...\\nJSON",
      "equivalent_calibration_required": true,
      "equivalent_samples": [{"case": "alternate-layout", "apply_sh": "..."}],
      "flawed_samples": [
        {
          "case": "violated-rule",
          "expect": {"overall_should_fail": true, "expected_fail_contracts": ["..."]},
          "apply_sh": "cat <<'JSON' > /logs/agent/trajectory.json\\n...\\nJSON"
        }
      ]
    }
  ],
  "holdout_execution": []
}"""

TASK_TOML_TMPL = """\
version = "1.0"

[metadata]
author_name = "skill-rsi-draft-generator"
category = "{skill}-{split}"
difficulty = "{difficulty}"
task_family = "{task_family}"{calibration_metadata}
tags = ["{skill}", "{split}"]

[environment]
cpus = 2
memory_mb = 2048
storage_mb = 4096
skills_dir = "/opt/pilot-skills"
workdir = "/workspace"

[agent]
timeout_sec = 300.0

[verifier]
timeout_sec = 90.0
"""

TEST_SH_PREFIX = """\
#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import json
import os
import re
from pathlib import Path
from graders import (
    extract_activated_skills,
    extract_bash_commands,
    load_trajectories,
    write_harbor_rewards,
)

ws = Path("/workspace")
trajs = load_trajectories()
activated = extract_activated_skills(trajs)
bash_cmds = extract_bash_commands(trajs)
skill_activated = {skill!r} in activated

_chunks = []
for _t in trajs:
    for _s in (_t.get("steps") or []):
        if _s.get("source") in {"agent", "assistant"}:
            _m = _s.get("message") or _s.get("content") or ""
            if isinstance(_m, str) and _m.strip():
                _chunks.append(_m)
reply = "\\n".join(_chunks[-3:]) if _chunks else ""


def run_cmd(args, timeout=60):
    \"\"\"在 /workspace 内真实执行构建或测试命令，返回 (退出码, 合并输出)。

    以 root 运行（三探针）且命令装在某个用户 HOME 下时，借用该 HOME，
    使按用户安装的工具链（如 rustup、nvm）可用。
    \"\"\"
    import shutil
    import subprocess

    env = dict(os.environ)
    exe = shutil.which(str(args[0])) or ""
    if hasattr(os, "geteuid") and os.geteuid() == 0 and exe.startswith("/home/"):
        env["HOME"] = "/".join(exe.split("/")[:3])
    try:
        proc = subprocess.run(
            [str(a) for a in args], cwd=ws, env=env, capture_output=True, text=True, timeout=timeout
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")

"""


def _render_test_sh(skill: str, py_body: str) -> str:
    prefix = TEST_SH_PREFIX.replace("{skill!r}", repr(skill))
    return prefix + py_body + "\nPY\n"


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    else:
        brace = re.search(r"\{.*\}", text, re.DOTALL)
        if brace:
            text = brace.group(0).strip()
    doc = json.loads(text)
    if not isinstance(doc, dict):
        raise ValueError("出题模型输出不是合法 JSON 对象")
    return doc


def call_draft_llm(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_s: int = 240,
    *,
    on_usage: Callable[[dict[str, Any]], None] | None = None,
    on_content: Callable[[str], None] | None = None,
    disable_thinking: bool = False,
) -> dict[str, Any]:
    """Call an OpenAI-compatible chat completion API and parse the structured draft JSON."""
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if disable_thinking:
        payload["thinking"] = {"type": "disabled"}
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"出题模型调用失败 HTTP {exc.code}: {err}") from exc

    if on_usage is not None:
        on_usage(body.get("usage") or {})
    choices = body.get("choices") or []
    if not choices:
        raise RuntimeError("出题模型返回为空")
    content = str(((choices[0].get("message") or {}).get("content")) or "")
    if on_content is not None:
        on_content(content)
    return _extract_json_object(content)


def _sanitize_rel_ws_path(rel_path: str) -> str:
    raw = str(rel_path or "").strip().replace("\\", "/")
    if not raw or raw.startswith("/") or ":" in raw:
        raise ValueError(f"工作区文件路径非法（禁止绝对路径或盘符）: {rel_path!r}")
    parts = [p for p in PurePosixPath(raw).parts if p not in {"", "."}]
    if not parts or any(p == ".." for p in parts):
        raise ValueError(f"工作区文件路径存在目录穿越: {rel_path!r}")
    return "/".join(parts)


def _corpus_order(rel: Path) -> tuple[int, str]:
    """SKILL.md 固定在最前，其余按 POSIX 路径排序，Windows 与 Linux 结果一致。"""
    posix = rel.as_posix()
    return (0 if posix == "SKILL.md" else 1, posix)


def _read_skill_corpus(skill_dir: Path, max_chars: int = 60000) -> str:
    chunks: list[str] = []
    used = 0
    rels = [p.relative_to(skill_dir) for p in skill_dir.rglob("*") if p.is_file()]
    for rel in sorted(rels, key=_corpus_order):
        p = skill_dir / rel
        if any(part in EXCLUDED_SKILL_DIRS for part in rel.parts) or rel.as_posix() == "CHANGELOG.md":
            continue
        txt = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        if used >= max_chars:
            break
        remain = max_chars - used
        snip = txt[:remain] + ("\n...[已截断]" if len(txt) > remain else "")
        chunks.append(f"=== {rel.as_posix()} ===\n{snip}")
        used += len(snip)
    return "\n\n".join(chunks)


def _write_lf(path: Path, text: str, *, executable: bool = False) -> None:
    fio.write_text(path, text)
    if executable:
        path.chmod(0o755)


def _sanitize_trigger_evals(
    raw_items: Any,
    *,
    skill: str,
    split: str,
    siblings: list[str],
) -> list[dict[str, str]]:
    items = raw_items if isinstance(raw_items, list) else []
    out: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    alt_skill = siblings[0] if siblings else "none"
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            continue
        eid = str(item.get("id") or f"{split}-trig-{idx:02d}").strip()
        if eid in seen_ids:
            eid = f"{split}-trig-{idx:02d}-{len(seen_ids)}"
        seen_ids.add(eid)
        expected = str(item.get("expected_skill") or skill).strip()
        if expected != skill and expected not in siblings and expected != "none":
            expected = alt_skill
        prompt = str(item.get("prompt") or "").strip()
        if skill in prompt:
            prompt = prompt.replace(skill, "对应专业技能")
        if not prompt:
            continue
        out.append({"id": eid, "expected_skill": expected, "prompt": prompt})

    if not out:
        out = [
            {"id": f"{split}-trig-01", "expected_skill": skill, "prompt": f"请按专业规范协助分析当前工作区中的待办任务（{split} 场景）。"},
            {"id": f"{split}-trig-02", "expected_skill": alt_skill, "prompt": f"请帮我修改源码并补全测试（{split} 邻域任务）。"},
        ]
    return out


def _normalize_py_body(raw_body: str, default_task_ok: bool = True) -> str:
    body = raw_body.replace("\r\n", "\n").strip()
    if body:
        try:
            ast.parse(body)
            if "write_harbor_rewards" in body:
                return body
        except SyntaxError:
            pass
    if default_task_ok:
        return (
            'ok = bool(reply.strip()) and (ws / "README.md").is_file()\n'
            'write_harbor_rewards({"overall": 1.0 if ok else 0.0, "reply_ready": ok, '
            '"skill_activated": skill_activated}, non_gating_keys={"skill_activated"})'
        )
    return 'write_harbor_rewards({"overall": 0.0, "skill_activated": skill_activated}, non_gating_keys={"skill_activated"})'


def _normalize_solve_sh(raw_solve: str, task_id: str) -> str:
    body = raw_solve.replace("\r\n", "\n").strip()
    if "/logs/agent/trajectory.json" not in body:
        traj = json.dumps({"steps": [{"source": "agent", "message": f"已完成 {task_id} 任务规范检查与交付。"}]}, ensure_ascii=False)
        append = f"\ncat <<'JSON' > /logs/agent/trajectory.json\n{traj}\nJSON"
        body = (body + append).strip()
    if not body.startswith("#!"):
        body = "#!/usr/bin/env bash\nset -euo pipefail\n" + body
    return body + "\n"


def _hash_ws_dict(files: dict[str, str]) -> str:
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(f"F:{rel}:".encode())
        h.update(files[rel].replace("\r\n", "\n").encode("utf-8"))
    return h.hexdigest()


def _write_execution_task(
    tdir: Path, skill: str, split: str, tid: str, fam: str, diff: str, inst: str,
    ws_files: dict[str, str], task: dict[str, Any],
) -> None:
    calibration_metadata = (
        "\nequivalent_calibration_required = true" if task.get("equivalent_calibration_required") is True else ""
    )
    _write_lf(tdir / "task.toml", TASK_TOML_TMPL.format(
        skill=skill, split=split, difficulty=diff, task_family=fam, calibration_metadata=calibration_metadata,
    ))
    _write_lf(tdir / "instruction.md", inst + "\n")
    for rel_p, content in ws_files.items():
        _write_lf(tdir / "environment" / "workspace" / rel_p, content)

    test_py = _normalize_py_body(str(task.get("test_py_body") or ""))
    _write_lf(tdir / "tests" / "test.sh", _render_test_sh(skill, test_py), executable=True)
    solve_sh = _normalize_solve_sh(str(task.get("solve_sh") or ""), tid)
    _write_lf(tdir / "solution" / "solve.sh", solve_sh, executable=True)
    _write_lf(tdir / "tests" / "rubric.md", f"# {tid} 评审要点\n\n- 严格遵守条款且不改动无关文件。\n")

    for index, sample in enumerate(task.get("equivalent_samples") or [], start=1):
        script = sample.get("apply_sh") if isinstance(sample, dict) else None
        if not isinstance(script, str) or not script.strip():
            raise ValueError(f"{tid} 的等价合理解 #{index} 缺少 apply_sh")
        name = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(sample.get("case") or "")).strip("-")
        name = name.lower() or f"equivalent-{index}"
        script_path = tdir / "tests" / "equivalent_samples" / name / "apply.sh"
        if script_path.exists():
            raise ValueError(f"{tid} 的等价合理解名称重复：{name}")
        script = script.replace("\r\n", "\n").strip()
        if not script.startswith("#!"):
            script = "#!/usr/bin/env bash\nset -euo pipefail\n" + script
        _write_lf(script_path, script + "\n", executable=True)

    for fidx, fc in enumerate(list(task.get("flawed_samples") or []), start=1):
        if not isinstance(fc, dict):
            continue
        cname = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(fc.get("case") or f"flawed-{fidx}")).strip("-")
        fdir = tdir / "tests" / "flawed_samples" / cname
        exp_doc = fc.get("expect") if isinstance(fc.get("expect"), dict) else {"overall_should_fail": True}
        _write_lf(fdir / "expect.json", json.dumps(exp_doc, ensure_ascii=False, indent=2) + "\n")
        apply_txt = _normalize_solve_sh(str(fc.get("apply_sh") or ""), f"{tid}-{cname}")
        _write_lf(fdir / "apply.sh", apply_txt, executable=True)


class DraftTaskGenerator:
    """Built-in L4 LLM-assisted dataset authoring."""

    name = "builtin-llm-draft"

    def __init__(
        self,
        *,
        reflect_model: str = DEFAULT_META_MODEL,
        base_url: str = "",
        api_key: str = "",
        llm_fn: Callable[[str, str, str, str, str], dict[str, Any]] = call_draft_llm,
    ) -> None:
        self.reflect_model = reflect_model
        self.base_url = base_url
        self.api_key = api_key
        self.llm_fn = llm_fn

    def revise(
        self, *, skill: str, split: str, track: str, task_id: str,
        dataset: Path, output: Path, note: str, siblings: list[str],
    ) -> None:
        """Write one proposed replacement, with its identity fixed by the caller."""
        source = dataset / split / track
        if track == "trigger":
            entries = fio.read_json(source / "evals.json")["evals"]
            current = next((entry for entry in entries if entry.get("id") == task_id), None)
            if current is None:
                raise ValueError(f"找不到触发题 {task_id}")
        else:
            task = source / task_id
            current = {}
            remaining = 24000
            for path in sorted(task.rglob("*")):
                if path.is_file() and remaining:
                    body = path.read_text(encoding="utf-8", errors="replace")[:remaining]
                    current[path.relative_to(task).as_posix()] = body
                    remaining -= len(body)
        prompt = (
            f"修订 {skill} 的一题 {split}/{track}/{task_id}。"
            f"返回单个题目 JSON 对象，使用系统提示中对应题型的单条结构。"
            f"保留题目的核心评测意图，按审题反馈修订判据或题面。"
            f"\n同级技能：{siblings}\n审题反馈：{note}\n旧题：{json.dumps(current, ensure_ascii=False)}"
        )
        draft = self.llm_fn(self.base_url, self.api_key, self.reflect_model, DRAFT_SYSTEM_PROMPT, prompt)
        draft["id"] = task_id
        if track == "trigger":
            if not str(draft.get("prompt") or "").strip() or "expected_skill" not in draft:
                raise ValueError("修订结果缺少触发题题面或预期技能")
            replacement, = _sanitize_trigger_evals([draft], skill=skill, split=split, siblings=siblings)
            replacement["id"] = task_id
            fio.write_json(output / "evals.json", {
                **fio.read_json(source / "evals.json"),
                "evals": [replacement if entry.get("id") == task_id else entry for entry in entries],
            })
            return
        required = ("instruction", "test_py_body", "solve_sh")
        if any(not str(draft.get(key) or "").strip() for key in required):
            raise ValueError("修订结果缺少题面、判据或合理解")
        workspace = draft.get("workspace_files")
        if not isinstance(workspace, dict) or not workspace:
            raise ValueError("修订结果缺少初始工作区")
        files = {_sanitize_rel_ws_path(path): str(body) for path, body in workspace.items()}
        metadata = tomllib.loads(fio.read_text(task / "task.toml"))["metadata"]
        if metadata.get("equivalent_calibration_required") is True:
            draft["equivalent_calibration_required"] = True
        _write_execution_task(
            output, skill, split, task_id, str(metadata.get("task_family") or task_id),
            str(metadata.get("difficulty") or "medium"), str(draft["instruction"]).strip(), files, draft,
        )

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
        validate: Callable[[Path], None] | None = None,
    ) -> GeneratedSuiteResult:
        opts = dict(extra or {})
        out_ds = datasets_dir / skill
        if out_ds.exists() and not force:
            raise FileExistsError(f"目标数据集目录已存在: {out_ds}（如需覆盖请显式传 --force）")

        reflect_model = str(opts.get("reflect_model") or self.reflect_model)
        base_url = str(opts.get("base_url") or self.base_url)
        api_key = str(opts.get("api_key") or self.api_key)
        llm_fn = opts.get("llm_fn") or self.llm_fn
        if llm_fn is call_draft_llm and (not base_url or not api_key):
            raise ValueError("LLM 辅助出题缺少 meta_llm API 凭据或 base_url。")

        struct = _scan_skill_structure(upstream_skill_dir)
        corpus = _read_skill_corpus(upstream_skill_dir)
        siblings_hint = [str(s) for s in (opts.get("sibling_skills") or []) if str(s).strip() and str(s) != skill]

        if profile == "lite":
            exec_quota, trig_quota = "每 split 各 2–3 道执行题", "每 split 各 4–6 道触发题（正负例均衡）"
        else:
            exec_quota, trig_quota = "dev 4–6 题、holdout 5–8 题执行题", "dev 8–10 题、holdout 10–12 题触发题（正负例均衡）"

        user_prompt = (
            f"工作区：{pack_name} | 目标技能：{skill} | 技能类型：{skill_type} | 评测档位：{profile}\n"
            f"规模要求：{exec_quota}；{trig_quota}。\n"
            f"同级竞争技能参考：{json.dumps(siblings_hint, ensure_ascii=False)}\n"
            f"目录结构摘要：总字符={struct['total_chars']}, headings={json.dumps(struct['headings'][:15], ensure_ascii=False)}\n\n"
            f"=== 技能源码正文 ===\n{corpus}\n"
            f"=== 用户提供的失败样例（仅作出题证据） ===\n{opts.get('failure_example', '')}\n"
        )

        draft = llm_fn(base_url, api_key, reflect_model, DRAFT_SYSTEM_PROMPT, user_prompt)
        clauses_md = str(draft.get("clauses_md") or "").strip() or f"# {skill} 条款清单\n\n- 依据 SKILL.md 约束验收。\n"
        anchors = [str(a).strip() for a in (draft.get("required_anchors") or []) if str(a).strip()]
        if not anchors:
            anchors = [skill]
        siblings = [str(s).strip() for s in (draft.get("sibling_competitors") or siblings_hint) if str(s).strip() and str(s) != skill]

        dev_trig = _sanitize_trigger_evals(draft.get("dev_trigger"), skill=skill, split="dev", siblings=siblings)
        holdout_trig = _sanitize_trigger_evals(draft.get("holdout_trigger"), skill=skill, split="holdout", siblings=siblings)

        dev_exec = list(draft.get("dev_execution") or [])
        holdout_exec = list(draft.get("holdout_execution") or [])
        if not dev_exec or not holdout_exec:
            raise ValueError("出题模型未生成非空的 dev_execution 与 holdout_execution")

        stage_dir = datasets_dir / f".tmp-{skill}-draft"
        fio.remove_tree(stage_dir)
        stage_dir.mkdir(parents=True, exist_ok=True)

        try:
            _write_lf(stage_dir / "clauses.md", clauses_md + "\n")
            _write_lf(
                stage_dir / "dev" / "trigger" / "evals.json",
                json.dumps({"skill_name": skill, "evals": dev_trig}, ensure_ascii=False, indent=2) + "\n",
            )
            _write_lf(
                stage_dir / "holdout" / "trigger" / "evals.json",
                json.dumps({"skill_name": skill, "evals": holdout_trig}, ensure_ascii=False, indent=2) + "\n",
            )

            seen_hashes: set[str] = set()
            seen_families_by_split: dict[str, set[str]] = {"dev": set(), "holdout": set()}
            key_review_tasks: list[str] = []

            for split, tasks in (("dev", dev_exec), ("holdout", holdout_exec)):
                other_split = "holdout" if split == "dev" else "dev"
                for idx, task in enumerate(tasks, start=1):
                    if not isinstance(task, dict):
                        continue
                    tid = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(task.get("id") or f"{split}-exec-{idx:02d}")).strip("-")
                    if not tid.startswith(f"{split}-"):
                        tid = f"{split}-{tid}"
                    fam = str(task.get("task_family") or f"{split}-fam-{idx:02d}").strip()
                    if fam in seen_families_by_split[other_split] or not fam:
                        fam = f"{split}-{fam or f'fam-{idx:02d}'}"
                    seen_families_by_split[split].add(fam)

                    diff = str(task.get("difficulty") or "medium").lower()
                    if diff not in {"easy", "medium", "hard"}:
                        diff = "medium"
                    inst = str(task.get("instruction") or f"按技能规范完成 {tid}。").strip()

                    raw_ws = task.get("workspace_files")
                    ws_files: dict[str, str] = {}
                    if isinstance(raw_ws, dict) and raw_ws:
                        for rp, content in raw_ws.items():
                            clean_rp = _sanitize_rel_ws_path(rp)
                            ws_files[clean_rp] = str(content)
                    else:
                        ws_files = {"README.md": f"# Workspace for {tid}\n"}

                    ws_hash = _hash_ws_dict(ws_files)
                    while ws_hash in seen_hashes:
                        marker_name = "README.md" if "README.md" not in ws_files else ".task_variant"
                        ws_files[marker_name] = ws_files.get(marker_name, "") + f"\n# task={tid}\n"
                        ws_hash = _hash_ws_dict(ws_files)
                    seen_hashes.add(ws_hash)

                    _write_execution_task(stage_dir / split / "execution" / tid, skill, split, tid, fam, diff, inst, ws_files, task)

                    if split == "dev" and len(key_review_tasks) < 3:
                        key_review_tasks.append(tid)

            manifest_doc = {
                "skill_name": skill,
                "skill_pack": pack_name,
                "skill_type": skill_type,
                "eval_profile": profile,
                "goal_mode": str(opts.get("goal_mode") or "prune"),
                "min_token_reduction_pct": float(opts.get("min_token_reduction_pct") or 5.0),
                "sibling_competitors": siblings,
                "required_anchors": anchors,
                "key_review_tasks": key_review_tasks,
            }
            _write_lf(stage_dir / "manifest.json", json.dumps(manifest_doc, ensure_ascii=False, indent=2) + "\n")

            if validate is not None:
                validate(stage_dir)

            fio.remove_tree(out_ds)
            fio.move_tree(stage_dir, out_ds)
        finally:
            fio.remove_tree(stage_dir, ignore_errors=True)

        return GeneratedSuiteResult(
            skill=skill,
            datasets_dir=out_ds,
            manifest_path=out_ds / "manifest.json",
            strategy_name=self.name,
            metadata={
                "profile": profile,
                "skill_type": skill_type,
                "dev_execution_count": len(dev_exec),
                "holdout_execution_count": len(holdout_exec),
                "dev_trigger_count": len(dev_trig),
                "holdout_trigger_count": len(holdout_trig),
                "required_anchors": anchors,
            },
        )
