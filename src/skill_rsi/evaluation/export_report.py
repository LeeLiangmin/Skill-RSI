#!/usr/bin/env python3
"""Generate a standardized holdout review package under exports/<skill>/<version>/."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from skill_rsi.core.defaults import DEFAULT_SUBJECT_MODEL
from skill_rsi.core.fs import safe_copytree, safe_rmtree, win_long_path

from .token_metrics import compute_physical_token_comparison, get_trial_physical_tokens, summary_physical_token_stats


def sha256_tree(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel.startswith("scripts/"):
            continue
        raw = p.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
        h.update(rel.encode("utf-8") + b"\0" + raw + b"\0")
    return h.hexdigest()


def count_text_chars(root: Path) -> dict[str, int]:
    out: dict[str, int] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel.startswith("scripts/"):
            continue
        text = p.read_text(encoding="utf-8").replace("\r\n", "\n")
        out[rel] = len(text)
    return out


def avg_tokens(summary: dict[str, Any]) -> dict[str, float]:
    trials = [t for task in (summary.get("tasks") or {}).values() for t in (task.get("trials") or []) if t.get("tokens_ok", True)]
    valid_phys = [v for v in (get_trial_physical_tokens(t) for t in trials) if v is not None]
    if not trials:
        return {
            "physical_total_tokens": 0.0,
            "uncached_in": 0.0,
            "cached_in": 0.0,
            "output_tokens": 0.0,
            "elapsed_s": 0.0,
        }
    n = len(trials)
    el = [t["elapsed_s"] for t in trials if t.get("elapsed_s") is not None]
    return {
        "physical_total_tokens": (sum(valid_phys) / len(valid_phys)) if valid_phys else 0.0,
        "uncached_in": sum(float(t.get("uncached_in") or 0) for t in trials) / n,
        "cached_in": sum(float(t.get("cached_in") or 0) for t in trials) / n,
        "output_tokens": sum(float(t.get("output_tokens") or 0) for t in trials) / n,
        "elapsed_s": sum(el) / len(el) if el else 0.0,
    }


def pct_delta(new: float, old: float) -> str:
    if old == 0:
        return "N/A"
    d = (new - old) / old * 100.0
    return f"{d:+.1f}%"


def format_pass_delta(new_s: dict[str, Any], old_s: dict[str, Any]) -> str:
    diff_trials = int(new_s["total_passed"]) - int(old_s["total_passed"])
    pp = (float(new_s["overall_pass_rate"]) - float(old_s["overall_pass_rate"])) * 100.0
    if abs(diff_trials) <= 1:
        return f"{pp:+.1f} pp（±1 次采样波动范围内持平）"
    return f"{pp:+.1f} pp"


def _aggregate_contracts(summary: dict[str, Any]) -> tuple[int, int]:
    passed = 0
    total = 0
    for cname, cinfo in (summary.get("contracts") or {}).items():
        if cname == "skill_activated":
            continue
        passed += int(cinfo.get("passed", 0))
        total += int(cinfo.get("total", 0))
    return passed, total


def _pct_delta_num(new: float | None, old: float | None) -> float | None:
    if new is None or old is None or old == 0:
        return None
    return round((new - old) / old * 100.0, 1)


def build_scorecard(
    tr_b: dict[str, Any],
    tr_c: dict[str, Any],
    ex_b: dict[str, Any],
    ex_c: dict[str, Any],
    base_total: int,
    cand_total: int,
    tok_b: dict[str, float],
    tok_c: dict[str, float],
    judge_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build independent factual scorecard (display only)."""
    tr_b_score = round(float(tr_b["overall_pass_rate"]) * 100.0, 1)
    tr_c_score = round(float(tr_c["overall_pass_rate"]) * 100.0, 1)
    tr_b_fn = int(((tr_b.get("contracts") or {}).get("false_negative") or {}).get("passed", 0))
    tr_c_fn = int(((tr_c.get("contracts") or {}).get("false_negative") or {}).get("passed", 0))
    tr_b_fp = int(((tr_b.get("contracts") or {}).get("false_positive") or {}).get("passed", 0))
    tr_c_fp = int(((tr_c.get("contracts") or {}).get("false_positive") or {}).get("passed", 0))

    ex_b_score = round(float(ex_b["overall_pass_rate"]) * 100.0, 1)
    ex_c_score = round(float(ex_c["overall_pass_rate"]) * 100.0, 1)
    cb_pass, cb_tot = _aggregate_contracts(ex_b)
    cc_pass, cc_tot = _aggregate_contracts(ex_c)

    te_b = ex_b.get("tool_efficiency")
    te_c = ex_c.get("tool_efficiency")
    te_b_score = te_b.get("score") if isinstance(te_b, dict) else None
    te_c_score = te_c.get("score") if isinstance(te_c, dict) else None
    te_delta = round(te_c_score - te_b_score, 1) if (te_b_score is not None and te_c_score is not None) else None

    tok_cmp = compute_physical_token_comparison(ex_c, ex_b)

    return {
        "trigger": {
            "original_score": tr_b_score,
            "release_score": tr_c_score,
            "delta_points": round(tr_c_score - tr_b_score, 1),
            "original_passed": int(tr_b["total_passed"]),
            "original_total": int(tr_b["total_trials"]),
            "release_passed": int(tr_c["total_passed"]),
            "release_total": int(tr_c["total_trials"]),
            "original_false_negative": tr_b_fn,
            "release_false_negative": tr_c_fn,
            "original_false_positive": tr_b_fp,
            "release_false_positive": tr_c_fp,
        },
        "execution": {
            "original_score": ex_b_score,
            "release_score": ex_c_score,
            "delta_points": round(ex_c_score - ex_b_score, 1),
            "original_passed": int(ex_b["total_passed"]),
            "original_total": int(ex_b["total_trials"]),
            "release_passed": int(ex_c["total_passed"]),
            "release_total": int(ex_c["total_trials"]),
            "original_contracts_passed": cb_pass,
            "original_contracts_total": cb_tot,
            "release_contracts_passed": cc_pass,
            "release_contracts_total": cc_tot,
        },
        "tool_efficiency": {
            "original_score": te_b_score,
            "release_score": te_c_score,
            "delta_points": te_delta,
            "original_productive": te_b.get("productive_calls") if isinstance(te_b, dict) else None,
            "original_scored": te_b.get("scored_calls") if isinstance(te_b, dict) else None,
            "original_wasted": te_b.get("wasted_calls") if isinstance(te_b, dict) else None,
            "original_wasted_by_rule": te_b.get("wasted_by_rule") if isinstance(te_b, dict) else {},
            "release_productive": te_c.get("productive_calls") if isinstance(te_c, dict) else None,
            "release_scored": te_c.get("scored_calls") if isinstance(te_c, dict) else None,
            "release_wasted": te_c.get("wasted_calls") if isinstance(te_c, dict) else None,
            "release_wasted_by_rule": te_c.get("wasted_by_rule") if isinstance(te_c, dict) else {},
        },
        "artifact_quality_judge": (
            {
                "protocol": judge_doc.get("protocol", "blind_pairwise_ab_swapped"),
                "judge_model": judge_doc.get("judge_model"),
                "baseline_score": float(judge_doc.get("baseline_score", 50.0)),
                "release_score": judge_doc.get("quality_score"),
                "delta_points": judge_doc.get("delta_vs_baseline"),
                "total_pairs": int(judge_doc.get("total_pairs", 0)),
                "release_wins": int(judge_doc.get("release_wins", 0)),
                "ties": int(judge_doc.get("ties", 0)),
                "original_wins": int(judge_doc.get("original_wins", 0)),
                "position_consistent_pairs": int(judge_doc.get("position_consistent_pairs", 0)),
                "judge_cost_usd": (judge_doc.get("usage") or {}).get("cost_usd"),
            }
            if isinstance(judge_doc, dict)
            else None
        ),
        "cost_and_volume": {
            "chars_delta_pct": _pct_delta_num(float(cand_total), float(base_total)),
            "physical_token_reduction_total_pct": tok_cmp["delta_total_pct"],
            "physical_token_reduction_task_avg_pct": tok_cmp["delta_task_avg_pct"],
            "avg_physical_tokens_delta_pct": _pct_delta_num(
                tok_cmp["cand_avg_physical_tokens"], tok_cmp["base_avg_physical_tokens"]
            ),
            "avg_cost_delta_pct": _pct_delta_num(ex_c.get("avg_cost_usd"), ex_b.get("avg_cost_usd")),
            "avg_elapsed_delta_pct": _pct_delta_num(tok_c.get("elapsed_s"), tok_b.get("elapsed_s")),
        },
    }


