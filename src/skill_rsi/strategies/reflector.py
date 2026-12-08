"""Reflective LLM client, prompt formatters, and dev diagnostic feedback builders."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .patcher import list_editable_files

REFLECT_SYSTEM_PROMPT = """你是资深 Agent Skill 优化专家，正在执行 GEPA（Genetic-Pareto）反思式演化。
你会收到：
1. 当前父代技能的 `SKILL.md` 与可编辑的 `references/*.md`（如有）；
2. 必留词条清单、严格字符数上限（不得超过原版字符数）与单轮局部编辑预算；
3. 一小批开发集（dev）任务的真实执行反馈：包含题面（含多步指令）、失败的确定性检查项、Agent 实际回复摘要、以及工具效率低效调用明细；
4. 既往被拒绝或引发回归的失败教训（避免重复犯错）。

你的目标是在 **严格满足字符数上限且保留全部必留词条** 的前提下：
- 精准修复暴露出的失败检查项（如未遵循模式边界、违反格式或转义规范、越界修改代码等）；
- 消除导致多余工具调用（如 `--help`、重复读文件）的过度流程表述；
- 合并重复段落、精简冗长措辞，尽量在不损失能力的前提下缩短篇幅；
- 保留 YAML frontmatter（`---` 块）中的 `name` 与准确的 `description`。

重要操作约束：
- **优先使用有界局部补丁 `edits`**（不超过给定轮次编辑预算），仅修改 `SKILL.md` 或已有 `references/*.md`，严禁修改 `templates/` 或 `scripts/`；
- 每条补丁的 `target` 必须是对应文件当前全文中**唯一且精确匹配**的连续片段（含缩进与换行），删除段落时将 `replacement` 设为空字符串；
- 避免整篇重写导致本已通过的条款被误伤。

你必须仅输出合法 JSON，不要输出任何额外解释，格式如下：
{
  "diagnosis": "不超过 120 字的简体中文错因与冗余诊断",
  "changes_summary": "不超过 80 字的简体中文修改摘要",
  "edits": [
    {
      "file": "SKILL.md",
      "target": "原文中精确唯一的连续片段",
      "replacement": "替换后的文本（删除则为空字符串）"
    }
  ]
}"""

MERGE_SYSTEM_PROMPT = """你是资深 Agent Skill 优化专家，正在执行 GEPA 谱系合并（Lineage Merge）。
你会收到共同祖先（原版）与两个在帕累托前沿上互补的分支候选（分支 A 与分支 B），以及它们各自的得分与字数表现。
请结合两者的优点，输出一个兼得两者通过率优势且更精炼的新 `SKILL.md`，并严格遵守字符数上限与必留词条清单。

