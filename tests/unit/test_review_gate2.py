"""人工门禁 2 的审阅材料与裁决约束：REPORT.html 显示盲审分；采用时须回应盲审可复现回归。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.evaluation.export_report import _render_offline_html_report, avg_tokens, build_scorecard  # noqa: E402
from skill_rsi.evaluation.token_metrics import compute_physical_token_comparison  # noqa: E402
from skill_rsi.execution.suite_runner import local_skill_runs_dir  # noqa: E402
from skill_rsi.runtime.config import load_pack_config  # noqa: E402
from skill_rsi.workflow.state import load_skill_state, record_decision  # noqa: E402
from tests._workspace import init_test_workspace, set_stage  # noqa: E402

SAMPLE_RUNS = REPO_ROOT / "workspaces/rustbot/samples/rust-tree-e2e/artifacts/runs/rust-tree"
REGRESSIONS = ["holdout-exec-03-x", "holdout-exec-06-y"]


def _load(name: str) -> dict:
    return json.loads((SAMPLE_RUNS / name).read_text(encoding="utf-8"))


def _render(judge_doc: dict | None) -> str:
    ex_b, ex_c = _load("holdout-execution-original-v1/summary.json"), _load("holdout-execution-release-v1/summary.json")
    tr_b, tr_c = _load("holdout-trigger-original-v1/summary.json"), _load("holdout-trigger-release-v1/summary.json")
    gate = _load("holdout-gate-v1.json")["gate"]
    sc = build_scorecard(tr_b, tr_c, ex_b, ex_c, 100, 50, avg_tokens(ex_b), avg_tokens(ex_c), judge_doc=judge_doc)
    return _render_offline_html_report(
        skill="rust-tree", version="v1", pack_name="rustbot", fingerprint="fp", gate=gate, scorecard=sc,
        tok_cmp=compute_physical_token_comparison(ex_c, ex_b), ex_b=ex_b, ex_c=ex_c, tr_b=tr_b, tr_c=tr_c,
        base_total=100, cand_total=50, change_summary="-", diff_txt="", judge_doc=judge_doc,
    )


def _workspace(root: Path):
    up = root / "upstream" / "demo-skill"
    up.mkdir(parents=True)
    (up / "SKILL.md").write_text("---\nname: demo-skill\n---\n# Demo\n", encoding="utf-8")
    ws = init_test_workspace(name="demo-ws", upstream_roots=[str(up.parent)], out_dir=root / "demo-ws")
    return ws, load_pack_config(str(ws))


class OfflineHtmlJudgeTest(unittest.TestCase):
    def test_html_shows_judge_score_and_regressions(self) -> None:
        html = _render(_load("holdout-judge-v1.json"))
        self.assertIn("产物质量分", html)
        self.assertIn("64.6", html)
        self.assertIn("冻结胜 11 / 平 9 / 原版胜 4", html)
        self.assertIn("86.1 → 88.9", html)  # 触发分卡片
        self.assertIn("75.0 → 100.0", html)  # 执行分卡片
        self.assertIn("工具效率分：88.6 → 100.0", html)
        for task in _load("holdout-judge-v1.json")["reproducible_regressions"]:
            self.assertIn(task, html)

    def test_html_without_judge_says_not_run(self) -> None:
        html = _render(None)
        self.assertIn("产物质量分", html)
        self.assertIn("未运行", html)


class DecideRegressionAckTest(unittest.TestCase):
    def test_adopt_with_regressions_requires_ack_and_note(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, pack = _workspace(Path(tmp))
            with self.assertRaises(ValueError):
                record_decision(pack, "demo-skill", "v1", "adopt", note="ok", reproducible_regressions=REGRESSIONS)
            with self.assertRaises(ValueError):
                record_decision(pack, "demo-skill", "v1", "adopt", note="  ", reproducible_regressions=REGRESSIONS, ack_regressions=True)
            self.assertEqual(load_skill_state(pack, "demo-skill").get("decisions") or [], [])
            entry = record_decision(pack, "demo-skill", "v1", "adopt", note="03/06 为风格差异", reproducible_regressions=REGRESSIONS, ack_regressions=True)
            self.assertEqual(entry["acknowledged_regressions"], REGRESSIONS)

    def test_reject_or_no_regressions_needs_no_ack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, pack = _workspace(Path(tmp))
            self.assertNotIn("acknowledged_regressions", record_decision(pack, "demo-skill", "v1", "reject", reproducible_regressions=REGRESSIONS))
            self.assertNotIn("acknowledged_regressions", record_decision(pack, "demo-skill", "v1", "adopt", note="ok"))

    def test_cli_decide_reads_holdout_judge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws, pack = _workspace(Path(tmp))
            runs = local_skill_runs_dir(pack, "demo-skill")
            runs.mkdir(parents=True, exist_ok=True)
            (runs / "holdout-judge-v1.json").write_text(json.dumps({"reproducible_regressions": REGRESSIONS}), encoding="utf-8")
            set_stage(pack, "demo-skill", "accepted", version="v1")
            env = {**os.environ, "PYTHONPATH": str(SRC_DIR)}
            base = [sys.executable, "-m", "skill_rsi", "release", "decide", "--workspace", str(ws), "--skill", "demo-skill", "--version", "v1", "--verdict", "adopt", "--note", "已审阅"]
            r = subprocess.run(base, capture_output=True, text=True, env=env, check=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("holdout-exec-03-x", r.stdout + r.stderr)
            r = subprocess.run([*base, "--ack-regressions"], capture_output=True, text=True, env=env, check=False)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(load_skill_state(pack, "demo-skill")["decisions"][-1]["acknowledged_regressions"], REGRESSIONS)


if __name__ == "__main__":
    unittest.main()