def render_scorecard_lines(
    scorecard: dict[str, Any],
    ex_b: dict[str, Any],
    ex_c: dict[str, Any],
    judge_doc: dict[str, Any] | None = None,
) -> list[str]:
    """Render independent factual scorecard section for REPORT.md."""
    tr = scorecard["trigger"]
    ex = scorecard["execution"]
    te = scorecard["tool_efficiency"]
    aq = scorecard.get("artifact_quality_judge")
    cv = scorecard["cost_and_volume"]

    lines: list[str] = []
    lines.append("## 1. 分项得分卡（展示型，不替代 6 项准入条件）")
    lines.append("")
    lines.append("各项指标均基于确定性事实计数独立列示，不做人工加权合成。")
    lines.append("")
    lines.append("| 分项 | 原版基线（`original`） | 冻结版本（`release`） | 变化 | 事实依据 |")
    lines.append("| --- | --- | --- | --- | --- |")

    tr_ev = (
        f"原版 {tr['original_passed']}/{tr['original_total']}（漏触 {tr['original_false_negative']}、误触 {tr['original_false_positive']}）；"
        f"冻结 {tr['release_passed']}/{tr['release_total']}（漏触 {tr['release_false_negative']}、误触 {tr['release_false_positive']}）"
    )
    lines.append(
        f"| 触发分（0～100） | {tr['original_score']:.1f} | {tr['release_score']:.1f} | {tr['delta_points']:+.1f} | {tr_ev} |"
    )

    ex_ev = (
        f"整题 {ex['original_passed']}/{ex['original_total']} → {ex['release_passed']}/{ex['release_total']}；"
        f"检查项合计 {ex['original_contracts_passed']}/{ex['original_contracts_total']} → "
        f"{ex['release_contracts_passed']}/{ex['release_contracts_total']}"
    )
    lines.append(
        f"| 执行分（0～100） | {ex['original_score']:.1f} | {ex['release_score']:.1f} | {ex['delta_points']:+.1f} | {ex_ev} |"
    )

    if te["original_score"] is not None and te["release_score"] is not None:
        te_ev = (
            f"有效/计分调用 {te['original_productive']}/{te['original_scored']}（低效 {te['original_wasted']}） → "
            f"{te['release_productive']}/{te['release_scored']}（低效 {te['release_wasted']}）"
        )
        lines.append(
            f"| 工具效率分（0～100） | {te['original_score']:.1f} | {te['release_score']:.1f} | {te['delta_points']:+.1f} | {te_ev} |"
        )
    else:
        lines.append("| 工具效率分（0～100） | 未采集（N/A） | 未采集（N/A） | N/A | 历史 `summary.json` 未包含轨迹工具效率统计 |")

    if aq is not None and aq.get("release_score") is not None:
        aq_ev = (
            f"冻结胜 {aq['release_wins']} / 平 {aq['ties']} / 原版胜 {aq['original_wins']}（共 {aq['total_pairs']} 对，"
            f"正反序一致 {aq['position_consistent_pairs']}/{aq['total_pairs']}，裁判 `{aq['judge_model']}`）"
        )
        lines.append(
            f"| 产物质量分（双盲 A/B，基准 50） | {aq['baseline_score']:.1f} | {aq['release_score']:.1f} | {aq['delta_points']:+.1f} | {aq_ev} |"
        )
    else:
        lines.append("| 产物质量分（双盲 A/B，可选） | 未运行 | 未运行 | N/A | 可按需运行 `skill-rsi judge` 生成正反序双盲对比 |")

    def _fmt_pct(v: float | None) -> str:
        return f"{v:+.1f}%" if v is not None else "N/A"

    tok_red_s = (
        f"总降幅 {cv['physical_token_reduction_total_pct']:+.1f}% / 单题均值 {cv['physical_token_reduction_task_avg_pct']:+.1f}%"
        if cv.get("physical_token_reduction_total_pct") is not None and cv.get("physical_token_reduction_task_avg_pct") is not None
        else "N/A"
    )
    cv_ev = (
        f"字符数 {_fmt_pct(cv['chars_delta_pct'])}、物理总 Token（{tok_red_s}）、"
        f"平均耗时 {_fmt_pct(cv['avg_elapsed_delta_pct'])}（参考均价 {_fmt_pct(cv['avg_cost_delta_pct'])}）"
    )
    lines.append(f"| 体积与物理 Token 变化 | 基线 | 相对变化 | {cv_ev} | 客观资源变化不折算进百分制 |")

    orig_wasted = (ex_b.get("tool_efficiency") or {}).get("wasted_examples") or []
    rel_wasted = (ex_c.get("tool_efficiency") or {}).get("wasted_examples") or []
    if orig_wasted or rel_wasted:
        lines.append("")
        lines.append("低效调用明细（最多各展示前 10 条）：")
        for label, items in (("原版基线", orig_wasted), ("冻结版本", rel_wasted)):
            if not items:
                lines.append(f"- {label}：无低效调用。")
                continue
            lines.append(f"- {label}（共 {len(items)} 条）：")
            for w in items[:10]:
                lines.append(f"  - `{w['task']}` 试次 {w['attempt']} · `{w['tool']}`（`{w['rule']}`）：`{w['target']}`")

    judge_pairs = (judge_doc or {}).get("pairs") or []
    if judge_pairs:
        winner_zh = {"release": "冻结版胜", "original": "原版胜", "tie": "平局"}
        lines.append("")
        lines.append("双盲产物质量评审逐对明细：")
        lines.append("")
        lines.append("| 任务 | 试次 | 判定 | 正反序一致 | 裁判核心理由 |")
        lines.append("| --- | --- | --- | --- | --- |")
        for p in judge_pairs:
            cons_txt = "一致" if p.get("position_consistent") else "不一致（记平局）"
            reason_clean = str(p.get("reason") or "").replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| `{p['task']}` | {p['attempt']} | {winner_zh.get(p.get('winner', 'tie'), '平局')} | {cons_txt} | {reason_clean} |"
            )

    return lines