你必须仅输出合法 JSON，不要输出任何额外解释，格式如下：
{
  "diagnosis": "不超过 100 字的合并思路说明",
  "changes_summary": "不超过 80 字的合并摘要",
  "skill_md": "完整的合并后 SKILL.md 全文（含 YAML frontmatter）"
}"""


def parse_llm_json(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    fence_m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_m:
        text = fence_m.group(1).strip()
    else:
        brace_m = re.search(r"\{.*\}", text, re.DOTALL)
        if brace_m:
            text = brace_m.group(0).strip()
    doc = json.loads(text)
    if not isinstance(doc, dict):
        raise ValueError("反思模型输出不是 JSON 对象")

    raw_edits = doc.get("edits")
    parsed_edits: list[dict[str, str]] | None = None
    if isinstance(raw_edits, list) and len(raw_edits) > 0:
        valid_edits: list[dict[str, str]] = []
        for item in raw_edits:
            if not isinstance(item, dict):
                raise ValueError("反思模型输出 edits 元素必须为 JSON 对象")
            t_val = item.get("target")
            r_val = item.get("replacement")
            if not isinstance(t_val, str) or not t_val:
                raise ValueError("反思模型输出 edits 项缺少非空 target 字段")
            if not isinstance(r_val, str):
                raise ValueError("反思模型输出 edits 项缺少字符串 replacement 字段")
            valid_edits.append({
                "file": str(item.get("file") or "SKILL.md").strip() or "SKILL.md",
                "target": t_val,
                "replacement": r_val,
            })
        parsed_edits = valid_edits

    raw_skill_md = doc.get("skill_md")
    parsed_skill_md = raw_skill_md if isinstance(raw_skill_md, str) and raw_skill_md.strip() else None

    if parsed_edits is None and parsed_skill_md is None:
        raise ValueError("反思模型输出需包含非空 edits 列表或非空 skill_md 字段")

    return {
        "diagnosis": str(doc.get("diagnosis") or "").strip(),
        "changes_summary": str(doc.get("changes_summary") or "").strip(),
        "edits": parsed_edits,
        "skill_md": parsed_skill_md,
    }


def call_reflector_llm(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_s: int = 180,
) -> tuple[dict[str, Any], dict[str, int]]:
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_detail = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"反思模型调用失败 HTTP {exc.code}: {err_detail}") from exc

    choices = body.get("choices") or []
    if not choices:
        raise RuntimeError("反思模型返回为空")
    content = str(((choices[0].get("message") or {}).get("content")) or "")
    parsed = parse_llm_json(content)
    usage = body.get("usage") or {}
    return parsed, {
        "prompt_tokens": int(usage.get("prompt_tokens") or 0),
        "completion_tokens": int(usage.get("completion_tokens") or 0),
    }


def read_task_instruction(task_dir: Path, max_chars: int = 800) -> str:
    """Read single-step instruction.md and/or multi-step steps/*/instruction.md."""
    parts: list[str] = []
    root_inst = task_dir / "instruction.md"
    if root_inst.is_file():
        txt = root_inst.read_text(encoding="utf-8", errors="replace").strip()
        if txt:
            parts.append(txt)
    steps_dir = task_dir / "steps"
    if steps_dir.is_dir():
        for step_d in sorted(steps_dir.iterdir()):
            if not step_d.is_dir():
                continue
            step_inst = step_d / "instruction.md"
            if step_inst.is_file():
                stxt = step_inst.read_text(encoding="utf-8", errors="replace").strip()
                if stxt:
                    parts.append(f"[Step {step_d.name}] {stxt}")
    combined = "\n".join(parts).strip()
    if len(combined) > max_chars:
        return combined[:max_chars] + "..."
    return combined


def format_replies_summary(replies: list[dict[str, Any]]) -> str:
    if not replies:
        return ""
    if len(replies) == 1:
        return str(replies[-1].get("reply") or "").strip()[:800]
    per_step_cap = max(200, 1200 // len(replies))
    chunks: list[str] = []
    for idx, r in enumerate(replies, start=1):
        step_lbl = str(r.get("step") or idx)
        body = str(r.get("reply") or "").strip()
        if len(body) > per_step_cap:
            body = body[:per_step_cap] + "..."
        chunks.append(f"[step {step_lbl}] {body or '（空）'}")
    combined = "\n  ".join(chunks)
    if len(combined) > 1200:
        return combined[:1200] + "..."
    return combined


def build_diagnostic_feedback(
    summary_path: Path,
    task_names: list[str],
    suite_dir: Path,
) -> str:
    """Build rich textual feedback from deterministic contracts, replies, and tool_efficiency."""
    summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
    chunks: list[str] = []
    for tname in task_names:
        tinfo = (summary.get("tasks") or {}).get(tname)
        if not tinfo:
            continue
        trials = tinfo.get("trials") or []
        t0 = trials[0] if trials else {}
        passed = bool(t0.get("passed"))
        contracts = t0.get("contracts") or {}
        failed_contracts = [k for k, v in sorted(contracts.items()) if float(v) < 1.0]
        passed_contracts = [k for k, v in sorted(contracts.items()) if float(v) >= 1.0]

        inst_snip = read_task_instruction(suite_dir / tname)

        reply_snip = ""
        meta_p = summary_path.parent / "artifacts" / tname / "attempt-1" / "meta.json"
        if meta_p.is_file():
            try:
                meta = json.loads(meta_p.read_text(encoding="utf-8-sig"))
                replies = meta.get("replies") or []
                reply_snip = format_replies_summary(replies)
            except (OSError, ValueError, AttributeError):
                pass

        te = t0.get("tool_efficiency") or {}
        wasted_items = te.get("wasted_details") or []
        wasted_str = (
            "; ".join(f"{w['tool']}({w['rule']}:{w['target'][:40]})" for w in wasted_items[:5])
            if wasted_items
            else "无"
        )

        status_lbl = "PASS" if passed else "FAIL"
        chunks.append(
            f"### 任务 `{tname}` [{status_lbl}]\n"
            f"- 题面摘要：{inst_snip}\n"
            f"- 失败检查项：{failed_contracts or '无'}\n"
            f"- 通过检查项：{passed_contracts}\n"
            f"- 低效工具调用：{wasted_str}\n"
            f"- Agent 最终回复摘要：{reply_snip or '（无）'}"
        )
    return "\n\n".join(chunks)


def format_editable_references(skill_dir: Path, per_file_cap: int = 3000, total_cap: int = 12000) -> str:
    refs = [p for p in list_editable_files(skill_dir) if p != "SKILL.md"]
    if not refs:
        return ""
    chunks: list[str] = []
    used = 0
    for rel in refs:
        raw = (skill_dir / rel).read_text(encoding="utf-8").replace("\r\n", "\n")
        truncated = False
        if len(raw) > per_file_cap:
            raw = raw[:per_file_cap]
            truncated = True
        remain = total_cap - used
        if remain <= 0:
            chunks.append(f"--- `{rel}` ---\n（因总篇幅上限略去）")
            continue
        if len(raw) > remain:
            raw = raw[:remain]
            truncated = True
        suffix = "\n...[已截断]" if truncated else ""
        chunks.append(f"--- `{rel}` ---\n{raw}{suffix}")
        used += len(raw)
    return "\n\n".join(chunks)
