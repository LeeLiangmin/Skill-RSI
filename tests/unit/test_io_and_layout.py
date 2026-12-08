#!/usr/bin/env python3
"""统一 IO 模块、产物路径模块与 v2.0 不可变产物门禁。"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from skill_rsi import __version__  # noqa: E402
from skill_rsi.core import io as fio  # noqa: E402
from skill_rsi.core.layout import job_name, skill_layout  # noqa: E402
from skill_rsi.runtime.config import load_pack_config  # noqa: E402
from skill_rsi.strategies.scaffold_generator import init_skill_scaffold  # noqa: E402
from tests._workspace import init_test_workspace  # noqa: E402
from skill_rsi.workflow.admin_flow import cmd_skill  # noqa: E402
from skill_rsi.workflow.dev_flow import cmd_freeze  # noqa: E402
from skill_rsi.workflow.ledger import append_ledger_entry, load_ledger  # noqa: E402
from skill_rsi.workflow.state import (  # noqa: E402
    ImmutableArtifactError,
    deliver_release_patch,
    load_skill_state,
    lock_skill_dataset,
    record_decision,
)

SKILL_MD = "---\nname: demo-skill\ndescription: demo\n---\n# Demo\n" + ("说明。" * 20) + "\n"
CAND_MD = SKILL_MD.replace("说明。" * 20, "说明。")


def _workspace(root: Path):
    up = root / "upstream" / "demo-skill"
    up.mkdir(parents=True)
    (up / "SKILL.md").write_bytes(SKILL_MD.encode("utf-8"))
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


class UnifiedIoTest(unittest.TestCase):
    def test_write_text_is_utf8_lf_without_bom_and_leaves_no_temp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a" / "b.md"
            fio.write_text(p, "第一行\r\n第二行\n")
            self.assertEqual(p.read_bytes(), "第一行\n第二行\n".encode())
            fio.write_text(p, "覆盖\n")
            self.assertEqual(p.read_bytes(), "覆盖\n".encode())
            self.assertEqual([x.name for x in p.parent.iterdir()], ["b.md"])

    def test_failed_write_keeps_previous_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.json"
            fio.write_json(p, {"v": 1})
            with patch("skill_rsi.core.io.os.replace", side_effect=OSError("boom")), self.assertRaises(OSError):
                fio.write_json(p, {"v": 2})
            self.assertEqual(fio.read_json(p), {"v": 1})
            self.assertEqual([x.name for x in Path(tmp).iterdir()], ["x.json"])

    def test_json_format_and_jsonl_append(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "d.json"
            fio.write_json(p, {"名称": 1})
            self.assertEqual(p.read_bytes(), '{\n  "名称": 1\n}\n'.encode())
            jl = Path(tmp) / "e.jsonl"
            fio.append_jsonl(jl, {"a": 1})
            fio.append_jsonl(jl, {"a": 2})
            self.assertEqual(fio.read_jsonl(jl), [{"a": 1}, {"a": 2}])
            self.assertEqual(fio.read_jsonl(Path(tmp) / "missing.jsonl"), [])

    def test_record_header_first_and_version_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "gate.json"
            doc = fio.write_record(p, {"gate": {"verdict_code": "adopt"}, "schema_version": 9}, "gate")
            self.assertEqual(list(doc)[:3], ["schema", "schema_version", "engine_version"])
            self.assertEqual(doc["schema"], "skill-rsi/gate")
            self.assertEqual(doc["schema_version"], fio.CURRENT_SCHEMA_VERSION)
            self.assertEqual(doc["engine_version"], __version__)
            self.assertEqual(fio.read_record(p, "gate"), doc)

            with self.assertRaises(fio.RecordVersionError):
                fio.read_record(p, "judge")
            fio.write_json(p, {"schema": "skill-rsi/gate", "schema_version": fio.CURRENT_SCHEMA_VERSION + 1})
            with self.assertRaises(fio.RecordVersionError):
                fio.read_record(p, "gate")
            self.assertEqual(fio.check_record({"gate": {}}, "gate"), 0)

    def test_tree_helpers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            fio.write_text(src / "sub" / "f.txt", "x\n")
            fio.copy_tree(src, Path(tmp) / "copy")
            self.assertTrue((Path(tmp) / "copy" / "sub" / "f.txt").is_file())
            fio.move_tree(src, Path(tmp) / "moved")
            self.assertFalse(src.exists())
            self.assertTrue((Path(tmp) / "moved" / "sub" / "f.txt").is_file())
            fio.remove_file(Path(tmp) / "moved" / "sub" / "f.txt")
            fio.remove_file(Path(tmp) / "moved" / "sub" / "f.txt")
            fio.remove_tree(Path(tmp) / "moved")
            fio.remove_tree(Path(tmp) / "moved")
            self.assertFalse((Path(tmp) / "moved").exists())


class LayoutTest(unittest.TestCase):
    def test_runs_and_exports_always_include_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, pack = _workspace(Path(tmp))
            lay = skill_layout(pack, "demo-skill")
            fp = pack.target.fingerprint
            self.assertEqual(lay.runs_dir, pack.runs_dir / fp / "demo-skill")
            self.assertEqual(lay.export_dir("v1"), pack.exports_dir / fp / "demo-skill" / "v1")
            self.assertEqual(lay.candidate_dir("v1-rc1"), pack.candidates_dir / "demo-skill" / "v1-rc1")
            self.assertEqual(lay.release_dir("v1"), pack.releases_dir / "demo-skill" / "v1")
            self.assertEqual(lay.remote_runs_rel, f"packs/{pack.name}/runs/{fp}/demo-skill")
            self.assertEqual(lay.dev_gate_file("v1-rc1").name, "dev-gate-v1-rc1.json")
            self.assertEqual(lay.diagnosis_file("v1-rc1", "3x").name, "diagnosis-v1-rc1-3x.json")
            self.assertEqual(job_name("dev", "execution", "v1-rc1", "3x"), "dev-execution-v1-rc1-3x")
            self.assertEqual(job_name("holdout", "trigger", "original"), "holdout-trigger-original")


class ImmutableArtifactGateTest(unittest.TestCase):
    def _freeze(self, ws: Path, *, force: bool) -> int:
        return cmd_freeze(argparse.Namespace(
            pack=str(ws / "pack.toml"), host_config="", skill="demo-skill",
            revision="v1-rc1", version="v1", force=force, allow_unverified=True,
        ))

    def test_deliver_requires_adopt_and_never_overwrites(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, pack = _workspace(Path(tmp))
            fio.write_text(skill_layout(pack, "demo-skill").release_dir("v1") / "SKILL.md", CAND_MD)
            with self.assertRaises(PermissionError):
                deliver_release_patch(pack, "demo-skill", "v1")
            record_decision(pack, "demo-skill", "v1", "retest")
            with self.assertRaises(PermissionError):
                deliver_release_patch(pack, "demo-skill", "v1")
            record_decision(pack, "demo-skill", "v1", "adopt", note="ok")
            out = deliver_release_patch(pack, "demo-skill", "v1")
            self.assertTrue((out / "DELIVERY.md").is_file())
            with self.assertRaises(ImmutableArtifactError):
                deliver_release_patch(pack, "demo-skill", "v1")

    def test_freeze_force_refused_once_holdout_has_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws, pack = _workspace(Path(tmp))
            lay = skill_layout(pack, "demo-skill")
            fio.write_text(lay.candidate_dir("v1-rc1") / "SKILL.md", CAND_MD)
            self.assertEqual(self._freeze(ws, force=False), 0)
            self.assertEqual(self._freeze(ws, force=False), 1)
            self.assertEqual(self._freeze(ws, force=True), 0)
            fio.write_record(lay.holdout_gate_file("v1"), {"gate": {}}, "gate")
            self.assertEqual(self._freeze(ws, force=True), 3)
            self.assertTrue((lay.release_dir("v1") / "SKILL.md").is_file())

    def test_locked_dataset_refuses_regeneration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws, pack = _workspace(Path(tmp))
            lock_skill_dataset(pack, "demo-skill", smoke_passed=True)
            manifest = skill_layout(pack, "demo-skill").dataset_dir / "manifest.json"
            before = manifest.read_bytes()
            for action in ("init", "generate"):
                rc = cmd_skill(argparse.Namespace(pack=str(ws / "pack.toml"), host_config="", skill="demo-skill", skill_action=action))
                self.assertEqual(rc, 3)
            self.assertEqual(manifest.read_bytes(), before)

    def test_state_and_ledger_records_carry_headers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, pack = _workspace(Path(tmp))
            lock_skill_dataset(pack, "demo-skill", smoke_passed=True)
            lay = skill_layout(pack, "demo-skill")
            raw = json.loads(lay.state_file.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], "skill-rsi/state")
            self.assertEqual(load_skill_state(pack, "demo-skill")["schema"], "skill-rsi/state")

            append_ledger_entry(lay.runs_dir, {"event": "x"})
            (entry,) = load_ledger(lay.runs_dir)
            self.assertEqual(entry["schema"], "skill-rsi/ledger-event")
            self.assertIn("recorded_at_utc", entry)

            fio.write_json(lay.state_file, {**raw, "schema_version": fio.CURRENT_SCHEMA_VERSION + 1})
            with self.assertRaises(fio.RecordVersionError):
                load_skill_state(pack, "demo-skill")


if __name__ == "__main__":
    unittest.main()
