#!/usr/bin/env python3
"""GEPA (Genetic-Pareto Reflective Evolution) optimizer for skill-prune-harness.

Implements the core GEPA loop tailored to Agent Skills:
  1. Seed Pareto frontier P with a linear structural candidate (e.g. `v1-rc1`) or original skill on `dev/`.
  2. Sample parent from P weighted by per-task Pareto frontier coverage.
  3. Run/read minibatch diagnostics (failed contracts, replies, tool_efficiency).
  4. Reflective mutation via LLM to diagnose failures & prune/rewrite SKILL.md.
  5. Zero-cost static gate (total chars <= budget, all required anchors intact).
  6. Fast minibatch filter: only run full `dev/` when candidate improves on minibatch
     (or matches 100% pass with strictly fewer chars).
  7. Optional lineage-aware merge of complementary frontier candidates.
  8. Export winning candidate to `candidates/<skill>/<run-id>/` with evolution log.

Strictly reads development split (`dev/`) only; container evaluation is injected via `eval_fn`.
"""

from __future__ import annotations

import difflib
import json
import random
import re
import shutil
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from harness_core.evaluation.static_gate import check_anchors, measure_skill_text
from harness_core.evaluation.token_metrics import summary_physical_token_stats
from .protocol import OptimizedCandidateResult

EXCLUDED_DIRS = {"scripts", "evals", "__pycache__", ".git"}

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


@dataclass
class CandidateNode:
    cand_id: str
    skill_dir: Path
    parent_id: str | None
    merged_from: list[str] = field(default_factory=list)
    generation: int = 0
    total_chars: int = 0
    task_scores: dict[str, float] = field(default_factory=dict)
    overall_pass_rate: float = 0.0
    avg_cost_usd: float | None = None
    avg_physical_tokens: float = 0.0
    tool_efficiency_score: float | None = None
    summary_path: Path | None = None
    diagnosis: str = ""
    changes_summary: str = ""


def _read_skill_md(skill_dir: Path) -> str:
    return (skill_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")


def extract_frontmatter(md_text: str) -> str | None:
    """Return raw YAML frontmatter block content (excluding delimiters), or None if absent."""
    norm = md_text.replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---(?:\n|$)", norm, re.DOTALL)
    if not m:
        return None
    return m.group(1).strip()


def _copy_skill_tree(base_dir: Path, dst_dir: Path) -> None:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    for p in sorted(base_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(base_dir)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if rel.as_posix() == "CHANGELOG.md":
            continue
        out_p = dst_dir / rel
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))


def _materialize_candidate(base_dir: Path, dst_dir: Path, new_skill_md: str) -> None:
    _copy_skill_tree(base_dir, dst_dir)
    normalized = new_skill_md.replace("\r\n", "\n").rstrip() + "\n"
    (dst_dir / "SKILL.md").write_text(normalized, encoding="utf-8")


def _list_editable_files(skill_dir: Path) -> list[str]:
    """Return editable relative POSIX paths: SKILL.md and existing references/**/*.md."""
    files: list[str] = []
    if (skill_dir / "SKILL.md").is_file():
        files.append("SKILL.md")
    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        for p in sorted(refs_dir.rglob("*.md")):
            if p.is_file():
                files.append(p.relative_to(skill_dir).as_posix())
    return files


def _is_allowed_edit_path(rel_posix: str) -> bool:
    """Allow only SKILL.md or references/**/*.md, rejecting traversal or protected dirs."""
    norm = rel_posix.strip().replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm or norm.startswith("/") or ":" in norm:
        return False
    parts = [part for part in norm.split("/") if part]
    if any(part in {".", ".."} for part in parts):
        return False
    norm_clean = "/".join(parts)
    return norm_clean == "SKILL.md" or (norm_clean.startswith("references/") and norm_clean.endswith(".md"))


def _normalize_edit_path(rel_posix: str) -> str:
    norm = rel_posix.strip().replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return "/".join(part for part in norm.split("/") if part)