def _md_fence_for(text: str) -> str:
    ticks = 3
    while "`" * ticks in text:
        ticks += 1
    return "`" * ticks


def _load_trial_artifact_meta(summary_path: Path, task_name: str, attempt_idx: int) -> tuple[dict[str, Any] | None, Path | None]:
    art_dir = summary_path.parent / "artifacts" / task_name / f"attempt-{attempt_idx}"
    meta_p = art_dir / "meta.json"
    if not meta_p.is_file():
        return None, None
    try:
        meta = json.loads(meta_p.read_text(encoding="utf-8-sig"))
    except Exception:
        return None, None
    return meta, art_dir / "files"


def _render_arm_attempt_section(
    arm_label: str,
    arm_slug: str,
    task_name: str,
    attempt_idx: int,
    trial_summary: dict[str, Any] | None,
    meta: dict[str, Any] | None,
    raw_src_dir: Path | None,
    export_raw_root: Path,
) -> list[str]:
    sec: list[str] = []
    if trial_summary is None:
        sec.append(f"### {arm_label}（试次 {attempt_idx}：无记录）")
        sec.append("")
        return sec

    status_txt = "通过" if trial_summary.get("passed") else "未通过"
    phys_tok = get_trial_physical_tokens(trial_summary)
    tok_str = f"{phys_tok:,}" if phys_tok is not None else "N/A"
    cost_val = trial_summary.get("cost_usd")
    cost_str = f"${cost_val:.5f}" if cost_val is not None else "N/A"
    elapsed = trial_summary.get("elapsed_s")
    elapsed_str = f"{elapsed:.1f} s" if elapsed is not None else "N/A"
    sec.append(
        f"### {arm_label} · 试次 {attempt_idx}（`{status_txt}`，物理 Token `{tok_str}`，参考费用 `{cost_str}`，耗时 `{elapsed_str}`）"
    )
    sec.append("")

    contracts = trial_summary.get("contracts") or {}
    if contracts:
        items = ", ".join(f"`{k}`={v:.1f}" for k, v in sorted(contracts.items()))
        sec.append(f"- 检查项明细：{items}")

    if meta is None:
        sec.append("- 产物记录：未采集到试次产物快照（旧版运行记录或未启用产物导出）。")
        sec.append("")
        return sec

    replies = meta.get("replies") or []
    changed_files = meta.get("changed_files") or []

    raw_rel_prefix = f"raw/{task_name}/{arm_slug}/attempt-{attempt_idx}"
    if raw_src_dir is not None and raw_src_dir.is_dir():
        dst_raw = export_raw_root / task_name / arm_slug / f"attempt-{attempt_idx}"
        safe_rmtree(dst_raw)
        safe_copytree(raw_src_dir, dst_raw)

    if changed_files:
        file_links = []
        for cf in changed_files:
            p = cf["path"]
            st = cf["status"]
            if st in {"added", "modified"} and raw_src_dir is not None and win_long_path(raw_src_dir / p).is_file():
                file_links.append(f"[`{p}`]({raw_rel_prefix}/{p})（{st}）")
            else:
                file_links.append(f"`{p}`（{st}）")
        sec.append(f"- 变动文件（{len(changed_files)} 个）：" + "、".join(file_links))
    else:
        sec.append("- 变动文件：无（工作区文件与初始状态一致）")
    sec.append("")

    if replies:
        for r in replies:
            step_name = r.get("step", "main")
            reply_body = str(r.get("reply") or "").strip()
            title_suffix = "" if step_name == "main" else f"（步骤 `{step_name}`）"
            sec.append(f"**Agent 最终回复{title_suffix}：**")
            sec.append("")
            fence = _md_fence_for(reply_body)
            sec.append(f"{fence}text")
            sec.append(reply_body)
            sec.append(fence)
            sec.append("")
    else:
        sec.append("_该试次未记录文本回复。_")
        sec.append("")

    for cf in changed_files:
        p = cf["path"]
        st = cf["status"]
        diff_txt = str(cf.get("diff") or "").rstrip("\n")
        raw_link = (
            f" · [查看完整原文件]({raw_rel_prefix}/{p})"
            if st in {"added", "modified"} and raw_src_dir is not None and win_long_path(raw_src_dir / p).is_file()
            else ""
        )
        sec.append(f"**文件变动：`{p}`（`{st}`）{raw_link}**")
        sec.append("")
        if diff_txt:
            fence = _md_fence_for(diff_txt)
            sec.append(f"{fence}diff")
            sec.append(diff_txt)
            sec.append(fence)
            sec.append("")
        else:
            sec.append("_二进制文件或无文本差异。_")
            sec.append("")

    return sec


