#!/usr/bin/env python3
"""Unit tests for L4 DraftTaskGenerator and WSL remote draft generation."""

from __future__ import annotations

import argparse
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

from skill_rsi.evaluation.preflight import run_preflight  # noqa: E402
from skill_rsi.runtime.config import load_pack_config  # noqa: E402
from skill_rsi.strategies.draft_generator import DraftTaskGenerator  # noqa: E402
from skill_rsi.workflow.admin_flow import cmd_skill, remote_generate_entry  # noqa: E402
from tests._workspace import init_test_workspace  # noqa: E402


def _mock_draft_payload(*_args) -> dict:
    return {
        "clauses_md": "# py-log-audit 条款\n\n- 仅做只读日志统计，不修改源码。\n",
        "required_anchors": ["jsonl", "ERROR", "py-test-fix"],
        "sibling_competitors": ["py-test-fix"],
        "dev_trigger": [
            {"id": "dt-1", "expected_skill": "py-log-audit", "prompt": "分析 py-log-audit 服务报错日志"},
            {"id": "dt-2", "expected_skill": "py-test-fix", "prompt": "修复单元测试断言失败"},
        ],
        "holdout_trigger": [
            {"id": "ht-1", "expected_skill": "py-log-audit", "prompt": "统计 jsonl 请求异常率"},
            {"id": "ht-2", "expected_skill": "py-test-fix", "prompt": "运行 pytest 并修正接口"},
        ],
        "dev_execution": [
            {
                "id": "exec-01-read-only",
                "task_family": "shared-family-name",
                "difficulty": "easy",
                "instruction": "统计 logs/app.jsonl 中 ERROR 条数，不修改文件。",
                "workspace_files": {"logs/app.jsonl": '{"level":"ERROR"}\n'},
                "test_py_body": 'ok = "ERROR" in reply and (ws / "logs/app.jsonl").is_file()\nwrite_harbor_rewards({"overall": 1.0 if ok else 0.0, "skill_activated": skill_activated}, non_gating_keys={"skill_activated"})',
                "solve_sh": """cat <<'JSON' > /logs/agent/trajectory.json
{"steps":[{"source":"agent","message":"发现 1 条 ERROR 日志。"}]}
JSON""",
                "flawed_samples": [
                    {
                        "case": "empty-reply",
                        "expect": {"overall_should_fail": True},
                        "apply_sh": "echo '{\"steps\":[]}' > /logs/agent/trajectory.json",
                    }
                ],
            }
        ],
        "holdout_execution": [
            {
                "id": "exec-01-summary",
                "task_family": "shared-family-name",
                "difficulty": "medium",
                "instruction": "统计 jsonl 中的 WARN 数量并保持只读。",
                "workspace_files": {"logs/app.jsonl": '{"level":"ERROR"}\n'},
                "test_py_body": 'ok = "WARN" in reply\nwrite_harbor_rewards({"overall": 1.0 if ok else 0.0, "skill_activated": skill_activated}, non_gating_keys={"skill_activated"})',
                "solve_sh": """cat <<'JSON' > /logs/agent/trajectory.json
{"steps":[{"source":"agent","message":"WARN 统计完成。"}]}
JSON""",
            }
        ],
    }