def apply_bounded_edits(
    base_dir: Path,
    dst_dir: Path,
    edits: list[dict[str, Any]],
    max_edits: int = 3,
) -> tuple[bool, list[str], str]:
    """Apply bounded exact-match edits to SKILL.md or existing references/**/*.md."""
    _copy_skill_tree(base_dir, dst_dir)
    if not edits:
        return False, [], "局部编辑列表为空"
    if len(edits) > max_edits:
        return False, [], f"单轮局部编辑数超预算：{len(edits)} > 上限 {max_edits}"

    file_cache: dict[str, str] = {}
    modified_files: set[str] = set()

    for idx, edit in enumerate(edits, start=1):
        if not isinstance(edit, dict):
            return False, [], f"第 {idx} 条编辑项不是对象"
        raw_file = str(edit.get("file") or "SKILL.md")
        if not _is_allowed_edit_path(raw_file):
            return False, [], f"第 {idx} 条编辑目标路径不允许：{raw_file}（仅允许 SKILL.md 与 references/**/*.md）"
        rel_path = _normalize_edit_path(raw_file)
        target_file = dst_dir / rel_path
        if not target_file.is_file():
            return False, [], f"第 {idx} 条编辑目标文件不存在：{rel_path}"

        target_raw = edit.get("target")
        replacement_raw = edit.get("replacement")
        if not isinstance(target_raw, str) or not target_raw:
            return False, [], f"第 {idx} 条编辑缺少非空 target"
        if not isinstance(replacement_raw, str):
            return False, [], f"第 {idx} 条编辑缺少字符串 replacement"

        target_txt = target_raw.replace("\r\n", "\n").replace("\r", "\n")
        repl_txt = replacement_raw.replace("\r\n", "\n").replace("\r", "\n")

        if rel_path not in file_cache:
            file_cache[rel_path] = target_file.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
        cur_txt = file_cache[rel_path]
        hits = cur_txt.count(target_txt)
        if hits == 0:
            return False, [], f"第 {idx} 条编辑在 {rel_path} 中未找到匹配 target"
        if hits > 1:
            return False, [], f"第 {idx} 条编辑在 {rel_path} 中匹配到 {hits} 处（不唯一）"
        file_cache[rel_path] = cur_txt.replace(target_txt, repl_txt, 1)
        modified_files.add(rel_path)

    for rel_path in modified_files:
        out_file = dst_dir / rel_path
        out_file.write_text(file_cache[rel_path].rstrip() + "\n", encoding="utf-8")

    return True, sorted(modified_files), ""


def validate_candidate_static_gate(
    cand_dir: Path,
    orig_dir: Path,
    required_anchors: list[str],
    locked_frontmatter: str | None = None,
) -> tuple[bool, int, int, list[str], str]:
    """Run in-process static gate check (incl. broken template Step headings & optional frontmatter lock)."""
    base_stats = measure_skill_text(orig_dir)
    cand_stats = measure_skill_text(cand_dir)
    base_chars = int(base_stats["total_chars"])
    cand_chars = int(cand_stats["total_chars"])
    missing = check_anchors(cand_dir, required_anchors)

    reasons: list[str] = []
    if cand_chars > base_chars:
        reasons.append(f"总字符数超限：{cand_chars} > 原版 {base_chars}（超出 {cand_chars - base_chars} 字符）")
    if missing:
        reasons.append(f"缺失必留词条：{missing}")
    skill_md = _read_skill_md(cand_dir)
    if not skill_md.startswith("---\n"):
        reasons.append("SKILL.md 缺少 YAML frontmatter 开头 `---`")
    elif locked_frontmatter is not None:
        cand_fm = extract_frontmatter(skill_md)
        if cand_fm is None or cand_fm != locked_frontmatter:
            reasons.append("frontmatter 与锁定基线不一致（已开启 --lock-frontmatter 保护触发边界）")
    tpl_dir = cand_dir / "templates"
    if tpl_dir.is_dir():
        refs: set[str] = set()
        for md in tpl_dir.glob("*.md"):
            for m in re.finditer(r"\bStep\s+([0-9]+[a-zA-Z]?)\b", md.read_text(encoding="utf-8")):
                refs.add(m.group(1))
        broken = [
            r
            for r in sorted(refs)
            if not re.search(rf"(?:Step\s+{re.escape(r)}\b|^#+\s*{re.escape(r)}\b)", skill_md, re.M)
        ]
        if broken:
            reasons.append(f"templates/ 反向引用的 Step {broken} 在 SKILL.md 中缺失")
    return (len(reasons) == 0), cand_chars, base_chars, missing, "；".join(reasons)


def compute_pareto_frontier(nodes: list[CandidateNode], all_tasks: list[str]) -> list[CandidateNode]:
    """Return candidates that sit on the per-task Pareto frontier (GEPA core selection)."""
    if not nodes:
        return []
    frontier_ids: set[str] = set()

    for t in all_tasks:
        best_score = max((n.task_scores.get(t, 0.0) for n in nodes), default=0.0)
        top_for_t = [n for n in nodes if n.task_scores.get(t, 0.0) >= best_score - 1e-9]
        if top_for_t:
            min_chars_among_top = min(n.total_chars for n in top_for_t)
            for n in top_for_t:
                if n.total_chars <= min_chars_among_top * 1.05 or n.overall_pass_rate >= max(x.overall_pass_rate for x in top_for_t) - 1e-9:
                    frontier_ids.add(n.cand_id)

    for a in nodes:
        dominated = False
        for b in nodes:
            if a.cand_id == b.cand_id:
                continue
            if (
                b.overall_pass_rate >= a.overall_pass_rate - 1e-9
                and b.total_chars <= a.total_chars
                and (b.overall_pass_rate > a.overall_pass_rate + 1e-9 or b.total_chars < a.total_chars)
            ):
                dominated = True
                break
        if not dominated:
            frontier_ids.add(a.cand_id)

    return [n for n in nodes if n.cand_id in frontier_ids]


