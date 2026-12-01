#!/usr/bin/env python3
"""Generate an S-9 human review package under exports/<skill>/<run-id>/."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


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
    trials = [t for task in summary["tasks"].values() for t in task["trials"] if t.get("tokens_ok")]
    if not trials:
        return {"uncached_in": 0.0, "cached_in": 0.0, "output_tokens": 0.0, "elapsed_s": 0.0}
    n = len(trials)
    el = [t["elapsed_s"] for t in trials if t.get("elapsed_s") is not None]
    return {
        "uncached_in": sum(t["uncached_in"] for t in trials) / n,
        "cached_in": sum(t["cached_in"] for t in trials) / n,
        "output_tokens": sum(t["output_tokens"] for t in trials) / n,
        "elapsed_s": sum(el) / len(el) if el else 0.0,
    }


def pct_delta(new: float, old: float) -> str:
    if old == 0:
        return "N/A"
    d = (new - old) / old * 100.0
    return f"{d:+.1f}%"


def main() -> int:
    parser = argparse.ArgumentParser(description="Export S-9 one-page human review package.")
    parser.add_argument("--skill", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--base-dir", type=Path, required=True)
    parser.add_argument("--cand-dir", type=Path, required=True)
    parser.add_argument("--val-wf-base", type=Path, required=True)
    parser.add_argument("--val-wf-cand", type=Path, required=True)
    parser.add_argument("--val-trig-base", type=Path, required=True)
    parser.add_argument("--val-trig-cand", type=Path, required=True)
    parser.add_argument("--gate-json", type=Path, required=True)
    parser.add_argument("--dev-notes", type=Path)
    parser.add_argument("--image", default="pilot/rust-test-tools:0.3")
    parser.add_argument("--image-digest", default="sha256:7a5a106a3f49185dddc94aad4bb0f2b7651225ab902d2c714ec039813b3af70d")
    parser.add_argument(
        "--change-summary",
        default="合并 4 处重复约束与冗余流程图（A 档等价去重）；将 Step 2 `cargo test -h` 与临时 `rustc --test` 帮读改为按需触发（B 档假设 1）；明确 MCP 传入 `configPath`/`reportPath` 已生成报告时不再重复通过 bash 调用 `generate-report.py`（B 档假设 2）。`templates/config.toml`、`templates/report.md`、`scripts/` 与 frontmatter 保持原样。",
    )
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    wf_b = json.loads(args.val_wf_base.read_text(encoding="utf-8-sig"))
    wf_c = json.loads(args.val_wf_cand.read_text(encoding="utf-8-sig"))
    tr_b = json.loads(args.val_trig_base.read_text(encoding="utf-8-sig"))
    tr_c = json.loads(args.val_trig_cand.read_text(encoding="utf-8-sig"))
    gate_doc = json.loads(args.gate_json.read_text(encoding="utf-8-sig"))
    gate = gate_doc.get("gate", {})

    base_chars_map = count_text_chars(args.base_dir)
    cand_chars_map = count_text_chars(args.cand_dir)
    base_total = sum(base_chars_map.values())
    cand_total = sum(cand_chars_map.values())

    base_hash = sha256_tree(args.base_dir)
    cand_hash = sha256_tree(args.cand_dir)

    tok_b = avg_tokens(wf_b)
    tok_c = avg_tokens(wf_c)

    args.out_dir.mkdir(parents=True, exist_ok=True)

    # Full unified diff of SKILL.md
    base_skill = (args.base_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True)
    cand_skill = (args.cand_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(keepends=True)
    diff_txt = "".join(
        difflib.unified_diff(
            base_skill,
            cand_skill,
            fromfile=f"original/{args.skill}/SKILL.md",
            tofile=f"candidate/{args.skill}/SKILL.md",
        )
    )
    (args.out_dir / "SKILL.md.diff").write_text(diff_txt, encoding="utf-8")

    manifest = {
        "skill": args.skill,
        "run_id": args.run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "host": "RustPilot (WSL 2, Ubuntu 24.04)",
            "docker": "29.1.3",
            "docker_compose": "2.40.3",
            "image": args.image,
            "image_digest": args.image_digest,
            "skillevaluator": "0.9.0 (64b237f0)",
            "harbor": "0.25.0",
            "agent": "opencode 1.19.5 (PreinstalledOpenCode)",
            "model": "deepseek-compat/deepseek-flash",
            "price_file": "configs/deepseek-prices.json (Peak USD)",
            "upstream_rustbot_commit": "84078944",
        },
        "snapshots": {
            "baseline_dir": str(args.base_dir),
            "baseline_sha256": base_hash,
            "baseline_chars": base_total,
            "candidate_dir": str(args.cand_dir),
            "candidate_sha256": cand_hash,
            "candidate_chars": cand_total,
        },
        "verdict": gate.get("verdict"),
        "reasons_reject": gate.get("reasons_reject", []),
        "reasons_insufficient": gate.get("reasons_insufficient", []),
    }
    (args.out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Build one-page REPORT.md
    lines: list[str] = []
    lines.append(f"# `{args.skill}` 独立验收审阅报告（`{args.run_id}`）")
    lines.append("")
    lines.append(f"**自动门控推荐结论：`{gate.get('verdict', '未知')}`**（最终是否采用由人工决定，本流程不自动改写 `rustbot/`）。")
    if gate.get("reasons_reject"):
        lines.append("")
        lines.append("退回原因：")
        for r in gate["reasons_reject"]:
            lines.append(f"- {r}")
    if gate.get("reasons_insufficient"):
        lines.append("")
        lines.append("缺证说明：")
        for r in gate["reasons_insufficient"]:
            lines.append(f"- {r}")

    lines.append("")
    lines.append("## 1. 四维核心对照（独立验收集 `val/`）")
    lines.append("")
    lines.append("| 维度 | 指标 | 原版 | 冻结候选 | 变化 |")
    lines.append("| --- | --- | --- | --- | --- |")
    lines.append(
        f"| 触发 | `val/trigger` 通过率（10 题 × 3 次） | {tr_b['total_passed']}/{tr_b['total_trials']} ({tr_b['overall_pass_rate']*100:.1f}%) | "
        f"{tr_c['total_passed']}/{tr_c['total_trials']} ({tr_c['overall_pass_rate']*100:.1f}%) | "
        f"{(tr_c['overall_pass_rate'] - tr_b['overall_pass_rate'])*100:+.1f} pp |"
    )
    lines.append(
        f"| 工作流质量 | `val/workflow` 通过率（8 题 × 3 次） | {wf_b['total_passed']}/{wf_b['total_trials']} ({wf_b['overall_pass_rate']*100:.1f}%) | "
        f"{wf_c['total_passed']}/{wf_c['total_trials']} ({wf_c['overall_pass_rate']*100:.1f}%) | "
        f"{(wf_c['overall_pass_rate'] - wf_b['overall_pass_rate'])*100:+.1f} pp |"
    )
    lines.append(
        f"| 文本长度 | 总字符数（含 `templates/`，不含 `scripts/`） | {base_total:,} | {cand_total:,} | {cand_total - base_total:+,} ({pct_delta(cand_total, base_total)}) |"
    )
    lines.append(
        f"| 文本长度 | `SKILL.md` 字符数 | {base_chars_map.get('SKILL.md', 0):,} | {cand_chars_map.get('SKILL.md', 0):,} | "
        f"{cand_chars_map.get('SKILL.md', 0) - base_chars_map.get('SKILL.md', 0):+,} ({pct_delta(cand_chars_map.get('SKILL.md', 0), base_chars_map.get('SKILL.md', 0))}) |"
    )
    lines.append(
        f"| 运行成本 | `val/workflow` 单次均价（Peak USD） | ${wf_b['avg_cost_usd']:.5f} | ${wf_c['avg_cost_usd']:.5f} | {pct_delta(wf_c['avg_cost_usd'], wf_b['avg_cost_usd'])} |"
    )
    lines.append(
        f"| 运行成本 | `val/workflow` 24 次总费（Peak USD） | ${wf_b['total_cost_usd']:.5f} | ${wf_c['total_cost_usd']:.5f} | {pct_delta(wf_c['total_cost_usd'], wf_b['total_cost_usd'])} |"
    )
    lines.append(
        f"| Token 均值 | 未缓存输入 / 缓存命中 / 输出（tokens/次） | {tok_b['uncached_in']:.0f} / {tok_b['cached_in']:.0f} / {tok_b['output_tokens']:.0f} | "
        f"{tok_c['uncached_in']:.0f} / {tok_c['cached_in']:.0f} / {tok_c['output_tokens']:.0f} | "
        f"未缓存 {pct_delta(tok_c['uncached_in'], tok_b['uncached_in'])} |"
    )
    lines.append(
        f"| 耗时 | `val/workflow` 单次平均耗时（含容器准备） | {tok_b['elapsed_s']:.1f} s | {tok_c['elapsed_s']:.1f} s | {pct_delta(tok_c['elapsed_s'], tok_b['elapsed_s'])} |"
    )

    lines.append("")
    lines.append("## 2. 关键契约明细（`val/workflow`）")
    lines.append("")
    lines.append("| 契约键 | 原版 | 冻结候选 |")
    lines.append("| --- | --- | --- |")
    for cname in sorted(set(wf_b["contracts"]) | set(wf_c["contracts"])):
        b = wf_b["contracts"].get(cname, {"passed": 0, "total": 0, "rate": 0.0})
        c = wf_c["contracts"].get(cname, {"passed": 0, "total": 0, "rate": 0.0})
        lines.append(f"| `{cname}` | {b['passed']}/{b['total']} ({b['rate']*100:.1f}%) | {c['passed']}/{c['total']} ({c['rate']*100:.1f}%) |")

    lines.append("")
    lines.append("## 3. 逐题对照（`val/workflow` 与 `val/trigger`）")
    lines.append("")
    lines.append("### 工作流逐题（8 题 × 3 次）")
    lines.append("")
    lines.append("| 任务 | 原版通过 | 候选通过 | 原版均价 | 候选均价 | 费用变化 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for tname in sorted(wf_b["tasks"]):
        bt = wf_b["tasks"][tname]
        ct = wf_c["tasks"][tname]
        lines.append(
            f"| `{tname}` | {bt['passed']}/{bt['attempts']} | {ct['passed']}/{ct['attempts']} | "
            f"${bt['avg_cost_usd']:.5f} | ${ct['avg_cost_usd']:.5f} | {pct_delta(ct['avg_cost_usd'], bt['avg_cost_usd'])} |"
        )

    lines.append("")
    lines.append("### 触发集逐题（10 题 × 3 次，含全部 19 个兄弟 skill 竞争）")
    lines.append("")
    lines.append("| 用例 | 原版通过 | 候选通过 | 原版均价 | 候选均价 |")
    lines.append("| --- | --- | --- | --- | --- |")
    for tname in sorted(tr_b["tasks"]):
        bt = tr_b["tasks"][tname]
        ct = tr_c["tasks"][tname]
        lines.append(
            f"| `{tname}` | {bt['passed']}/{bt['attempts']} | {ct['passed']}/{ct['attempts']} | "
            f"${bt['avg_cost_usd']:.5f} | ${ct['avg_cost_usd']:.5f} |"
        )

    lines.append("")
    lines.append("## 4. 改动归因与证据边界")
    lines.append("")
    lines.append(f"- **改动内容**：{args.change_summary}")
    lines.append("- **完整 Diff**：见同目录 `SKILL.md.diff`。")
    lines.append("- **证据边界**：本次独立验收覆盖 `val/trigger`（10 题 × 3 次 = 30 次）与 `val/workflow`（8 题 × 3 次 = 24 次），总计 108 次配对容器试验；样本量用于守住关键契约零退化与稳定用例不退化，不宣称对未测小众参数组合的统计学显著性。")
    lines.append("")
    lines.append("## 5. 版本与环境清单")
    lines.append("")
    lines.append(f"- 上游 `rustbot` 提交：`84078944`（原版文本 SHA-256：`{base_hash[:16]}...`）")
    lines.append(f"- 冻结候选快照：`{args.cand_dir}`（文本 SHA-256：`{cand_hash[:16]}...`）")
    lines.append(f"- 基础镜像：`{args.image}`（`{args.image_digest[:15]}...`），引擎：`SkillEvaluator 0.9.0` + `Harbor 0.25.0`")
    lines.append("- Agent / 模型：`opencode 1.19.5` + `deepseek-compat/deepseek-flash`，单价口径：`configs/deepseek-prices.json`（Peak USD）")
    lines.append(f"- 原始运行目录：`{wf_b['job_dir']}`、`{wf_c['job_dir']}`、`{tr_b['job_dir']}`、`{tr_c['job_dir']}`")
    lines.append("")
    lines.append("## 6. 人工决定记录")
    lines.append("")
    lines.append("- 决定状态：`待人工确认`（可选：采用 / 退回 / 补测）")
    lines.append("- 审阅意见：")

    (args.out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Exported review pack to {args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
