#!/usr/bin/env python3
"""GEPA (Genetic-Pareto Reflective Evolution) optimizer for skill-prune-harness.

Implements the core GEPA loop (arXiv:2507.19457) tailored to Agent Skills:
  1. Seed Pareto frontier P with a linear structural candidate (e.g. `cand-1`) or original skill on `dev/`.
  2. Sample parent from P weighted by per-task Pareto frontier coverage.
  3. Run/read minibatch diagnostics (failed contracts, replies, tool_efficiency).
  4. Reflective mutation via LLM to diagnose failures & prune/rewrite SKILL.md.
  5. Zero-cost static gate (total chars <= original, all required anchors intact).
  6. Fast minibatch filter: only run full `dev/` when candidate improves on minibatch
     (or matches 100% pass with strictly fewer chars).
  7. Optional lineage-aware merge of complementary frontier candidates.
  8. Export winning candidate to `candidates/<skill>/<run-id>/` with evolution log.

Strictly reads `datasets/<skill>/dev/` only; never accesses `holdout/`.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from check_static_gate import check_anchors, measure_skill_text

EXCLUDED_DIRS = {"scripts", "evals", "__pycache__", ".git"}

REFLECT_SYSTEM_PROMPT = """你是资深 Agent Skill 优化专家，正在执行 GEPA（Genetic-Pareto）反思式演化。
你会收到：
1. 当前父代技能的 `SKILL.md` 全文；
2. 必留词条清单与严格字符数上限（不得超过原版字符数）；
3. 一小批开发集（dev）任务的真实执行反馈：包含失败的确定性检查项、Agent 实际回复摘要、以及工具效率低效调用明细。

你的目标是在 **严格满足字符数上限且保留全部必留词条** 的前提下：
- 精准修复暴露出的失败检查项（如未遵循模式边界、违反格式或转义规范、越界修改代码等）；
- 消除导致多余工具调用（如 `--help`、重复读文件）的过度流程表述；
- 合并重复段落、精简冗长措辞，尽量在不损失能力的前提下缩短篇幅；
- 保留 YAML frontmatter（`---` 块）中的 `name` 与准确的 `description`。