class DraftGeneratorTest(unittest.TestCase):
    def test_draft_generator_sanitizes_isolates_and_passes_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up = root / "upstream" / "py-log-audit"
            up.mkdir(parents=True)
            (up / "SKILL.md").write_text(
                "---\nname: py-log-audit\ndescription: Python JSONL log audit.\n---\n# Log Audit\njsonl ERROR py-test-fix\n",
                encoding="utf-8",
            )
            ds_root = root / "datasets"
            gen = DraftTaskGenerator(llm_fn=_mock_draft_payload)
            res = gen.generate(
                pack_name="py-ops",
                skill="py-log-audit",
                upstream_skill_dir=up,
                datasets_dir=ds_root,
                profile="lite",
                extra={"sibling_skills": ["py-test-fix", "py-log-audit"]},
            )
            self.assertEqual(res.strategy_name, "builtin-llm-draft")
            rc, pf = run_preflight(skill="py-log-audit", datasets_dir=res.datasets_dir, verbose=False)
            self.assertEqual(rc, 0, pf)
            dev_trig = json.loads((res.datasets_dir / "dev" / "trigger" / "evals.json").read_text(encoding="utf-8"))
            self.assertNotIn("py-log-audit", dev_trig["evals"][0]["prompt"])
            import ast
            test_sh_txt = (res.datasets_dir / "dev" / "execution" / "dev-exec-01-read-only" / "tests" / "test.sh").read_text(encoding="utf-8")
            py_part = test_sh_txt.split("<<'PY'\n", 1)[1].rsplit("\nPY\n", 1)[0]
            ast.parse(py_part)

    def test_corpus_puts_skill_md_first_and_keeps_all_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up = root / "upstream" / "s"
            (up / "references").mkdir(parents=True)
            (up / "SKILL.md").write_text("---\nname: s\n---\n# s\nSKILL_BODY\n", encoding="utf-8")
            # 小写目录在 Windows 不区分大小写的排序下会排到 SKILL.md 之前
            for i in range(4):
                (up / "references" / f"r{i}.md").write_text(f"REF_{i}\n" + "x" * 6000, encoding="utf-8")
            captured: dict[str, str] = {}

            def _capture(*args):
                captured["user_prompt"] = args[4]
                return _mock_draft_payload()

            DraftTaskGenerator(llm_fn=_capture).generate(
                pack_name="p", skill="s", upstream_skill_dir=up, datasets_dir=root / "ds", profile="lite"
            )
            prompt = captured["user_prompt"]
            self.assertLess(prompt.index("SKILL_BODY"), prompt.index("REF_0"))
            self.assertIn("REF_3", prompt)
            self.assertNotIn("[已截断]", prompt)

    def test_rendered_test_sh_provides_run_cmd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up = root / "upstream" / "py-log-audit"
            up.mkdir(parents=True)
            (up / "SKILL.md").write_text("---\nname: py-log-audit\n---\n# s\n", encoding="utf-8")
            res = DraftTaskGenerator(llm_fn=_mock_draft_payload).generate(
                pack_name="p", skill="py-log-audit", upstream_skill_dir=up, datasets_dir=root / "ds", profile="lite"
            )
            test_sh = (res.datasets_dir / "dev" / "execution" / "dev-exec-01-read-only" / "tests" / "test.sh").read_text(
                encoding="utf-8"
            )
            import ast

            py_part = test_sh.split("<<'PY'\n", 1)[1].rsplit("\nPY\n", 1)[0]
            fn = next(n for n in ast.parse(py_part).body if isinstance(n, ast.FunctionDef) and n.name == "run_cmd")
            run_cmd_src = ast.get_source_segment(py_part, fn)
            ns: dict = {"os": os, "ws": root}
            exec(run_cmd_src, ns)
            rc, out = ns["run_cmd"]([sys.executable, "-c", "import os; print(os.getcwd())"])
            self.assertEqual(rc, 0)
            self.assertEqual(Path(out.strip()).resolve(), root.resolve())
            self.assertEqual(ns["run_cmd"](["definitely-missing-binary-xyz"])[0], 127)

    def test_draft_generator_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up = root / "upstream" / "s"
            up.mkdir(parents=True)
            (up / "SKILL.md").write_text("---\nname: s\n---\n# s\n", encoding="utf-8")

            def _bad_ws(*_a):
                doc = _mock_draft_payload()
                doc["dev_execution"][0]["workspace_files"] = {"../escape.txt": "bad"}
                return doc

            gen = DraftTaskGenerator(llm_fn=_bad_ws)
            with self.assertRaises(ValueError):
                gen.generate(pack_name="p", skill="s", upstream_skill_dir=up, datasets_dir=root / "ds", profile="lite")

    def test_cmd_skill_generate_llm_delegates_on_wsl_when_no_local_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up_root = root / "upstream"
            sdir = up_root / "py-ops"
            sdir.mkdir(parents=True)
            (sdir / "SKILL.md").write_text("---\nname: py-ops\n---\n# py-ops\n", encoding="utf-8")
            ws_dir = init_test_workspace(name="py-pack", upstream_roots=[str(up_root)], out_dir=root / "py-pack")
            pack = load_pack_config(str(ws_dir))

            pack_toml = ws_dir / "pack.toml"
            host_cfg = root / "host.toml"
            host_cfg.write_text(
                '[executor]\nbackend = "wsl"\nwsl_distro = "MockWSL"\nsecrets_env_file = "/root/.pilot-secrets/mock.env"\n',
                encoding="utf-8",
            )

            bash_cmds: list[str] = []
            sync_holdouts: list[bool] = []

            class FakeWslExecutor:
                def __init__(self, host):
                    self.remote_root = host.remote_root

                def run_bash(self, script, check=True, capture=False):
                    bash_cmds.append(script)
                    return subprocess.CompletedProcess([], 0, b"", b"")

                def pull_dir(self, remote_dir, local_dir):
                    local_dir.mkdir(parents=True, exist_ok=True)
                    (local_dir / "manifest.json").write_text(json.dumps({"skill_name": "py-ops"}), encoding="utf-8")
                    return True

            def fake_sync(_ex, _pack, skill=None, include_holdout=False, **_kw):
                sync_holdouts.append(include_holdout)
                return 1

            saved = {k: os.environ.pop(k, None) for k in ("OPENAI_API_KEY", pack.meta_llm.api_key_env)}
            try:
                args = argparse.Namespace(
                    workspace=str(pack_toml),
                    pack=str(pack_toml),
                    host_config=str(host_cfg),
                    agent="",
                    model="",
                    api_base="",
                    secrets_file="",
                    dataset_action="generate",
                    skill="py-ops",
                    type="workflow",
                    profile="lite",
                    mode="llm",
                    reflect_model="",
                    plugin_cmd="",
                    verify_probes=False,
                    force=True,
                )
                rc = cmd_skill(args, executor_factory=FakeWslExecutor, sync_fn=fake_sync)
            finally:
                for k, v in saved.items():
                    if v is not None:
                        os.environ[k] = v

            self.assertEqual(rc, 0)
            self.assertEqual(sync_holdouts, [False])
            self.assertEqual(len(bash_cmds), 1)
            self.assertIn("--remote-generate", bash_cmds[0])
            self.assertIn("/root/.pilot-secrets/mock.env", bash_cmds[0])
            self.assertTrue((ws_dir / "datasets" / "py-ops" / "manifest.json").is_file())
            self.assertTrue(callable(remote_generate_entry))


if __name__ == "__main__":
    unittest.main()