def sample_pareto_parent(
    frontier: list[CandidateNode],
    all_tasks: list[str],
    rng: random.Random,
) -> CandidateNode:
    """Sample a parent candidate weighted by how many tasks it leads on the Pareto frontier."""
    if len(frontier) == 1:
        return frontier[0]
    weights: list[float] = []
    for n in frontier:
        lead_cnt = 0
        for t in all_tasks:
            best_s = max(x.task_scores.get(t, 0.0) for x in frontier)
            if n.task_scores.get(t, 0.0) >= best_s - 1e-9:
                lead_cnt += 1
        weights.append(float(lead_cnt) + 1.0)
    return rng.choices(frontier, weights=weights, k=1)[0]


def select_minibatch(
    parent: CandidateNode,
    all_tasks: list[str],
    batch_size: int,
    rng: random.Random,
) -> list[str]:
    """Prioritize failing tasks of parent, topped up with passing tasks to guard against regression."""
    failing = [t for t in all_tasks if parent.task_scores.get(t, 0.0) < 1.0]
    passing = [t for t in all_tasks if parent.task_scores.get(t, 0.0) >= 1.0]
    rng.shuffle(failing)
    rng.shuffle(passing)
    picked = failing[:batch_size]
    if len(picked) < batch_size:
        picked.extend(passing[: batch_size - len(picked)])
    return sorted(picked)


def find_complementary_merge_pair(
    frontier: list[CandidateNode],
    all_tasks: list[str],
) -> tuple[CandidateNode, CandidateNode] | None:
    """Find two frontier nodes where each beats the other on at least one task or objective."""
    if len(frontier) < 2:
        return None
    for i in range(len(frontier)):
        for j in range(i + 1, len(frontier)):
            a, b = frontier[i], frontier[j]
            a_wins_task = any(a.task_scores.get(t, 0.0) > b.task_scores.get(t, 0.0) + 1e-9 for t in all_tasks)
            b_wins_task = any(b.task_scores.get(t, 0.0) > a.task_scores.get(t, 0.0) + 1e-9 for t in all_tasks)
            if a_wins_task and b_wins_task:
                return a, b
            if (a.overall_pass_rate > b.overall_pass_rate + 1e-9 and b.total_chars < a.total_chars) or (
                b.overall_pass_rate > a.overall_pass_rate + 1e-9 and a.total_chars < b.total_chars
            ):
                return a, b
    return None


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


def _read_task_instruction(task_dir: Path, max_chars: int = 800) -> str:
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


def _format_replies_summary(replies: list[dict[str, Any]]) -> str:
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

        inst_snip = _read_task_instruction(suite_dir / tname)

        reply_snip = ""
        meta_p = summary_path.parent / "artifacts" / tname / "attempt-1" / "meta.json"
        if meta_p.is_file():
            try:
                meta = json.loads(meta_p.read_text(encoding="utf-8-sig"))
                replies = meta.get("replies") or []
                reply_snip = _format_replies_summary(replies)
            except Exception:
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
            f"- 失败检查项：{failed_contracts if failed_contracts else '无'}\n"
            f"- 通过检查项：{passed_contracts}\n"
            f"- 低效工具调用：{wasted_str}\n"
            f"- Agent 最终回复摘要：{reply_snip or '（无）'}"
        )
    return "\n\n".join(chunks)


def pick_best_candidate(nodes: list[CandidateNode]) -> CandidateNode:
    """Pick best candidate: highest pass rate -> lowest avg physical tokens -> shortest chars -> lowest cost."""
    def _key(n: CandidateNode) -> tuple[float, float, int, float]:
        cost = n.avg_cost_usd if n.avg_cost_usd is not None else 999.0
        phys = n.avg_physical_tokens if n.avg_physical_tokens > 0 else float("inf")
        return (-n.overall_pass_rate, phys, n.total_chars, cost)

    return min(nodes, key=_key)


def _extract_avg_physical_tokens(summary: dict[str, Any]) -> float:
    avg_val = summary_physical_token_stats(summary).get("avg_physical_tokens")
    return float(avg_val) if avg_val is not None else 0.0


def _format_editable_references(skill_dir: Path, per_file_cap: int = 3000, total_cap: int = 12000) -> str:
    refs = [p for p in _list_editable_files(skill_dir) if p != "SKILL.md"]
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