def export_task_artifact_comparisons(
    out_dir: Path,
    skill: str,
    version: str,
    ex_b: dict[str, Any],
    ex_c: dict[str, Any],
    orig_summary_path: Path,
    rel_summary_path: Path,
) -> dict[str, str]:
    """Generate `exports/<skill>/<ver>/artifacts/<task-id>.md` + `raw/...` and return `{task_name: rel_md_link}`."""
    art_out_dir = out_dir / "artifacts"
    safe_rmtree(art_out_dir)
    art_out_dir.mkdir(parents=True, exist_ok=True)
    raw_root = art_out_dir / "raw"

    links: dict[str, str] = {}
    all_tasks = sorted(set(ex_b.get("tasks") or {}) | set(ex_c.get("tasks") or {}))
    for tname in all_tasks:
        bt = (ex_b.get("tasks") or {}).get(tname) or {"attempts": 0, "passed": 0, "trials": []}
        ct = (ex_c.get("tasks") or {}).get(tname) or {"attempts": 0, "passed": 0, "trials": []}
        b_trials = bt.get("trials") or []
        c_trials = ct.get("trials") or []
        max_attempts = max(len(b_trials), len(c_trials))

        page: list[str] = []
        page.append(f"# `{skill}` · `{tname}` 实际工作产物对比（`{version}`）")
        page.append("")
        page.append(
            f"- 返回总报告：[REPORT.md](../REPORT.md) | "
            f"原版通过：`{bt.get('passed', 0)}/{bt.get('attempts', 0)}` | "
            f"冻结版本通过：`{ct.get('passed', 0)}/{ct.get('attempts', 0)}`"
        )
        page.append("")

        for idx in range(1, max_attempts + 1):
            page.append(f"## 第 {idx} 次试次对照（Attempt {idx}）")
            page.append("")
            btrial = b_trials[idx - 1] if idx - 1 < len(b_trials) else None
            ctrial = c_trials[idx - 1] if idx - 1 < len(c_trials) else None
            b_meta, b_raw = _load_trial_artifact_meta(orig_summary_path, tname, idx)
            c_meta, c_raw = _load_trial_artifact_meta(rel_summary_path, tname, idx)

            page.extend(
                _render_arm_attempt_section(
                    "原版基线（`original`）", "original", tname, idx, btrial, b_meta, b_raw, raw_root
                )
            )
            page.extend(
                _render_arm_attempt_section(
                    "冻结版本（`release`）", "release", tname, idx, ctrial, c_meta, c_raw, raw_root
                )
            )

        md_path = art_out_dir / f"{tname}.md"
        md_path.write_text("\n".join(page).rstrip() + "\n", encoding="utf-8")
        links[tname] = f"artifacts/{tname}.md"

    return links


def _display_path(p: Path, workspace_dir: Path | None) -> str:
    """审阅包中只写工作区相对路径；工作区外（如仓外上游）只写目录名，不暴露宿主绝对路径。"""
    if workspace_dir is not None:
        try:
            return Path(p).resolve().relative_to(Path(workspace_dir).resolve()).as_posix()
        except ValueError:
            pass
    return Path(p).name


def _job_label(job_dir: Any) -> str:
    """运行目录只显示目录名（summary.json 中的 job_dir 是执行机上的路径）。"""
    return str(job_dir or "").replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


