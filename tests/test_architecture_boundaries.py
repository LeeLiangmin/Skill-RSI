#!/usr/bin/env python3
"""AST architectural dependency checks enforcing unidirectional L5 -> L4 -> L3 -> L1/L2 rules."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
HARNESS_CORE = REPO_ROOT / "harness_core"

FORBIDDEN_BY_LAYER: dict[str, set[str]] = {
    "runtime": {"evaluation", "strategies", "workflow"},
    "evaluation": {"strategies", "workflow"},
    "strategies": {"runtime", "workflow"},
    "workflow": set(),
}


def _collect_imported_layers(py_file: Path, current_layer: str) -> list[tuple[int, str, str]]:
    """Return list of (lineno, imported_module, target_layer) that target harness_core sublayers."""
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    hits: list[tuple[int, str, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if len(parts) >= 2 and parts[0] == "harness_core" and parts[1] in FORBIDDEN_BY_LAYER:
                    hits.append((node.lineno, alias.name, parts[1]))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level == 0:
                parts = mod.split(".")
                if len(parts) >= 2 and parts[0] == "harness_core" and parts[1] in FORBIDDEN_BY_LAYER:
                    hits.append((node.lineno, mod, parts[1]))
            elif node.level >= 2:
                # Parent-package relative import inside harness_core/<layer>/
                rel_mod = mod.split(".")[0] if mod else ""
                if rel_mod in FORBIDDEN_BY_LAYER:
                    hits.append((node.lineno, f"{'.' * node.level}{mod}", rel_mod))
    return hits


class ArchitectureBoundariesTest(unittest.TestCase):
    def test_unidirectional_layer_imports(self) -> None:
        for layer, forbidden in FORBIDDEN_BY_LAYER.items():
            layer_dir = HARNESS_CORE / layer
            self.assertTrue(layer_dir.is_dir(), f"Missing layer dir: {layer_dir}")
            for py_file in sorted(layer_dir.rglob("*.py")):
                for lineno, mod_name, target_layer in _collect_imported_layers(py_file, layer):
                    self.assertNotIn(
                        target_layer,
                        forbidden,
                        f"{py_file.relative_to(REPO_ROOT)}:{lineno} imports forbidden layer {target_layer!r} via {mod_name!r}",
                    )

    def test_strategies_never_invoke_runners_or_reference_holdout(self) -> None:
        strat_dir = HARNESS_CORE / "strategies"
        for py_file in sorted(strat_dir.rglob("*.py")):
            text = py_file.read_text(encoding="utf-8")
            tree = ast.parse(text, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    mod = node.module if isinstance(node, ast.ImportFrom) else ""
                    names = [a.name for a in node.names]
                    if py_file.name != "cli_plugins.py":
                        self.assertNotIn("subprocess", names if isinstance(node, ast.Import) else [], f"{py_file}: strategies 禁止直接导入 subprocess")
                        self.assertNotEqual(mod, "subprocess", f"{py_file}: strategies 禁止直接导入 subprocess")
                    if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("runners"):
                        self.fail(f"{py_file}: strategies 禁止导入 runners")
                    if isinstance(node, ast.Import):
                        for a in node.names:
                            self.assertFalse(a.name.startswith("runners"), f"{py_file}: strategies 禁止导入 runners")
            self.assertNotIn("run_execution_suite.sh", text, f"{py_file}: 禁止直接引用容器脚本")
            self.assertNotIn("run_holdout_pair.sh", text, f"{py_file}: 禁止直接引用留出脚本")
            self.assertNotIn("verify_dataset_probes.sh", text, f"{py_file}: 禁止直接引用探针脚本")


if __name__ == "__main__":
    unittest.main()
