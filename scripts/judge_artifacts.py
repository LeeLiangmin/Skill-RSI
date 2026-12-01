#!/usr/bin/env python3
"""Blind pairwise A/B LLM judge for holdout execution artifacts (Spec S-9).

Compares `original` vs `release` artifacts per (task, attempt) in both orders
(A=original, B=release and A=release, B=original) to eliminate position bias.
Display-only: never modifies the Spec S-6 6-rule adoption gate.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_REPLY_CHARS = 4000
MAX_DIFF_CHARS = 6000

SYSTEM_PROMPT = """你是严谨的软件工程审阅裁判。你将收到同一道任务的两个匿名候选输出（方案 A 与方案 B），包含最终回复与工作区文件变动 Diff。
请仅依据事实与任务要求，按以下 4 项标准对比两个方案的交付质量：
1. 事实准确性：陈述、诊断、代码或文档内容是否准确，有无虚假声称或错误推断。
2. 任务契合度：是否完整且准确地响应任务需求与约束，有无遗漏或越界改动。
3. 简洁无冗余：表达与改动是否精炼克制，有无凑字数、废话或无关修改。
4. 可直接落地性：产出的代码、文档或建议是否清晰、规范、可直接采用。

你必须仅输出合法 JSON，不要输出 Markdown 代码块或任何额外说明，格式如下：
{
  "winner": "A" | "B" | "tie",
  "criteria": {
    "factual_accuracy": "A" | "B" | "tie",
    "task_fit": "A" | "B" | "tie",
    "conciseness": "A" | "B" | "tie",
    "actionability": "A" | "B" | "tie"
  },
  "reason": "不超过 80 字的简体中文核心理由，指出具体差异证据"
}
若两方案实质等价或各有轻微优劣难以区分，请输出 "tie"。"""


def _truncate(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n...[已截断，原长 {len(text)} 字符]"


def _format_candidate_artifact(meta: dict[str, Any] | None) -> str:
    if meta is None:
        return "（无产物记录）"
    parts: list[str] = []
    replies = meta.get("replies") or []
    if replies:
        for r in replies:
            step = r.get("step", "main")
            body = _truncate(str(r.get("reply") or ""), MAX_REPLY_CHARS)
            label = "最终回复" if step == "main" else f"步骤 {step} 最终回复"
            parts.append(f"[{label}]\n{body}")
    else:
        parts.append("[最终回复]\n（无文本回复）")

    changed = meta.get("changed_files") or []
    if changed:
        diff_chunks: list[str] = []
        used = 0
        for cf in changed:
            p = cf.get("path", "")
            st = cf.get("status", "")
            d = str(cf.get("diff") or "").strip()
            header = f"--- 文件: {p} ({st}) ---"
            if d:
                remain = max(200, MAX_DIFF_CHARS - used)
                chunk = f"{header}\n{_truncate(d, remain)}"
            else:
                chunk = f"{header}\n（无文本差异）"
            diff_chunks.append(chunk)
            used += len(chunk)
            if used >= MAX_DIFF_CHARS:
                break
        parts.append("[文件变动 Diff]\n" + "\n\n".join(diff_chunks))
    else:
        parts.append("[文件变动 Diff]\n（无文件修改）")
    return "\n\n".join(parts)


def build_judge_user_prompt(
    task_name: str,
    instruction_text: str,
    cand_a_meta: dict[str, Any] | None,
    cand_b_meta: dict[str, Any] | None,
) -> str:
    inst = _truncate(instruction_text, 2500) if instruction_text.strip() else "（未提供原始题面，请根据任务名与输出内容评判）"
    return (
        f"任务标识：{task_name}\n\n"
        f"=== 任务要求 ===\n{inst}\n\n"
        f"=== 方案 A ===\n{_format_candidate_artifact(cand_a_meta)}\n\n"
        f"=== 方案 B ===\n{_format_candidate_artifact(cand_b_meta)}\n"
    )


def parse_judge_json(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    fence_m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_m:
        text = fence_m.group(1).strip()
    else:
        brace_m = re.search(r"\{.*\}", text, re.DOTALL)
        if brace_m:
            text = brace_m.group(0).strip()
    doc = json.loads(text)
    winner = str(doc.get("winner") or "tie").strip()
    if winner not in {"A", "B", "tie"}:
        winner = "tie"
    reason = str(doc.get("reason") or "").strip()
    criteria = doc.get("criteria") if isinstance(doc.get("criteria"), dict) else {}
    return {"winner": winner, "criteria": criteria, "reason": reason}


def reconcile_pairwise_orders(
    forward_winner_ab: str,
    reverse_winner_ab: str,
) -> tuple[str, bool, float]:
    """Map forward (A=orig, B=rel) and reverse (A=rel, B=orig) verdicts into final outcome.

    Returns (final_winner in {'release','original','tie'}, position_consistent, pair_score).
    """
    fwd_map = {"A": "original", "B": "release", "tie": "tie"}
    rev_map = {"A": "release", "B": "original", "tie": "tie"}
    fwd_arm = fwd_map.get(forward_winner_ab, "tie")
    rev_arm = rev_map.get(reverse_winner_ab, "tie")
    consistent = fwd_arm == rev_arm
    if fwd_arm == "release" and rev_arm == "release":
        return "release", True, 100.0
    if fwd_arm == "original" and rev_arm == "original":
        return "original", True, 0.0
    return "tie", consistent, 50.0


def call_openai_compatible_judge(
    base_url: str,
    api_key: str,
    model: str,
    user_prompt: str,
    timeout_s: int = 120,
) -> tuple[dict[str, Any], dict[str, int]]:
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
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
        raise RuntimeError(f"裁判模型请求失败 HTTP {exc.code}: {err_detail}") from exc

    choices = body.get("choices") or []
    if not choices:
        raise RuntimeError("裁判模型返回为空（缺少 choices）")
    content = str(((choices[0].get("message") or {}).get("content")) or "")
    parsed = parse_judge_json(content)

    usage = body.get("usage") or {}
    prompt_tok = int(usage.get("prompt_tokens") or 0)
    cached_tok = int(
        usage.get("prompt_cache_hit_tokens")
        or ((usage.get("prompt_tokens_details") or {}).get("cached_tokens"))
        or 0
    )
    comp_tok = int(usage.get("completion_tokens") or 0)
    return parsed, {
        "prompt_tokens": prompt_tok,
        "cached_tokens": min(cached_tok, prompt_tok),
        "completion_tokens": comp_tok,
    }


def _load_meta(summary_path: Path, task_name: str, attempt: int) -> dict[str, Any] | None:
    meta_p = summary_path.parent / "artifacts" / task_name / f"attempt-{attempt}" / "meta.json"
    if not meta_p.is_file():
        return None
    try:
        return json.loads(meta_p.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def _load_instruction(suite_dir: Path | None, task_name: str) -> str:
    if suite_dir is None:
        return ""
    inst_p = suite_dir / task_name / "instruction.md"
    if not inst_p.is_file():
        return ""
    return inst_p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


def judge_holdout_pair(
    orig_summary_path: Path,
    rel_summary_path: Path,
    suite_dir: Path | None,
    model: str,
    base_url: str,
    api_key: str,
    max_attempts: int = 3,
    price_book: dict[str, dict[str, float]] | None = None,
    call_fn: Any = call_openai_compatible_judge,
) -> dict[str, Any]:
    ex_b = json.loads(orig_summary_path.read_text(encoding="utf-8-sig"))
    ex_c = json.loads(rel_summary_path.read_text(encoding="utf-8-sig"))
    all_tasks = sorted(set(ex_b.get("tasks") or {}) & set(ex_c.get("tasks") or {}))

    pairs: list[dict[str, Any]] = []
    tot_prompt = 0
    tot_cached = 0
    tot_comp = 0

    for tname in all_tasks:
        bt = ex_b["tasks"][tname]
        ct = ex_c["tasks"][tname]
        n_att = min(int(bt.get("attempts", 0)), int(ct.get("attempts", 0)), max_attempts)
        inst_txt = _load_instruction(suite_dir, tname)
        for att in range(1, n_att + 1):
            m_orig = _load_meta(orig_summary_path, tname, att)
            m_rel = _load_meta(rel_summary_path, tname, att)
            if m_orig is None and m_rel is None:
                continue

            fwd_prompt = build_judge_user_prompt(tname, inst_txt, m_orig, m_rel)
            rev_prompt = build_judge_user_prompt(tname, inst_txt, m_rel, m_orig)

            fwd_res, fwd_tok = call_fn(base_url, api_key, model, fwd_prompt)
            rev_res, rev_tok = call_fn(base_url, api_key, model, rev_prompt)

            tot_prompt += fwd_tok["prompt_tokens"] + rev_tok["prompt_tokens"]
            tot_cached += fwd_tok["cached_tokens"] + rev_tok["cached_tokens"]
            tot_comp += fwd_tok["completion_tokens"] + rev_tok["completion_tokens"]

            final_winner, consistent, score = reconcile_pairwise_orders(fwd_res["winner"], rev_res["winner"])
            reason = fwd_res["reason"] if consistent else f"正反顺序结论不一致记为平局（正序：{fwd_res['reason']}；反序：{rev_res['reason']}）"
            pairs.append({
                "task": tname,
                "attempt": att,
                "forward_ab": fwd_res["winner"],
                "reverse_ab": rev_res["winner"],
                "position_consistent": consistent,
                "winner": final_winner,
                "score": score,
                "reason": reason,
            })

    total = len(pairs)
    rel_wins = sum(1 for p in pairs if p["winner"] == "release")
    ties = sum(1 for p in pairs if p["winner"] == "tie")
    orig_wins = sum(1 for p in pairs if p["winner"] == "original")
    consistent_cnt = sum(1 for p in pairs if p["position_consistent"])
    quality_score = round((rel_wins * 100.0 + ties * 50.0) / total, 1) if total > 0 else None

    cost_usd: float | None = None
    if price_book and model in price_book:
        pr = price_book[model]
        uncached = max(0, tot_prompt - tot_cached)
        cost_usd = round(
            (
                uncached * pr["input_per_mtok"]
                + tot_cached * pr["cached_input_per_mtok"]
                + tot_comp * pr["output_per_mtok"]
            )
            / 1_000_000.0,
            6,
        )

    return {
        "protocol": "blind_pairwise_ab_swapped",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "judge_model": model,
        "baseline_score": 50.0,
        "quality_score": quality_score,
        "delta_vs_baseline": round(quality_score - 50.0, 1) if quality_score is not None else None,
        "total_pairs": total,
        "release_wins": rel_wins,
        "ties": ties,
        "original_wins": orig_wins,
        "position_consistent_pairs": consistent_cnt,
        "usage": {
            "prompt_tokens": tot_prompt,
            "cached_tokens": tot_cached,
            "completion_tokens": tot_comp,
            "cost_usd": cost_usd,
        },
        "pairs": pairs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run blind pairwise A/B LLM judge on holdout execution artifacts.")
    parser.add_argument("--holdout-exec-orig", type=Path, required=True)
    parser.add_argument("--holdout-exec-rel", type=Path, required=True)
    parser.add_argument("--suite-dir", type=Path, default=None)
    parser.add_argument("--model", default="deepseek-reasoner", help="Judge model name (default: deepseek-reasoner)")
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--price-file", type=Path, default=None)
    parser.add_argument("--api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--default-api-base", default="https://api.deepseek.com/v1")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    base_url = (
        os.environ.get(args.api_base_env, "").strip()
        or os.environ.get("OPENAI_BASE_URL", "").strip()
        or args.default_api_base
    )
    api_key = (
        os.environ.get(args.api_key_env, "").strip()
        or os.environ.get("OPENAI_API_KEY", "").strip()
    )
    if not base_url or not api_key:
        print(f"错误：缺少 {args.api_base_env} / {args.api_key_env} 环境变量。", file=sys.stderr)
        return 2

    price_book = None
    if args.price_file and args.price_file.is_file():
        price_book = json.loads(args.price_file.read_text(encoding="utf-8-sig"))

    result = judge_holdout_pair(
        orig_summary_path=args.holdout_exec_orig,
        rel_summary_path=args.holdout_exec_rel,
        suite_dir=args.suite_dir,
        model=args.model,
        base_url=base_url,
        api_key=api_key,
        max_attempts=args.max_attempts,
        price_book=price_book,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[JUDGE_DONE] model={result['judge_model']} pairs={result['total_pairs']} "
        f"release_wins={result['release_wins']} ties={result['ties']} original_wins={result['original_wins']} "
        f"quality_score={result['quality_score']} (consistent={result['position_consistent_pairs']}/{result['total_pairs']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