def export_review_pack(
    skill: str,
    version: str,
    original_dir: Path,
    release_dir: Path,
    holdout_exec_orig: Path,
    holdout_exec_rel: Path,
    holdout_trig_orig: Path,
    holdout_trig_rel: Path,
    gate_json: Path,
    change_summary: str,
    out_dir: Path,
    judge_json: Path | None = None,
    pack_name: str = "default-pack",
    upstream_commit: str = "untracked",
    host_label: str = "Linux / Docker",
    agent_label: str = "opencode",
    model_label: str = DEFAULT_SUBJECT_MODEL,
    fingerprint: str = "",
    price_label: str = "configs/model-prices.json",
    image: str = "skill-harness/base-agent:latest",
    image_digest: str = "",
    workspace_dir: Path | None = None,
) -> Path:
    ex_b = json.loads(holdout_exec_orig.read_text(encoding="utf-8-sig"))
    ex_c = json.loads(holdout_exec_rel.read_text(encoding="utf-8-sig"))
    tr_b = json.loads(holdout_trig_orig.read_text(encoding="utf-8-sig"))
    tr_c = json.loads(holdout_trig_rel.read_text(encoding="utf-8-sig"))
    gate_doc = json.loads(gate_json.read_text(encoding="utf-8-sig"))
    gate = gate_doc.get("gate", gate_doc)
    judge_doc = (
        json.loads(judge_json.read_text(encoding="utf-8-sig"))
        if judge_json and judge_json.is_file()
        else None
    )

    base_chars_map = count_text_chars(original_dir)
    cand_chars_map = count_text_chars(release_dir)
    base_total = sum(base_chars_map.values())
    cand_total = sum(cand_chars_map.values())

    base_hash = sha256_tree(original_dir)
    cand_hash = sha256_tree(release_dir)

    tok_b = avg_tokens(ex_b)
    tok_c = avg_tokens(ex_c)
    ex_b_phys = summary_physical_token_stats(ex_b)
    ex_c_phys = summary_physical_token_stats(ex_c)
    tr_b_phys = summary_physical_token_stats(tr_b)
    tr_c_phys = summary_physical_token_stats(tr_c)
    tok_cmp = compute_physical_token_comparison(ex_c, ex_b)
    scorecard = build_scorecard(tr_b, tr_c, ex_b, ex_c, base_total, cand_total, tok_b, tok_c, judge_doc=judge_doc)

    out_dir.mkdir(parents=True, exist_ok=True)

    base_skill = (original_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True)
    cand_skill = (release_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True)
    diff_txt = "".join(
        difflib.unified_diff(
            base_skill,
            cand_skill,
            fromfile=f"original/{skill}/SKILL.md",
            tofile=f"release/{skill}/SKILL.md",
        )
    )
    (out_dir / "SKILL.md.diff").write_text(diff_txt, encoding="utf-8")

    artifact_links = export_task_artifact_comparisons(
        out_dir=out_dir,
        skill=skill,
        version=version,
        ex_b=ex_b,
        ex_c=ex_c,
        orig_summary_path=holdout_exec_orig,
        rel_summary_path=holdout_exec_rel,
    )

    manifest = {
        "pack": pack_name,
        "skill": skill,
        "version": version,
        "target_fingerprint": fingerprint or f"{agent_label}__{model_label}",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "host": host_label,
            "image": image,
            "image_digest": image_digest,
            "harbor": "0.25.0",
            "agent": agent_label,
            "model": model_label,
            "price_file": price_label,
            "upstream_commit": upstream_commit,
        },
        "releases": {
            "original_dir": _display_path(original_dir, workspace_dir),
            "original_sha256": base_hash,
            "original_chars": base_total,
            "release_dir": _display_path(release_dir, workspace_dir),
            "release_sha256": cand_hash,
            "release_chars": cand_total,
        },
        "verdict": gate.get("verdict"),
        "verdict_code": gate.get("verdict_code"),
        "reasons_reject": gate.get("reasons_reject", []),
        "reasons_insufficient": gate.get("reasons_insufficient", []),
        "token_comparison": tok_cmp,
        "scorecard": scorecard,
        "task_artifact_pages": artifact_links,
        "human_decision": "待人工确认",
        "decided_at": None,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines: list[str] = []
    lines.append(f"# `{skill}` 留出集最终验收审阅报告（`{version}`）")
    lines.append("")
    lines.append(
        f"**6 项准入条件自动判定结论：`{gate.get('verdict', '未知')}`**"
        f"（技能包：`{pack_name}`，目标指纹：`{manifest['target_fingerprint']}`；最终是否采用由人工决定，本流程不自动修改上游仓库）。"
    )
    if gate.get("reasons_reject"):
        lines.append("")
        lines.append("退回原因：")
        for r in gate["reasons_reject"]:
            lines.append(f"- {r}")
    if gate.get("reasons_insufficient"):
        lines.append("")
        lines.append("数据缺失或异常说明：")
        for r in gate["reasons_insufficient"]:
            lines.append(f"- {r}")

    lines.append("")
    lines.extend(render_scorecard_lines(scorecard, ex_b, ex_c, judge_doc=judge_doc))

    lines.append("")
    lines.append("## 2. 核心指标对比（留出集 `holdout/`）")
    lines.append("")
    lines.append("| 类别 | 指标 | 原版基线（`original`） | 冻结版本（`release`） | 变化 |")
    lines.append("| --- | --- | --- | --- | --- |")
    lines.append(
        f"| 触发评测 | `holdout/trigger` 通过率 | {tr_b['total_passed']}/{tr_b['total_trials']} ({tr_b['overall_pass_rate']*100:.1f}%) | "
        f"{tr_c['total_passed']}/{tr_c['total_trials']} ({tr_c['overall_pass_rate']*100:.1f}%) | "
        f"{format_pass_delta(tr_c, tr_b)} |"
    )
    lines.append(
        f"| 执行评测 | `holdout/execution` 通过率 | {ex_b['total_passed']}/{ex_b['total_trials']} ({ex_b['overall_pass_rate']*100:.1f}%) | "
        f"{ex_c['total_passed']}/{ex_c['total_trials']} ({ex_c['overall_pass_rate']*100:.1f}%) | "
        f"{format_pass_delta(ex_c, ex_b)} |"
    )
    if ex_b.get("activation_rate") is not None and ex_c.get("activation_rate") is not None:
        lines.append(
            f"| 技能加载 | `holdout/execution` 目标技能实际加载率 | {ex_b['activated_trials']}/{ex_b['total_trials']} ({ex_b['activation_rate']*100:.1f}%) | "
            f"{ex_c['activated_trials']}/{ex_c['total_trials']} ({ex_c['activation_rate']*100:.1f}%) | "
            f"{(ex_c['activation_rate'] - ex_b['activation_rate'])*100:+.1f} pp |"
        )
    lines.append(
        f"| 统计完整度 | 缺少 Token 记录的试次数（`missing_token_trials`） | {ex_b_phys['missing_token_trials'] + tr_b_phys['missing_token_trials']} | "
        f"{ex_c_phys['missing_token_trials'] + tr_c_phys['missing_token_trials']} | 要求为 0 |"
    )
    lines.append(
        f"| 文本长度 | 总字符数（含配套文本，不含 `scripts/`） | {base_total:,} | {cand_total:,} | {cand_total - base_total:+,} ({pct_delta(cand_total, base_total)}) |"
    )
    lines.append(
        f"| 文本长度 | `SKILL.md` 字符数 | {base_chars_map.get('SKILL.md', 0):,} | {cand_chars_map.get('SKILL.md', 0):,} | "
        f"{cand_chars_map.get('SKILL.md', 0) - base_chars_map.get('SKILL.md', 0):+,} ({pct_delta(cand_chars_map.get('SKILL.md', 0), base_chars_map.get('SKILL.md', 0))}) |"
    )
    b_tot_tok_s = f"{ex_b_phys['total_physical_tokens']:,}"
    c_tot_tok_s = f"{ex_c_phys['total_physical_tokens']:,}"
    dt_pct_s = f"净降幅 {tok_cmp['delta_total_pct']:+.2f}%" if tok_cmp["delta_total_pct"] is not None else "N/A"
    lines.append(
        f"| 物理总 Token（主指标） | `holdout/execution` 物理总 Token（全部输入 + 输出） | {b_tot_tok_s} | {c_tot_tok_s} | {dt_pct_s} |"
    )
    b_avg_tok_s = f"{ex_b_phys['avg_physical_tokens']:.1f}" if ex_b_phys["avg_physical_tokens"] is not None else "N/A"
    c_avg_tok_s = f"{ex_c_phys['avg_physical_tokens']:.1f}" if ex_c_phys["avg_physical_tokens"] is not None else "N/A"
    dm_pct_s = f"单题相对降幅均值 {tok_cmp['delta_task_avg_pct']:+.2f}%" if tok_cmp["delta_task_avg_pct"] is not None else "N/A"
    lines.append(
        f"| 物理总 Token（主指标） | `holdout/execution` 单次均值 | {b_avg_tok_s} | {c_avg_tok_s} | {dm_pct_s} |"
    )
    orig_avg_cost = f"${ex_b['avg_cost_usd']:.5f}" if ex_b.get("avg_cost_usd") is not None else "未配置单价"
    rel_avg_cost = f"${ex_c['avg_cost_usd']:.5f}" if ex_c.get("avg_cost_usd") is not None else "未配置单价"
    avg_cost_delta = (
        pct_delta(ex_c["avg_cost_usd"], ex_b["avg_cost_usd"])
        if (ex_b.get("avg_cost_usd") is not None and ex_c.get("avg_cost_usd") is not None)
        else "N/A"
    )
    orig_tot_cost = f"${ex_b['total_cost_usd']:.5f}" if ex_b.get("total_cost_usd") is not None else "未配置单价"
    rel_tot_cost = f"${ex_c['total_cost_usd']:.5f}" if ex_c.get("total_cost_usd") is not None else "未配置单价"
    tot_cost_delta = (
        pct_delta(ex_c["total_cost_usd"], ex_b["total_cost_usd"])
        if (ex_b.get("total_cost_usd") is not None and ex_c.get("total_cost_usd") is not None)
        else "N/A"
    )
    lines.append(
        f"| 费用参考（辅助展示） | `holdout/execution` 单次均价（USD） | {orig_avg_cost} | {rel_avg_cost} | {avg_cost_delta} |"
    )
    lines.append(
        f"| 费用参考（辅助展示） | `holdout/execution` 总费用（USD） | {orig_tot_cost} | {rel_tot_cost} | {tot_cost_delta} |"
    )
    lines.append(
        f"| Token 拆解均值 | 未缓存输入 / 缓存命中 / 输出（tokens/次） | {tok_b['uncached_in']:.0f} / {tok_b['cached_in']:.0f} / {tok_b['output_tokens']:.0f} | "
        f"{tok_c['uncached_in']:.0f} / {tok_c['cached_in']:.0f} / {tok_c['output_tokens']:.0f} | "
        f"物理总计 {pct_delta(tok_c['physical_total_tokens'], tok_b['physical_total_tokens'])} |"
    )
    lines.append(
        f"| 耗时 | `holdout/execution` 单次平均耗时 | {tok_b['elapsed_s']:.1f} s | {tok_c['elapsed_s']:.1f} s | {pct_delta(tok_c['elapsed_s'], tok_b['elapsed_s'])} |"
    )

    lines.append("")
    lines.append("## 3. 关键契约明细（`holdout/execution`）")
    lines.append("")
    lines.append("| 契约键 | 原版基线 | 冻结版本 |")
    lines.append("| --- | --- | --- |")
    for cname in sorted(set(ex_b["contracts"]) | set(ex_c["contracts"])):
        b = ex_b["contracts"].get(cname, {"passed": 0, "total": 0, "rate": 0.0})
        c = ex_c["contracts"].get(cname, {"passed": 0, "total": 0, "rate": 0.0})
        lines.append(f"| `{cname}` | {b['passed']}/{b['total']} ({b['rate']*100:.1f}%) | {c['passed']}/{c['total']} ({c['rate']*100:.1f}%) |")

    lines.append("")
    lines.append("## 4. 逐题对照（`holdout/execution` 与 `holdout/trigger`）")
    lines.append("")
    lines.append("### 执行评测逐题")
    lines.append("")
    lines.append("| 任务 | 原版通过 | 冻结通过 | 原版物理 Token 均值 | 冻结物理 Token 均值 | Token 变化 | 参考均价 | 实际工作产物 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for tname in sorted(ex_b["tasks"]):
        bt = ex_b["tasks"][tname]
        ct = ex_c["tasks"][tname]
        pt_row = (tok_cmp.get("per_task") or {}).get(tname) or {}
        b_ptok = pt_row.get("base_avg_physical_tokens")
        c_ptok = pt_row.get("cand_avg_physical_tokens")
        b_ptok_s = f"{b_ptok:.0f}" if b_ptok is not None else "N/A"
        c_ptok_s = f"{c_ptok:.0f}" if c_ptok is not None else "N/A"
        tok_delta_s = pct_delta(float(c_ptok), float(b_ptok)) if (b_ptok and c_ptok is not None) else "N/A"
        b_cost = f"${bt['avg_cost_usd']:.5f}" if bt.get("avg_cost_usd") is not None else "N/A"
        c_cost = f"${ct['avg_cost_usd']:.5f}" if ct.get("avg_cost_usd") is not None else "N/A"
        art_link = f"[查看产物对比]({artifact_links[tname]})" if tname in artifact_links else "—"
        lines.append(
            f"| `{tname}` | {bt['passed']}/{bt['attempts']} | {ct['passed']}/{ct['attempts']} | "
            f"{b_ptok_s} | {c_ptok_s} | {tok_delta_s} | {b_cost} → {c_cost} | {art_link} |"
        )

    lines.append("")
    lines.append("### 触发评测逐题（含技能包内全量竞争技能）")
    lines.append("")
    lines.append("| 用例 | 原版通过 | 冻结通过 | 原版物理 Token 均值 | 冻结物理 Token 均值 |")
    lines.append("| --- | --- | --- | --- | --- |")
    tr_cmp = compute_physical_token_comparison(tr_c, tr_b)
    for tname in sorted(tr_b["tasks"]):
        bt = tr_b["tasks"][tname]
        ct = tr_c["tasks"][tname]
        pt_row = (tr_cmp.get("per_task") or {}).get(tname) or {}
        b_ptok = pt_row.get("base_avg_physical_tokens")
        c_ptok = pt_row.get("cand_avg_physical_tokens")
        b_ptok_s = f"{b_ptok:.0f}" if b_ptok is not None else "N/A"
        c_ptok_s = f"{c_ptok:.0f}" if c_ptok is not None else "N/A"
        lines.append(
            f"| `{tname}` | {bt['passed']}/{bt['attempts']} | {ct['passed']}/{ct['attempts']} | "
            f"{b_ptok_s} | {c_ptok_s} |"
        )

    lines.append("")
    lines.append("## 5. 改写内容与测试范围说明")
    lines.append("")
    lines.append(f"- **改动内容**：{change_summary}")
    lines.append("- **技能文本 Diff**：见同目录 `SKILL.md.diff`。")
    lines.append("- **逐题实际工作产物对比**：见同目录 `artifacts/<task-id>.md`（含全部试次最终回复全文、文件变动 Diff 及 `artifacts/raw/` 完整原文件）。")
    lines.append(
        f"- **测试范围说明**：本次留出集最终验收包含 `holdout/trigger`（{tr_c['total_trials']} 次）与 `holdout/execution`（{ex_c['total_trials']} 次），"
        f"合计 {tr_b['total_trials'] + tr_c['total_trials'] + ex_b['total_trials'] + ex_c['total_trials']} 次配对容器试验。"
        "相差 `±1` 次试次的变化已标为采样波动范围内持平；结论仅在已测任务范围内成立，不做超出测试集的统计推断。"
    )
    lines.append("")
    lines.append("## 6. 版本与环境清单")
    lines.append("")
    lines.append(f"- 技能包：`{pack_name}`，上游基准提交：`{upstream_commit}`（原版文本 SHA-256：`{base_hash[:16]}...`）")
    lines.append(f"- 冻结版本快照：`{_display_path(release_dir, workspace_dir)}`（文本 SHA-256：`{cand_hash[:16]}...`）")
    digest_sfx = f"（`{image_digest[:19]}...`）" if image_digest else ""
    lines.append(f"- 基础镜像：`{image}`{digest_sfx}，执行底座：`Harbor 0.25.0`（宿主：`{host_label}`）")
    lines.append(f"- Agent / 模型：`{agent_label}` + `{model_label}`，单价口径：`{price_label}`")
    lines.append(f"- 原始运行目录：`{_job_label(ex_b['job_dir'])}`、`{_job_label(ex_c['job_dir'])}`、`{_job_label(tr_b['job_dir'])}`、`{_job_label(tr_c['job_dir'])}`")
    lines.append("")
    lines.append("## 7. 人工决定记录")
    lines.append("")
    lines.append("- 决定状态：`待人工确认`（可选：采用 / 退回 / 补测）")
    lines.append("- 审阅意见：")

    (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "REPORT.html").write_text(
        _render_offline_html_report(
            skill=skill,
            version=version,
            pack_name=pack_name,
            fingerprint=manifest["target_fingerprint"],
            gate=gate,
            scorecard=scorecard,
            tok_cmp=tok_cmp,
            ex_b=ex_b,
            ex_c=ex_c,
            tr_b=tr_b,
            tr_c=tr_c,
            base_total=base_total,
            cand_total=cand_total,
            change_summary=change_summary,
            diff_txt=diff_txt,
            judge_doc=judge_doc,
        ),
        encoding="utf-8",
    )
    print(f"Exported review pack to {out_dir}")
    return out_dir


def _render_offline_html_report(
    *,
    skill: str,
    version: str,
    pack_name: str,
    fingerprint: str,
    gate: dict[str, Any],
    scorecard: dict[str, Any],
    tok_cmp: dict[str, Any],
    ex_b: dict[str, Any],
    ex_c: dict[str, Any],
    tr_b: dict[str, Any],
    tr_c: dict[str, Any],
    base_total: int,
    cand_total: int,
    change_summary: str,
    diff_txt: str,
    judge_doc: dict[str, Any] | None = None,
) -> str:
    """Render self-contained offline HTML review report with zero external CDN dependencies."""
    verdict = str(gate.get("verdict") or "未知")
    vcode = str(gate.get("verdict_code") or "insufficient")
    badge_cls = "badge-adopt" if vcode == "adopt" else ("badge-reject" if vcode == "reject" else "badge-warn")
    dt = tok_cmp.get("delta_total_pct")
    dm = tok_cmp.get("delta_task_avg_pct")
    dt_s = f"{dt:+.2f}%" if dt is not None else "N/A"
    dm_s = f"{dm:+.2f}%" if dm is not None else "N/A"

    trig_sc = scorecard.get("trigger") or {}
    exec_sc = scorecard.get("execution") or {}
    te_sc = scorecard.get("tool_efficiency") or {}

    contract_rows = []
    for cname in sorted(set(ex_b.get("contracts") or {}) | set(ex_c.get("contracts") or {})):
        b = (ex_b.get("contracts") or {}).get(cname, {"passed": 0, "total": 0, "rate": 0.0})
        c = (ex_c.get("contracts") or {}).get(cname, {"passed": 0, "total": 0, "rate": 0.0})
        contract_rows.append(
            f"<tr><td><code>{html.escape(cname)}</code></td>"
            f"<td>{b['passed']}/{b['total']} ({b['rate']*100:.1f}%)</td>"
            f"<td>{c['passed']}/{c['total']} ({c['rate']*100:.1f}%)</td></tr>"
        )

    task_rows = []
    for tname in sorted(ex_b.get("tasks") or {}):
        bt = ex_b["tasks"][tname]
        ct = (ex_c.get("tasks") or {}).get(tname, {"passed": 0, "attempts": 0})
        pt_row = (tok_cmp.get("per_task") or {}).get(tname) or {}
        bp = pt_row.get("base_avg_physical_tokens")
        cp = pt_row.get("cand_avg_physical_tokens")
        bp_s = f"{bp:.0f}" if bp is not None else "N/A"
        cp_s = f"{cp:.0f}" if cp is not None else "N/A"
        task_rows.append(
            f"<tr><td><code>{html.escape(tname)}</code></td>"
            f"<td>{bt['passed']}/{bt['attempts']}</td>"
            f"<td>{ct['passed']}/{ct['attempts']}</td>"
            f"<td>{bp_s}</td><td>{cp_s}</td></tr>"
        )

    aq = scorecard.get("artifact_quality_judge")
    if aq:
        aq_val = f"{aq.get('baseline_score', 50.0):.1f} → {aq.get('release_score')}"
        aq_sub = f"冻结胜 {aq['release_wins']} / 平 {aq['ties']} / 原版胜 {aq['original_wins']}（共 {aq['total_pairs']} 对）"
    else:
        aq_val, aq_sub = "未运行", "可按需运行 skill-rsi judge"
    regressions = list((judge_doc or {}).get("reproducible_regressions") or [])
    regress_html = ""
    if regressions:
        items = "".join(f"<li><code>{html.escape(str(t))}</code></li>" for t in regressions)
        regress_html = (
            "<div class='section'><h2>双盲评审可复现回归（原版产物更好且正反序一致）</h2>"
            "<p class='hint'>盲审不否决准入结论；若决定采用，须在裁决时加 <code>--ack-regressions</code> 并在备注中回应这些题目。</p>"
            f"<ul class='reasons'>{items}</ul></div>"
        )

    reasons_html = ""
    all_reasons = list(gate.get("reasons_reject") or []) + list(gate.get("reasons_insufficient") or [])
    if all_reasons:
        items = "".join(f"<li>{html.escape(str(r))}</li>" for r in all_reasons)
        reasons_html = f"<ul class='reasons'>{items}</ul>"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(skill)} ({html.escape(version)}) - skill-rsi 验收审阅报告</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 0; padding: 24px; background: #f8fafc; color: #0f172a; line-height: 1.5; }}
  .container {{ max-width: 1080px; margin: 0 auto; }}
  .header {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 20px 24px; margin-bottom: 18px; }}
  .title-row {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }}
  h1 {{ margin: 0; font-size: 22px; }}
  .meta {{ color: #475569; font-size: 13px; margin-top: 6px; }}
  .badge {{ padding: 4px 12px; border-radius: 999px; font-weight: 600; font-size: 13px; }}
  .badge-adopt {{ background: #dcfce7; color: #166534; }}
  .badge-reject {{ background: #fee2e2; color: #991b1b; }}
  .badge-warn {{ background: #fef3c7; color: #92400e; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin-bottom: 18px; }}
  .card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 16px; }}
  .card-label {{ font-size: 12px; color: #64748b; }}
  .card-val {{ font-size: 22px; font-weight: 700; margin-top: 4px; }}
  .card-sub {{ font-size: 12px; color: #475569; margin-top: 2px; }}
  .section {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px 20px; margin-bottom: 16px; }}
  h2 {{ margin: 0 0 12px 0; font-size: 16px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  code, pre {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
  pre {{ background: #0f172a; color: #e2e8f0; padding: 14px; border-radius: 8px; overflow-x: auto; font-size: 12px; }}
  .reasons {{ margin: 10px 0 0 18px; color: #991b1b; font-size: 13px; }}
  .hint {{ margin: 0; color: #475569; font-size: 13px; }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <div class="title-row">
      <h1>{html.escape(skill)} · 留出集验收报告（{html.escape(version)}）</h1>
      <span class="badge {badge_cls}">{html.escape(verdict)} ({html.escape(vcode)})</span>
    </div>
    <div class="meta">工作区：{html.escape(pack_name)} | 目标指纹：{html.escape(fingerprint)} | 改动摘要：{html.escape(change_summary)}</div>
    {reasons_html}
  </div>
  <div class="cards">
    <div class="card"><div class="card-label">触发得分（原版 → 冻结）</div><div class="card-val">{trig_sc.get('original_score', 0):.1f} → {trig_sc.get('release_score', 0):.1f}</div><div class="card-sub">{tr_b.get('total_passed', 0)}/{tr_b.get('total_trials', 0)} → {tr_c.get('total_passed', 0)}/{tr_c.get('total_trials', 0)}</div></div>
    <div class="card"><div class="card-label">执行得分（原版 → 冻结）</div><div class="card-val">{exec_sc.get('original_score', 0):.1f} → {exec_sc.get('release_score', 0):.1f}</div><div class="card-sub">{ex_b.get('total_passed', 0)}/{ex_b.get('total_trials', 0)} → {ex_c.get('total_passed', 0)}/{ex_c.get('total_trials', 0)}</div></div>
    <div class="card"><div class="card-label">物理总 Token 净降幅</div><div class="card-val">{html.escape(dt_s)}</div><div class="card-sub">单题相对降幅均值：{html.escape(dm_s)}</div></div>
    <div class="card"><div class="card-label">静态字符与工具效率</div><div class="card-val">{base_total:,} → {cand_total:,}</div><div class="card-sub">工具效率分：{te_sc.get('original_score', 'N/A')} → {te_sc.get('release_score', 'N/A')}</div></div>
    <div class="card"><div class="card-label">产物质量分（双盲，基准 50）</div><div class="card-val">{html.escape(aq_val)}</div><div class="card-sub">{html.escape(aq_sub)}</div></div>
  </div>
  {regress_html}
  <div class="section">
    <h2>关键契约对比（holdout/execution）</h2>
    <table><thead><tr><th>契约键</th><th>原版基线</th><th>冻结版本</th></tr></thead><tbody>{''.join(contract_rows)}</tbody></table>
  </div>
  <div class="section">
    <h2>执行评测逐题对照</h2>
    <table><thead><tr><th>任务</th><th>原版通过</th><th>冻结通过</th><th>原版物理 Token</th><th>冻结物理 Token</th></tr></thead><tbody>{''.join(task_rows)}</tbody></table>
  </div>
  <div class="section">
    <h2>SKILL.md 文本差异</h2>
    <pre>{html.escape(diff_txt or '（无文本差异）')}</pre>
  </div>
</div>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export standardized holdout one-page human review package.")
    parser.add_argument("--skill", required=True)
    parser.add_argument("--version", "--run-id", dest="version", required=True)
    parser.add_argument("--original-dir", "--base-dir", dest="original_dir", type=Path, required=True)
    parser.add_argument("--release-dir", "--cand-dir", dest="release_dir", type=Path, required=True)
    parser.add_argument("--holdout-exec-orig", "--val-wf-base", dest="holdout_exec_orig", type=Path, required=True)
    parser.add_argument("--holdout-exec-rel", "--val-wf-cand", dest="holdout_exec_rel", type=Path, required=True)
    parser.add_argument("--holdout-trig-orig", "--val-trig-base", dest="holdout_trig_orig", type=Path, required=True)
    parser.add_argument("--holdout-trig-rel", "--val-trig-cand", dest="holdout_trig_rel", type=Path, required=True)
    parser.add_argument("--gate-json", type=Path, required=True)
    parser.add_argument("--judge-json", type=Path, default=None, help="Optional holdout-judge-<ver>.json")
    parser.add_argument("--pack-name", default="default-pack")
    parser.add_argument("--upstream-commit", default="untracked")
    parser.add_argument("--host-label", default="Linux / Docker")
    parser.add_argument("--agent-label", default="opencode")
    parser.add_argument("--model-label", default=DEFAULT_SUBJECT_MODEL)
    parser.add_argument("--fingerprint", default="")
    parser.add_argument("--price-label", default="configs/model-prices.json")
    parser.add_argument("--image", default="skill-harness/base-agent:latest")
    parser.add_argument("--image-digest", default="")
    parser.add_argument("--change-summary", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)

    export_review_pack(
        skill=args.skill,
        version=args.version,
        original_dir=args.original_dir,
        release_dir=args.release_dir,
        holdout_exec_orig=args.holdout_exec_orig,
        holdout_exec_rel=args.holdout_exec_rel,
        holdout_trig_orig=args.holdout_trig_orig,
        holdout_trig_rel=args.holdout_trig_rel,
        gate_json=args.gate_json,
        change_summary=args.change_summary,
        out_dir=args.out_dir,
        judge_json=args.judge_json,
        pack_name=args.pack_name,
        upstream_commit=args.upstream_commit,
        host_label=args.host_label,
        agent_label=args.agent_label,
        model_label=args.model_label,
        fingerprint=args.fingerprint,
        price_label=args.price_label,
        image=args.image,
        image_digest=args.image_digest,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