def run_gepa_evolution(
    skill_name: str,
    orig_dir: Path,
    dev_exec_suite: Path,
    required_anchors: list[str],
    work_dir: Path,
    out_cand_dir: Path,
    run_id: str,
    reflect_model: str,
    base_url: str,
    api_key: str,
    seed_cand_dir: Path | None = None,
    max_rounds: int = 4,
    minibatch_size: int = 2,
    concurrent: int = 4,
    seed: int = 42,
    seed_summary_path: Path | None = None,
    diagnosis_path: Path | None = None,
    lock_frontmatter: bool = True,
    max_edits: int = 3,
    eval_kwargs: dict[str, Any] | None = None,
    eval_fn: Any = None,
    reflect_fn: Any = call_reflector_llm,
) -> dict[str, Any]:
    if eval_fn is None:
        raise ValueError("必须由上层编排器通过 eval_fn 注入开发集执行评测回调（L4 策略层禁止直接调起容器）")

    diag_doc: dict[str, Any] | None = None
    if diagnosis_path is not None and diagnosis_path.is_file():
        diag_doc = json.loads(diagnosis_path.read_text(encoding="utf-8-sig"))
        if diag_doc.get("split") != "dev":
            raise PermissionError(
                f"禁止使用非开发集诊断文件运行 GEPA: split={diag_doc.get('split')!r} ({diagnosis_path})"
            )

    rng = random.Random(seed)
    all_tasks = sorted(p.name for p in dev_exec_suite.iterdir() if p.is_dir() and (p / "task.toml").is_file())
    if not all_tasks:
        raise RuntimeError(f"开发集执行目录中未找到任务: {dev_exec_suite}")

    work_dir.mkdir(parents=True, exist_ok=True)
    jobs_dir = work_dir / "jobs"
    cands_dir = work_dir / "candidates"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    cands_dir.mkdir(parents=True, exist_ok=True)

    base_stats = measure_skill_text(orig_dir)
    base_chars = int(base_stats["total_chars"])

    seed_src_dir = seed_cand_dir if (seed_cand_dir is not None and seed_cand_dir.is_dir()) else orig_dir
    is_custom_seed = seed_src_dir != orig_dir
    seed_label = f"seed-{seed_src_dir.name}" if is_custom_seed else "seed-original"
    seed_dir = cands_dir / seed_label
    _materialize_candidate(seed_src_dir, seed_dir, _read_skill_md(seed_src_dir))

    locked_fm = extract_frontmatter(_read_skill_md(seed_dir)) if lock_frontmatter else None
    sg_seed_ok, seed_chars, _, _, sg_seed_reason = validate_candidate_static_gate(
        seed_dir, orig_dir, required_anchors, locked_frontmatter=locked_fm
    )
    if not sg_seed_ok:
        raise RuntimeError(f"初始种子候选 ({seed_src_dir}) 未通过静态门：{sg_seed_reason}")

    extra_eval_kw = dict(eval_kwargs or {})
    if seed_summary_path is not None and seed_summary_path.is_file():
        seed_sum = json.loads(seed_summary_path.read_text(encoding="utf-8-sig"))
        seed_sum_path = seed_summary_path
    else:
        seed_sum = eval_fn(
            skill_name,
            orig_dir,
            dev_exec_suite,
            seed_dir if is_custom_seed else None,
            f"{run_id}-{seed_label}",
            jobs_dir,
            None,
            concurrent,
            **extra_eval_kw,
        )
        seed_sum_path = Path(seed_sum["_summary_path"])

    seed_node = CandidateNode(
        cand_id=seed_label,
        skill_dir=seed_dir,
        parent_id=None,
        generation=0,
        total_chars=seed_chars,
        task_scores={t: float((seed_sum.get("tasks") or {}).get(t, {}).get("pass_rate", 0.0)) for t in all_tasks},
        overall_pass_rate=float(seed_sum.get("overall_pass_rate", 0.0)),
        avg_cost_usd=seed_sum.get("avg_cost_usd"),
        avg_physical_tokens=_extract_avg_physical_tokens(seed_sum),
        tool_efficiency_score=(seed_sum.get("tool_efficiency") or {}).get("score"),
        summary_path=seed_sum_path,
        diagnosis=f"初始种子（{seed_label}）",
        changes_summary="未修改",
    )

    population: list[CandidateNode] = [seed_node]
    history_log: list[dict[str, Any]] = []
    failed_hypotheses: list[str] = []
    tot_ref_prompt = 0
    tot_ref_comp = 0

    print(
        f"[GEPA_INIT] skill={skill_name} seed={seed_label} tasks={len(all_tasks)} "
        f"seed_pass={seed_node.overall_pass_rate:.1%} seed_chars={seed_chars}/{base_chars} "
        f"max_rounds={max_rounds} minibatch={minibatch_size}"
    )

    for r in range(1, max_rounds + 1):
        frontier = compute_pareto_frontier(population, all_tasks)
        cand_id = f"gen-{r:02d}"
        cand_dir = cands_dir / cand_id

        merge_pair = find_complementary_merge_pair(frontier, all_tasks) if (r >= 2 and r % 2 == 0) else None
        is_merge = merge_pair is not None

        if is_merge:
            a, b = merge_pair
            minibatch = all_tasks[:]
            parent_ref = a if a.overall_pass_rate >= b.overall_pass_rate else b
            other_seed_chars = seed_chars - len(_read_skill_md(seed_dir))
            user_prompt = (
                f"技能名称：{skill_name}\n"
                f"字符数硬上限（含配套文件，对比上游原版）：{base_chars} 字符（当前种子总字符数 {seed_chars}，其中非 SKILL.md 配套文件占 {other_seed_chars} 字符）\n"
                f"必留词条（必须全部保留）：{json.dumps(required_anchors, ensure_ascii=False)}\n\n"
                f"=== 共同祖先（{seed_node.cand_id}，通过率 {seed_node.overall_pass_rate:.1%}，总字数 {seed_node.total_chars}） ===\n"
                f"{_read_skill_md(seed_dir)}\n\n"
                f"=== 分支 A（{a.cand_id}，通过率 {a.overall_pass_rate:.1%}，总字数 {a.total_chars}，各题 {a.task_scores}） ===\n"
                f"{_read_skill_md(a.skill_dir)}\n\n"
                f"=== 分支 B（{b.cand_id}，通过率 {b.overall_pass_rate:.1%}，总字数 {b.total_chars}，各题 {b.task_scores}） ===\n"
                f"{_read_skill_md(b.skill_dir)}\n"
            )
            sys_prompt = MERGE_SYSTEM_PROMPT
            parent_ids = [a.cand_id, b.cand_id]
        else:
            parent_ref = sample_pareto_parent(frontier, all_tasks, rng)
            minibatch = select_minibatch(parent_ref, all_tasks, min(minibatch_size, len(all_tasks)), rng)
            assert parent_ref.summary_path is not None
            diag_fb = build_diagnostic_feedback(parent_ref.summary_path, minibatch, dev_exec_suite)
            prior_fail_txt = "\n".join(f"- {h}" for h in failed_hypotheses[-5:]) if failed_hypotheses else "无"
            other_chars = parent_ref.total_chars - len(_read_skill_md(parent_ref.skill_dir))
            soft_cap_total = min(int(base_chars * 0.85), max(seed_chars, int(base_chars * 0.55)))
            target_chars_hint = max(1200, soft_cap_total - other_chars)
            fm_guard = "、保留原有 YAML frontmatter 块（严禁改动 name 与 description）" if locked_fm else ""
            editable_files = _list_editable_files(parent_ref.skill_dir)
            refs_section = _format_editable_references(parent_ref.skill_dir)
            refs_block = (
                f"\n=== 可编辑参考文档（references/*.md） ===\n{refs_section}\n"
                if refs_section
                else ""
            )
            user_prompt = (
                f"技能名称：{skill_name}\n"
                f"当前父代：{parent_ref.cand_id}（全量 dev 通过率 {parent_ref.overall_pass_rate:.1%}，总字符数 {parent_ref.total_chars}，原版上限 {base_chars}）\n"
                f"硬性限制：改写后总字符数不得超过 {base_chars}（当前配套非 SKILL.md 文件占 {other_chars} 字符，建议 SKILL.md 控制在 {target_chars_hint} 字符以内，保留已有的按需加载条件{fm_guard}并精准修好错题）；\n"
                f"单轮编辑预算：优先输出 `edits` 局部补丁列表（最多 {max_edits} 处），可编辑文件：{json.dumps(editable_files, ensure_ascii=False)}；\n"
                f"必留词条（必须全部出现在文本中）：{json.dumps(required_anchors, ensure_ascii=False)}\n\n"
                f"=== 既往失败教训（避免重复犯错） ===\n{prior_fail_txt}\n\n"
                f"=== 当前父代 SKILL.md ===\n{_read_skill_md(parent_ref.skill_dir)}\n"
                f"{refs_block}\n"
                f"=== 本轮抽样 Minibatch 诊断反馈（{minibatch}） ===\n{diag_fb}\n"
            )
            sys_prompt = REFLECT_SYSTEM_PROMPT
            parent_ids = [parent_ref.cand_id]

        try:
            ref_out, ref_tok = reflect_fn(base_url, api_key, reflect_model, sys_prompt, user_prompt)
            tot_ref_prompt += ref_tok["prompt_tokens"]
            tot_ref_comp += ref_tok["completion_tokens"]
        except Exception as exc:
            msg = f"轮次 {r} 反思生成异常：{exc}"
            failed_hypotheses.append(msg)
            history_log.append({"round": r, "cand_id": cand_id, "status": "reflect_error", "reason": str(exc)})
            print(f"[GEPA_R{r}] REFLECT_ERROR: {exc}")
            continue

        edits_list = ref_out.get("edits")
        edit_mode = "patch" if edits_list else "full"
        modified_files: list[str] = ["SKILL.md"]
        if edits_list:
            patch_ok, modified_files, patch_reason = apply_bounded_edits(
                parent_ref.skill_dir, cand_dir, edits_list, max_edits=max_edits
            )
            if not patch_ok:
                failed_hypotheses.append(f"{cand_id} 局部补丁应用失败：{patch_reason}")
                history_log.append({
                    "round": r,
                    "cand_id": cand_id,
                    "parent": parent_ids,
                    "mode": "merge" if is_merge else "mutate",
                    "edit_mode": edit_mode,
                    "status": "rejected_patch_error",
                    "reason": patch_reason,
                    "diagnosis": ref_out["diagnosis"],
                    "changes_summary": ref_out["changes_summary"],
                })
                print(f"[GEPA_R{r}] REJECTED_PATCH_ERROR ({cand_id}): {patch_reason}")
                continue
        else:
            _materialize_candidate(parent_ref.skill_dir, cand_dir, str(ref_out["skill_md"]))

        sg_ok, c_chars, _, missing, sg_reason = validate_candidate_static_gate(
            cand_dir, orig_dir, required_anchors, locked_frontmatter=locked_fm
        )
        if not sg_ok:
            failed_hypotheses.append(f"{cand_id} 未过静态门：{sg_reason}")
            history_log.append({
                "round": r,
                "cand_id": cand_id,
                "parent": parent_ids,
                "mode": "merge" if is_merge else "mutate",
                "edit_mode": edit_mode,
                "modified_files": modified_files,
                "status": "rejected_static_gate",
                "chars": c_chars,
                "reason": sg_reason,
                "diagnosis": ref_out["diagnosis"],
                "changes_summary": ref_out["changes_summary"],
            })
            print(f"[GEPA_R{r}] REJECTED_STATIC_GATE ({cand_id}): {sg_reason}")
            continue

        if not is_merge and len(minibatch) < len(all_tasks):
            mb_sum = eval_fn(
                skill_name,
                orig_dir,
                dev_exec_suite,
                cand_dir,
                f"{run_id}-{cand_id}-mb",
                jobs_dir,
                minibatch,
                min(concurrent, len(minibatch)),
                **extra_eval_kw,
            )
            parent_mb_score = sum(parent_ref.task_scores.get(t, 0.0) for t in minibatch) / len(minibatch)
            cand_mb_score = float(mb_sum.get("overall_pass_rate", 0.0))
            improved = cand_mb_score > parent_mb_score + 1e-9
            shorter_at_perfect = (cand_mb_score >= 1.0 and parent_mb_score >= 1.0 and c_chars < parent_ref.total_chars)
            if not (improved or shorter_at_perfect):
                msg = (
                    f"{cand_id} 在 minibatch {minibatch} 未提升（{parent_mb_score:.1%} -> {cand_mb_score:.1%}，"
                    f"字数 {parent_ref.total_chars} -> {c_chars}）；改动：{ref_out['changes_summary']}"
                )
                failed_hypotheses.append(msg)
                history_log.append({
                    "round": r,
                    "cand_id": cand_id,
                    "parent": parent_ids,
                    "mode": "mutate",
                    "edit_mode": edit_mode,
                    "modified_files": modified_files,
                    "minibatch": minibatch,
                    "status": "rejected_minibatch",
                    "parent_mb_rate": round(parent_mb_score, 4),
                    "cand_mb_rate": round(cand_mb_score, 4),
                    "chars": c_chars,
                    "diagnosis": ref_out["diagnosis"],
                    "changes_summary": ref_out["changes_summary"],
                })
                print(f"[GEPA_R{r}] REJECTED_MINIBATCH ({cand_id}): {parent_mb_score:.1%} -> {cand_mb_score:.1%}")
                continue
            print(f"[GEPA_R{r}] MINIBATCH_PASS ({cand_id}): {parent_mb_score:.1%} -> {cand_mb_score:.1%}, 晋级全量 dev")

        full_sum = eval_fn(
            skill_name,
            orig_dir,
            dev_exec_suite,
            cand_dir,
            f"{run_id}-{cand_id}-full",
            jobs_dir,
            None,
            concurrent,
            **extra_eval_kw,
        )
        full_sum_path = Path(full_sum["_summary_path"])
        node = CandidateNode(
            cand_id=cand_id,
            skill_dir=cand_dir,
            parent_id=parent_ref.cand_id,
            merged_from=parent_ids if is_merge else [],
            generation=r,
            total_chars=c_chars,
            task_scores={t: float((full_sum.get("tasks") or {}).get(t, {}).get("pass_rate", 0.0)) for t in all_tasks},
            overall_pass_rate=float(full_sum.get("overall_pass_rate", 0.0)),
            avg_cost_usd=full_sum.get("avg_cost_usd"),
            avg_physical_tokens=_extract_avg_physical_tokens(full_sum),
            tool_efficiency_score=(full_sum.get("tool_efficiency") or {}).get("score"),
            summary_path=full_sum_path,
            diagnosis=ref_out["diagnosis"],
            changes_summary=ref_out["changes_summary"],
        )
        population.append(node)

        if is_merge:
            a, b = merge_pair
            ref_scores = {t: max(a.task_scores.get(t, 0.0), b.task_scores.get(t, 0.0)) for t in all_tasks}
        else:
            ref_scores = parent_ref.task_scores
        regressed_tasks = [t for t in all_tasks if node.task_scores.get(t, 0.0) < ref_scores.get(t, 0.0) - 1e-9]
        improved_tasks = [t for t in all_tasks if node.task_scores.get(t, 0.0) > ref_scores.get(t, 0.0) + 1e-9]

        if regressed_tasks:
            reg_details: list[str] = []
            for rt in regressed_tasks:
                rt_trials = ((full_sum.get("tasks") or {}).get(rt) or {}).get("trials") or []
                rt_contracts = (rt_trials[0].get("contracts") or {}) if rt_trials else {}
                bad_c = [k for k, v in sorted(rt_contracts.items()) if float(v) < 1.0]
                reg_details.append(f"{rt}(失败项:{bad_c})" if bad_c else rt)
            failed_hypotheses.append(
                f"{cand_id} 在全量 dev 引发回归（通过率 {parent_ref.overall_pass_rate:.1%} -> {node.overall_pass_rate:.1%}；"
                f"退化题：{', '.join(reg_details)}；改进题：{improved_tasks or '无'}）；改动：{node.changes_summary}"
            )
        elif not is_merge and node.overall_pass_rate <= parent_ref.overall_pass_rate + 1e-9 and node.total_chars >= parent_ref.total_chars:
            failed_hypotheses.append(
                f"{cand_id} 在全量 dev 无净收益（通过率 {parent_ref.overall_pass_rate:.1%} -> {node.overall_pass_rate:.1%}，"
                f"字数 {parent_ref.total_chars} -> {node.total_chars}）；改动：{node.changes_summary}"
            )

        history_log.append({
            "round": r,
            "cand_id": cand_id,
            "parent": parent_ids,
            "mode": "merge" if is_merge else "mutate",
            "edit_mode": edit_mode,
            "modified_files": modified_files,
            "minibatch": minibatch,
            "status": "evaluated_full",
            "overall_pass_rate": node.overall_pass_rate,
            "chars": node.total_chars,
            "avg_cost_usd": node.avg_cost_usd,
            "tool_efficiency_score": node.tool_efficiency_score,
            "task_scores": node.task_scores,
            "regressed_tasks": regressed_tasks,
            "improved_tasks": improved_tasks,
            "diagnosis": node.diagnosis,
            "changes_summary": node.changes_summary,
        })
        print(
            f"[GEPA_R{r}] FULL_DEV ({cand_id}): pass={node.overall_pass_rate:.1%} "
            f"chars={node.total_chars}/{base_chars} cost=${node.avg_cost_usd or 0:.5f} "
            f"tool_eff={node.tool_efficiency_score}"
        )

    final_frontier = compute_pareto_frontier(population, all_tasks)
    winner = pick_best_candidate(final_frontier)

    _copy_skill_tree(winner.skill_dir, out_cand_dir)
    changelog = [
        f"# GEPA Evolution Summary (`{run_id}`)",
        "",
        f"- 目标技能：`{skill_name}`",
        f"- 初始种子：`{seed_node.cand_id}`（总字数 `{seed_chars}`，原版总字数 `{base_chars}`）",
        f"- 反思模型：`{reflect_model}`",
        f"- 胜出候选：`{winner.cand_id}`（种子通过率 `{seed_node.overall_pass_rate:.1%}` → 胜出通过率 `{winner.overall_pass_rate:.1%}`）",
        f"- 字符数：原版 `{base_chars}` / 种子 `{seed_chars}` → 胜出 `{winner.total_chars}`（相对原版 `{(winner.total_chars - base_chars) / base_chars * 100.0:+.1f}%`）",
        f"- 诊断与改动：{winner.diagnosis} / {winner.changes_summary}",
    ]
    (out_cand_dir / "CHANGELOG.md").write_text("\n".join(changelog) + "\n", encoding="utf-8")

    diff_chunks: list[str] = []
    all_editable = sorted(set(_list_editable_files(seed_dir)) | set(_list_editable_files(out_cand_dir)))
    for rel in all_editable:
        seed_f = seed_dir / rel
        win_f = out_cand_dir / rel
        old_lines = seed_f.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True) if seed_f.is_file() else []
        new_lines = win_f.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True) if win_f.is_file() else []
        file_diff = "".join(
            difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile=f"{seed_node.cand_id}/{skill_name}/{rel}",
                tofile=f"{run_id}/{skill_name}/{rel}",
            )
        )
        if file_diff:
            diff_chunks.append(file_diff)
    (work_dir / "winner.SKILL.md.diff").write_text("".join(diff_chunks), encoding="utf-8")

    trace_doc = {
        "run_id": run_id,
        "skill": skill_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "reflect_model": reflect_model,
        "max_rounds": max_rounds,
        "minibatch_size": minibatch_size,
        "max_edits": max_edits,
        "original_chars": base_chars,
        "seed": {
            "cand_id": seed_node.cand_id,
            "overall_pass_rate": seed_node.overall_pass_rate,
            "total_chars": seed_node.total_chars,
            "avg_physical_tokens": seed_node.avg_physical_tokens,
            "avg_cost_usd": seed_node.avg_cost_usd,
            "tool_efficiency_score": seed_node.tool_efficiency_score,
            "task_scores": seed_node.task_scores,
        },
        "winner": {
            "cand_id": winner.cand_id,
            "overall_pass_rate": winner.overall_pass_rate,
            "total_chars": winner.total_chars,
            "delta_chars_pct": round((winner.total_chars - base_chars) / base_chars * 100.0, 1),
            "avg_physical_tokens": winner.avg_physical_tokens,
            "avg_cost_usd": winner.avg_cost_usd,
            "tool_efficiency_score": winner.tool_efficiency_score,
            "task_scores": winner.task_scores,
            "diagnosis": winner.diagnosis,
            "changes_summary": winner.changes_summary,
        },
        "pareto_frontier": [
            {
                "cand_id": n.cand_id,
                "overall_pass_rate": n.overall_pass_rate,
                "total_chars": n.total_chars,
                "avg_physical_tokens": n.avg_physical_tokens,
                "avg_cost_usd": n.avg_cost_usd,
                "tool_efficiency_score": n.tool_efficiency_score,
            }
            for n in final_frontier
        ],
        "reflector_usage": {
            "prompt_tokens": tot_ref_prompt,
            "completion_tokens": tot_ref_comp,
        },
        "failed_hypotheses": list(failed_hypotheses),
        "history": history_log,
    }
    (work_dir / "evolution_trace.json").write_text(json.dumps(trace_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[GEPA_DONE] winner={winner.cand_id} pass={seed_node.overall_pass_rate:.1%}->{winner.overall_pass_rate:.1%} "
        f"chars={base_chars}->{winner.total_chars} out={out_cand_dir}"
    )
    return trace_doc


class GepaSkillOptimizer:
    """Built-in L4 SkillOptimizerStrategy wrapping `run_gepa_evolution`."""

    name = "builtin-gepa"

    def optimize(
        self,
        *,
        skill: str,
        orig_dir: Path,
        out_cand_dir: Path,
        revision: str,
        diagnosis_path: Path | None = None,
        seed_cand_dir: Path | None = None,
        extra: dict[str, Any] | None = None,
    ) -> OptimizedCandidateResult:
        opts = dict(extra or {})
        if diagnosis_path is not None and diagnosis_path.is_file():
            diag_doc = json.loads(diagnosis_path.read_text(encoding="utf-8-sig"))
            if diag_doc.get("split") != "dev":
                raise PermissionError(
                    f"禁止使用非开发集诊断产物优化候选技能: split={diag_doc.get('split')!r} ({diagnosis_path})"
                )
        trace = run_gepa_evolution(
            skill_name=skill,
            orig_dir=orig_dir,
            dev_exec_suite=Path(opts["dev_exec_suite"]),
            required_anchors=list(opts.get("required_anchors") or []),
            work_dir=Path(opts["work_dir"]),
            out_cand_dir=out_cand_dir,
            run_id=revision,
            reflect_model=str(opts.get("reflect_model") or "deepseek-reasoner"),
            base_url=str(opts["base_url"]),
            api_key=str(opts["api_key"]),
            seed_cand_dir=seed_cand_dir,
            max_rounds=int(opts.get("max_rounds", 4)),
            minibatch_size=int(opts.get("minibatch_size", 2)),
            concurrent=int(opts.get("concurrent", 4)),
            seed=int(opts.get("seed", 42)),
            seed_summary_path=opts.get("seed_summary_path"),
            diagnosis_path=diagnosis_path,
            lock_frontmatter=bool(opts.get("lock_frontmatter", True)),
            max_edits=int(opts.get("max_edits", 3)),
            eval_kwargs=opts.get("eval_kwargs"),
            eval_fn=opts.get("eval_fn"),
            reflect_fn=opts.get("reflect_fn") or call_reflector_llm,
        )
        return OptimizedCandidateResult(
            skill=skill,
            revision=revision,
            candidate_dir=out_cand_dir,
            strategy_name=self.name,
            changes_summary=str((trace.get("winner") or {}).get("changes_summary") or ""),
            metadata=trace,
        )