你必须仅输出合法 JSON，不要输出任何额外解释，格式如下：
{
  "diagnosis": "不超过 120 字的简体中文错因与冗余诊断",
  "changes_summary": "不超过 80 字的简体中文修改摘要",
  "skill_md": "完整的改写后 SKILL.md 全文（含 YAML frontmatter）"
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


def _materialize_candidate(base_dir: Path, dst_dir: Path, new_skill_md: str) -> None:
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
    normalized = new_skill_md.replace("\r\n", "\n").rstrip() + "\n"
    (dst_dir / "SKILL.md").write_text(normalized, encoding="utf-8")


def validate_candidate_static_gate(
    cand_dir: Path,
    orig_dir: Path,
    required_anchors: list[str],
    locked_frontmatter: str | None = None,
) -> tuple[bool, int, int, list[str], str]:
    """Run in-process Spec S-4 static gate check (incl. broken template Step headings & optional frontmatter lock)."""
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

    # 1. Per-task best performers (breaking ties by higher overall pass rate, then shorter chars)
    for t in all_tasks:
        best_score = max((n.task_scores.get(t, 0.0) for n in nodes), default=0.0)
        top_for_t = [n for n in nodes if n.task_scores.get(t, 0.0) >= best_score - 1e-9]
        if top_for_t:
            min_chars_among_top = min(n.total_chars for n in top_for_t)
            for n in top_for_t:
                if n.total_chars <= min_chars_among_top * 1.05 or n.overall_pass_rate >= max(x.overall_pass_rate for x in top_for_t) - 1e-9:
                    frontier_ids.add(n.cand_id)

    # 2. Also preserve strict non-dominated (overall_pass_rate, -total_chars) points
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
        # Give every frontier node at least weight 1.0 so specialist branches stay alive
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
    fence_m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence_m:
        text = fence_m.group(1).strip()
    else:
        brace_m = re.search(r"\{.*\}", text, re.DOTALL)
        if brace_m:
            text = brace_m.group(0).strip()
    doc = json.loads(text)
    if not isinstance(doc, dict) or not isinstance(doc.get("skill_md"), str) or not doc["skill_md"].strip():
        raise ValueError("反思模型输出缺少非空 skill_md 字段")
    return {
        "diagnosis": str(doc.get("diagnosis") or "").strip(),
        "changes_summary": str(doc.get("changes_summary") or "").strip(),
        "skill_md": doc["skill_md"],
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

        inst_p = suite_dir / tname / "instruction.md"
        inst_snip = ""
        if inst_p.is_file():
            inst_snip = inst_p.read_text(encoding="utf-8", errors="replace").strip()[:500]

        reply_snip = ""
        meta_p = summary_path.parent / "artifacts" / tname / "attempt-1" / "meta.json"
        if meta_p.is_file():
            try:
                meta = json.loads(meta_p.read_text(encoding="utf-8-sig"))
                replies = meta.get("replies") or []
                if replies:
                    reply_snip = str(replies[-1].get("reply") or "").strip()[:800]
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


def evaluate_execution_subset(
    skill_name: str,
    upstream_skill_dir: Path,
    suite_dir: Path,
    skill_dir: Path | None,
    job_name: str,
    jobs_dir: Path,
    include_tasks: list[str] | None,
    concurrent: int,
    base_image: str = "skill-harness/base-agent:latest",
    container_ro_root: str = "",
    preserve_ro_subdirs: str = "",
    agent_spec: str = "preinstalled_opencode:PreinstalledOpenCode",
    model_name: str = "deepseek-compat/deepseek-flash",
    agent_aks: list[str] | None = None,
    api_base_env: str = "OPENAI_BASE_URL",
    api_key_env: str = "OPENAI_API_KEY",
    default_api_base: str = "https://api.deepseek.com/v1",
    secrets_file: str = "",
    venv_dir: str = "/srv/pilot/venv",
    price_file: str = "/srv/pilot/configs/model-prices.json",
    container_uid: int = 1000,
) -> dict[str, Any]:
    """Run Harbor execution suite on full dev or a minibatch subset."""
    script_path = Path(__file__).resolve().parent / "run_execution_suite.sh"
    cmd = [
        str(script_path),
        "--suite",
        str(suite_dir),
        "--job-name",
        job_name,
        "--skill-name",
        skill_name,
        "--upstream-skill-dir",
        str(upstream_skill_dir),
        "--base-image",
        base_image,
        "--container-ro-root",
        container_ro_root,
        "--preserve-ro-subdirs",
        preserve_ro_subdirs,
        "--agent-spec",
        agent_spec,
        "--model",
        model_name,
        "--api-base-env",
        api_base_env,
        "--api-key-env",
        api_key_env,
        "--default-api-base",
        default_api_base,
        "--secrets-file",
        secrets_file,
        "--venv-dir",
        venv_dir,
        "--price-file",
        price_file,
        "--container-uid",
        str(container_uid),
        "--attempts",
        "1",
        "--concurrent",
        str(concurrent),
        "--jobs-dir",
        str(jobs_dir),
    ]
    for ak in (agent_aks or []):
        cmd.extend(["--ak", ak])
    if skill_dir is not None:
        cmd.extend(["--skill-dir", str(skill_dir)])
    if include_tasks:
        for tid in include_tasks:
            cmd.extend(["--include-task", tid])

    proc = subprocess.run(cmd, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"run_execution_suite.sh 执行失败 (job={job_name}, rc={proc.returncode})")
    summary_path = jobs_dir / job_name / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
    summary["_summary_path"] = summary_path
    return summary


def pick_best_candidate(nodes: list[CandidateNode]) -> CandidateNode:
    """Pick best candidate: highest pass rate -> shortest chars -> lowest cost."""
    def _key(n: CandidateNode) -> tuple[float, int, float]:
        cost = n.avg_cost_usd if n.avg_cost_usd is not None else 999.0
        return (-n.overall_pass_rate, n.total_chars, cost)

    return min(nodes, key=_key)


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
    lock_frontmatter: bool = True,
    eval_kwargs: dict[str, Any] | None = None,
    eval_fn: Any = evaluate_execution_subset,
    reflect_fn: Any = call_reflector_llm,
) -> dict[str, Any]:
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

    # Step 1: Seed node (linear candidate e.g. v1-rc1 if provided, else upstream original)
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

        # Try lineage merge on even rounds >= 2 when complementary frontier pair exists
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
            user_prompt = (
                f"技能名称：{skill_name}\n"
                f"当前父代：{parent_ref.cand_id}（全量 dev 通过率 {parent_ref.overall_pass_rate:.1%}，总字符数 {parent_ref.total_chars}，原版上限 {base_chars}）\n"
                f"硬性限制：改写后总字符数不得超过 {base_chars}（当前配套非 SKILL.md 文件占 {other_chars} 字符，建议 SKILL.md 控制在 {target_chars_hint} 字符以内，保留已有的按需加载条件{fm_guard}并精准修好错题）；\n"
                f"必留词条（必须全部出现在文本中）：{json.dumps(required_anchors, ensure_ascii=False)}\n\n"
                f"=== 既往失败教训（避免重复犯错） ===\n{prior_fail_txt}\n\n"
                f"=== 当前父代 SKILL.md ===\n{_read_skill_md(parent_ref.skill_dir)}\n\n"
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

        _materialize_candidate(parent_ref.skill_dir, cand_dir, ref_out["skill_md"])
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
                "status": "rejected_static_gate",
                "chars": c_chars,
                "reason": sg_reason,
                "diagnosis": ref_out["diagnosis"],
                "changes_summary": ref_out["changes_summary"],
            })
            print(f"[GEPA_R{r}] REJECTED_STATIC_GATE ({cand_id}): {sg_reason}")
            continue

        # Fast minibatch filter (for mutation when minibatch < all_tasks)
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

        # Full dev evaluation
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
            tool_efficiency_score=(full_sum.get("tool_efficiency") or {}).get("score"),
            summary_path=full_sum_path,
            diagnosis=ref_out["diagnosis"],
            changes_summary=ref_out["changes_summary"],
        )
        population.append(node)
        history_log.append({
            "round": r,
            "cand_id": cand_id,
            "parent": parent_ids,
            "mode": "merge" if is_merge else "mutate",
            "minibatch": minibatch,
            "status": "evaluated_full",
            "overall_pass_rate": node.overall_pass_rate,
            "chars": node.total_chars,
            "avg_cost_usd": node.avg_cost_usd,
            "tool_efficiency_score": node.tool_efficiency_score,
            "task_scores": node.task_scores,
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

    # Materialize winner to out_cand_dir
    _materialize_candidate(winner.skill_dir, out_cand_dir, _read_skill_md(winner.skill_dir))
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

    diff_txt = "".join(
        difflib.unified_diff(
            _read_skill_md(seed_dir).splitlines(keepends=True),
            _read_skill_md(out_cand_dir).splitlines(keepends=True),
            fromfile=f"{seed_node.cand_id}/{skill_name}/SKILL.md",
            tofile=f"{run_id}/{skill_name}/SKILL.md",
        )
    )
    (work_dir / "winner.SKILL.md.diff").write_text(diff_txt, encoding="utf-8")

    trace_doc = {
        "run_id": run_id,
        "skill": skill_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "reflect_model": reflect_model,
        "max_rounds": max_rounds,
        "minibatch_size": minibatch_size,
        "original_chars": base_chars,
        "seed": {
            "cand_id": seed_node.cand_id,
            "overall_pass_rate": seed_node.overall_pass_rate,
            "total_chars": seed_node.total_chars,
            "avg_cost_usd": seed_node.avg_cost_usd,
            "tool_efficiency_score": seed_node.tool_efficiency_score,
            "task_scores": seed_node.task_scores,
        },
        "winner": {
            "cand_id": winner.cand_id,
            "overall_pass_rate": winner.overall_pass_rate,
            "total_chars": winner.total_chars,
            "delta_chars_pct": round((winner.total_chars - base_chars) / base_chars * 100.0, 1),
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
                "avg_cost_usd": n.avg_cost_usd,
                "tool_efficiency_score": n.tool_efficiency_score,
            }
            for n in final_frontier
        ],
        "reflector_usage": {
            "prompt_tokens": tot_ref_prompt,
            "completion_tokens": tot_ref_comp,
        },
        "history": history_log,
    }
    (work_dir / "evolution_trace.json").write_text(json.dumps(trace_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[GEPA_DONE] winner={winner.cand_id} pass={seed_node.overall_pass_rate:.1%}->{winner.overall_pass_rate:.1%} "
        f"chars={base_chars}->{winner.total_chars} out={out_cand_dir}"
    )
    return trace_doc


def main() -> int:
    parser = argparse.ArgumentParser(description="Run GEPA reflective evolution on a skill's dev execution suite.")
    parser.add_argument("--skill", required=True)
    parser.add_argument("--orig-dir", type=Path, required=True)
    parser.add_argument("--seed-cand-dir", type=Path, default=None, help="Optional linear candidate dir (e.g. v1-rc1) as evolution seed.")
    parser.add_argument("--dev-exec-suite", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--out-cand-dir", type=Path, required=True)
    parser.add_argument("--run-id", default="v1-gepa")
    parser.add_argument("--reflect-model", default="deepseek-reasoner")
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--minibatch-size", type=int, default=2)
    parser.add_argument("--concurrent", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--seed-summary", type=Path, default=None, help="Optional existing dev seed summary.json to reuse.")
    parser.add_argument("--no-lock-frontmatter", action="store_true", help="Disable YAML frontmatter immutability guard during evolution.")
    parser.add_argument("--meta-api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--meta-api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--meta-default-api-base", default="https://api.deepseek.com/v1")
    parser.add_argument("--base-image", default="skill-harness/base-agent:latest")
    parser.add_argument("--container-ro-root", default="")
    parser.add_argument("--preserve-ro-subdirs", default="")
    parser.add_argument("--agent-spec", default="preinstalled_opencode:PreinstalledOpenCode")
    parser.add_argument("--eval-model", default="deepseek-compat/deepseek-flash")
    parser.add_argument("--ak", action="append", default=[])
    parser.add_argument("--api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--default-api-base", default="https://api.deepseek.com/v1")
    parser.add_argument("--secrets-file", default="")
    parser.add_argument("--venv-dir", default="/srv/pilot/venv")
    parser.add_argument("--price-file", default="/srv/pilot/configs/model-prices.json")
    parser.add_argument("--container-uid", type=int, default=1000)
    args = parser.parse_args()

    base_url = (
        os.environ.get(args.meta_api_base_env)
        or os.environ.get("OPENAI_BASE_URL")
        or args.meta_default_api_base
    )
    api_key = (
        os.environ.get(args.meta_api_key_env)
        or os.environ.get("OPENAI_API_KEY")
        or ""
    )
    if not base_url or not api_key:
        print(f"错误：缺少反思模型 {args.meta_api_base_env} / {args.meta_api_key_env} 环境变量。", file=sys.stderr)
        return 2

    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    anchors = list(manifest.get("required_anchors") or [])
    run_gepa_evolution(
        skill_name=args.skill,
        orig_dir=args.orig_dir,
        seed_cand_dir=args.seed_cand_dir,
        dev_exec_suite=args.dev_exec_suite,
        required_anchors=anchors,
        work_dir=args.work_dir,
        out_cand_dir=args.out_cand_dir,
        run_id=args.run_id,
        reflect_model=args.reflect_model,
        base_url=base_url,
        api_key=api_key,
        max_rounds=args.max_rounds,
        minibatch_size=args.minibatch_size,
        concurrent=args.concurrent,
        seed=args.seed,
        seed_summary_path=args.seed_summary,
        lock_frontmatter=not args.no_lock_frontmatter,
        eval_kwargs={
            "base_image": args.base_image,
            "container_ro_root": args.container_ro_root,
            "preserve_ro_subdirs": args.preserve_ro_subdirs,
            "agent_spec": args.agent_spec,
            "model_name": args.eval_model,
            "agent_aks": args.ak,
            "api_base_env": args.api_base_env,
            "api_key_env": args.api_key_env,
            "default_api_base": args.default_api_base,
            "secrets_file": args.secrets_file,
            "venv_dir": args.venv_dir,
            "price_file": args.price_file,
            "container_uid": args.container_uid,
        },
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
