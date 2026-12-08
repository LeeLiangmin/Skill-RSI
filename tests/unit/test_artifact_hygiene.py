"""产物卫生：运行目录命名统一、诊断不被覆盖、新写入产物不含宿主绝对路径。"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.core.config_schema import ConfigError  # noqa: E402
from skill_rsi.evaluation.export_report import export_review_pack  # noqa: E402
from skill_rsi.execution.suite_runner import job_name, local_skill_runs_dir  # noqa: E402
from skill_rsi.runtime.config import load_pack_config  # noqa: E402
from skill_rsi.strategies.scaffold_generator import init_skill_scaffold  # noqa: E402
from skill_rsi.workflow.dev_flow import cmd_dev  # noqa: E402
from skill_rsi.workflow.state import deliver_release_patch, load_skill_state, record_decision, rotate_holdout_to_dev  # noqa: E402
from tests._workspace import init_test_workspace  # noqa: E402

SAMPLE_RUNS = REPO_ROOT / "workspaces/rustbot/samples/rust-tree-e2e/artifacts/runs/rust-tree"
SKILL_MD = "---\nname: demo-skill\ndescription: demo\n---\n# Demo\n" + ("说明。" * 20) + "\n"


def _workspace(root: Path):
    up = root / "upstream" / "demo-skill"
    up.mkdir(parents=True)
    (up / "SKILL.md").write_text(SKILL_MD, encoding="utf-8")
    ws = init_test_workspace(name="demo-ws", upstream_roots=[str(up.parent)], out_dir=root / "demo-ws")
    pack = load_pack_config(str(ws))
    init_skill_scaffold(
        pack_name=pack.name,
        upstream_skill_dir=pack.resolve_upstream_skill_dir("demo-skill"),
        datasets_dir=pack.datasets_dir,
        skill="demo-skill",
        profile="lite",
    )
    return ws, pack


def _assert_no_abs(test: unittest.TestCase, text: str, root: Path) -> None:
    for needle in {str(root), root.as_posix(), str(root.resolve()), root.resolve().as_posix()}:
        test.assertNotIn(needle, text)


class JobNameTest(unittest.TestCase):
    def test_rule(self) -> None:
        self.assertEqual(job_name("dev", "execution", "original"), "dev-execution-original")
        self.assertEqual(job_name("dev", "execution", "v1-rc2", "3x"), "dev-execution-v1-rc2-3x")
        self.assertEqual(job_name("holdout", "trigger", "release", "v1"), "holdout-trigger-release-v1")


class PackRelPathTest(unittest.TestCase):
    def test_rel_and_abspath_roundtrip_and_legacy_absolute(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, pack = _workspace(Path(tmp))
            p = pack.runs_dir / "demo-skill" / "diagnosis-original.json"
            self.assertEqual(pack.rel(p), ".artifacts/runs/demo-skill/diagnosis-original.json")
            self.assertEqual(pack.abspath(pack.rel(p)), p.resolve())
            outside = Path(tmp).resolve() / "elsewhere" / "x.json"
            self.assertEqual(pack.rel(outside), outside.as_posix())
            self.assertEqual(pack.abspath(str(outside)), outside)  # 旧记录里的绝对路径照常可读


class VerifyKeepsCheckDiagnosisTest(unittest.TestCase):
    def test_verify_writes_tagged_diagnosis(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws, pack = _workspace(Path(tmp))
            cand = pack.candidates_dir / "demo-skill" / "v1-rc1"
            cand.mkdir(parents=True)
            (cand / "SKILL.md").write_text(SKILL_MD.replace("说明。" * 20, "说明。"), encoding="utf-8")
            runs = local_skill_runs_dir(pack, "demo-skill")
            runs.mkdir(parents=True, exist_ok=True)
            check_diag = runs / "diagnosis-v1-rc1.json"
            check_diag.write_text('{"sentinel": "check"}\n', encoding="utf-8")

            def fake(_p, _s, split, track, arm, revision="", attempts=1, tag="", **_kw):
                jdir = runs / job_name(split, track, "original" if arm == "original" else revision, tag)
                jdir.mkdir(parents=True, exist_ok=True)
                tok = 2000 if arm == "original" else 1000
                doc = {
                    "job_dir": str(jdir), "total_trials": 3, "total_passed": 3, "overall_pass_rate": 1.0,
                    "avg_physical_tokens": float(tok), "total_physical_tokens": tok * 3,
                    "missing_token_trials": 0, "missing_cost_trials": 0,
                    "contracts": {"ok": {"passed": 3, "total": 3, "rate": 1.0}},
                    "tasks": {"t1": {"attempts": 3, "passed": 3, "avg_physical_tokens": float(tok),
                                     "trials": [{"passed": True, "tokens_ok": True, "physical_total_tokens": tok}] * 3}},
                }
                (jdir / "summary.json").write_text(json.dumps(doc), encoding="utf-8")
                return jdir / "summary.json"

            args = argparse.Namespace(workspace=str(ws), dev_action="verify", skill="demo-skill", revision="v1-rc1",
                                      attempts=3, rerun_original=True, skip_dev_judge=True, judge_model="")
            cmd_dev(args, run_suite_fn=fake)
            self.assertEqual(json.loads(check_diag.read_text(encoding="utf-8")), {"sentinel": "check"})
            verify_diag = runs / "diagnosis-v1-rc1-3x.json"
            self.assertTrue(verify_diag.is_file())
            self.assertIn("gate", json.loads(verify_diag.read_text(encoding="utf-8")))


class NoHostAbsolutePathTest(unittest.TestCase):
    def test_deliver_and_rotate_write_relative_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, pack = _workspace(root)
            rel = pack.releases_dir / "demo-skill" / "v1"
            rel.mkdir(parents=True)
            (rel / "SKILL.md").write_text(SKILL_MD.replace("说明。" * 20, "说明。"), encoding="utf-8")
            record_decision(pack, "demo-skill", "v1", "adopt", note="ok")
            out = deliver_release_patch(pack, "demo-skill", "v1")
            _assert_no_abs(self, (out / "DELIVERY.md").read_text(encoding="utf-8"), root)
            rotate_holdout_to_dev(pack, "demo-skill", tag="t")
            state = load_skill_state(pack, "demo-skill")
            _assert_no_abs(self, json.dumps(state, ensure_ascii=False), root)
            self.assertEqual(pack.abspath(state["deliveries"][-1]["patch_file"]), (out / "demo-skill-v1.patch").resolve())
            self.assertTrue(pack.abspath(state["holdout_rotations"][-1]["backup_dir"]).is_dir())

    def test_export_manifest_and_report_have_no_absolute_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig, rel, out = root / "orig", root / "rel", root / "exp"
            for d, body in ((orig, SKILL_MD), (rel, "---\nname: demo-skill\n---\n# Demo\n")):
                d.mkdir()
                (d / "SKILL.md").write_text(body, encoding="utf-8")
            export_review_pack(
                skill="rust-tree", version="v1", original_dir=orig, release_dir=rel,
                holdout_exec_orig=SAMPLE_RUNS / "holdout-execution-original-v1/summary.json",
                holdout_exec_rel=SAMPLE_RUNS / "holdout-execution-release-v1/summary.json",
                holdout_trig_orig=SAMPLE_RUNS / "holdout-trigger-original-v1/summary.json",
                holdout_trig_rel=SAMPLE_RUNS / "holdout-trigger-release-v1/summary.json",
                gate_json=SAMPLE_RUNS / "holdout-gate-v1.json", change_summary="-", out_dir=out,
                judge_json=SAMPLE_RUNS / "holdout-judge-v1.json",
            )
            _assert_no_abs(self, (out / "manifest.json").read_text(encoding="utf-8"), root)
            report = (out / "REPORT.md").read_text(encoding="utf-8")
            _assert_no_abs(self, report, root)
            job_dir = json.loads((SAMPLE_RUNS / "holdout-execution-release-v1/summary.json").read_text(encoding="utf-8"))["job_dir"]
            self.assertNotIn(job_dir, report)
            self.assertIn(Path(job_dir.replace("\\", "/")).name, report)


if __name__ == "__main__":
    unittest.main()


class WorkspaceLayoutTest(unittest.TestCase):
    """pack.toml 的 [layout] 改变题集与最终产物的位置（仓内项目把最终产物收在 deliverables/ 下）。"""

    def test_layout_dirs_and_relative_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws, _ = _workspace(root / "workspaces")
            toml = ws / "pack.toml"
            toml.write_text(
                toml.read_text(encoding="utf-8").replace("[layout]\n", '[layout]\ndatasets = "../../datasets/demo-ws"\n'),
                encoding="utf-8",
            )
            pack = load_pack_config(str(ws))
            self.assertEqual(pack.datasets_dir, (root / "datasets/demo-ws").resolve())
            self.assertEqual(pack.state_dir, (ws / "deliverables/state").resolve())

            # 题集可放到工作区之外；交付与状态写入 deliverables/，记录为相对工作区的路径
            init_skill_scaffold(
                pack_name=pack.name,
                upstream_skill_dir=pack.resolve_upstream_skill_dir("demo-skill"),
                datasets_dir=pack.datasets_dir,
                skill="demo-skill",
                profile="lite",
            )
            self.assertTrue((root / "datasets/demo-ws/demo-skill/manifest.json").is_file())
            rel = pack.releases_dir / "demo-skill" / "v1"
            rel.mkdir(parents=True)
            (rel / "SKILL.md").write_text(SKILL_MD.replace("说明。" * 20, "说明。"), encoding="utf-8")
            record_decision(pack, "demo-skill", "v1", "adopt", note="ok")
            out = deliver_release_patch(pack, "demo-skill", "v1")
            self.assertEqual(out, (ws / "deliverables/deliveries/demo-skill/v1").resolve())
            state = load_skill_state(pack, "demo-skill")
            self.assertTrue((ws / "deliverables/state/demo-skill.json").is_file())
            patch_rec = state["deliveries"][-1]["patch_file"]
            self.assertEqual(patch_rec, "deliverables/deliveries/demo-skill/v1/demo-skill-v1.patch")
            self.assertEqual(pack.abspath(patch_rec), (out / "demo-skill-v1.patch").resolve())
            _assert_no_abs(self, (out / "DELIVERY.md").read_text(encoding="utf-8"), root)

    def test_unknown_layout_key_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws, _ = _workspace(Path(tmp))
            toml = ws / "pack.toml"
            toml.write_text(toml.read_text(encoding="utf-8").replace("[layout]\n", '[layout]\nruns = "x"\n'), encoding="utf-8")
            with self.assertRaisesRegex(ConfigError, r"\[layout\] 未知键 'runs'"):
                load_pack_config(str(ws))
