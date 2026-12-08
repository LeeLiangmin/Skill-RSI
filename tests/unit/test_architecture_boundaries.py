#!/usr/bin/env python3
"""AST architectural dependency and zero-hardcoding checks for `skill_rsi`."""

from __future__ import annotations

import ast
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

PKG_ROOT = SRC_DIR / "skill_rsi"

FORBIDDEN_BY_LAYER: dict[str, set[str]] = {
    "core": {"runtime", "execution", "evaluation", "strategies", "workflow", "cli"},
    "runtime": {"execution", "evaluation", "strategies", "workflow", "cli"},
    "execution": {"evaluation", "strategies", "workflow", "cli"},
    "evaluation": {"strategies", "workflow", "cli"},
    "strategies": {"runtime", "execution", "workflow", "cli"},
    "workflow": {"cli"},
    "cli": set(),
}


def _collect_imported_layers(py_file: Path, current_layer: str) -> list[tuple[int, str, str]]:
    """Return list of (lineno, imported_module, target_layer) targeting `skill_rsi` sublayers."""
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    hits: list[tuple[int, str, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if len(parts) >= 2 and parts[0] == "skill_rsi" and parts[1] in FORBIDDEN_BY_LAYER:
                    hits.append((node.lineno, alias.name, parts[1]))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level == 0:
                parts = mod.split(".")
                if len(parts) >= 2 and parts[0] == "skill_rsi" and parts[1] in FORBIDDEN_BY_LAYER:
                    hits.append((node.lineno, mod, parts[1]))
            elif node.level >= 2:
                rel_mod = mod.split(".")[0] if mod else ""
                if rel_mod in FORBIDDEN_BY_LAYER:
                    hits.append((node.lineno, f"{'.' * node.level}{mod}", rel_mod))
    return hits


class ArchitectureBoundariesTest(unittest.TestCase):
    def test_unidirectional_layer_imports(self) -> None:
        for layer, forbidden in FORBIDDEN_BY_LAYER.items():
            layer_dir = PKG_ROOT / layer
            self.assertTrue(layer_dir.is_dir(), f"Missing layer dir: {layer_dir}")
            for py_file in sorted(layer_dir.rglob("*.py")):
                for lineno, mod_name, target_layer in _collect_imported_layers(py_file, layer):
                    self.assertNotIn(
                        target_layer,
                        forbidden,
                        f"{py_file.relative_to(REPO_ROOT)}:{lineno} imports forbidden layer {target_layer!r} via {mod_name!r}",
                    )

    def test_strategies_never_invoke_runners_or_reference_holdout(self) -> None:
        strat_dir = PKG_ROOT / "strategies"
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
                    if isinstance(node, ast.ImportFrom) and "runners" in (node.module or ""):
                        self.fail(f"{py_file}: strategies 禁止导入 runners")
                    if isinstance(node, ast.Import):
                        for a in node.names:
                            self.assertNotIn("runners", a.name, f"{py_file}: strategies 禁止导入 runners")
            self.assertNotIn("run_execution_suite.sh", text, f"{py_file}: 禁止直接引用容器脚本")
            self.assertNotIn("run_holdout_pair.sh", text, f"{py_file}: 禁止直接引用留出脚本")
            self.assertNotIn("verify_dataset_probes.sh", text, f"{py_file}: 禁止直接引用探针脚本")

    def test_zero_business_or_host_hardcoding_in_package(self) -> None:
        pattern = re.compile(r"rustbot|RustPilot|harness_core")
        for path in sorted(PKG_ROOT.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if path.suffix in {".py", ".sh", ".toml", ".json", ".md"} or path.name == "Dockerfile":
                text = path.read_text(encoding="utf-8", errors="replace")
                self.assertIsNone(
                    pattern.search(text),
                    f"禁止硬编码业务或旧包名在 {path.relative_to(REPO_ROOT)}",
                )

    def test_package_never_references_in_repo_experiments(self) -> None:
        """单仓内 `experiments/` 与引擎源码目录隔离：包源码不得引用实验目录。"""
        pattern = re.compile(r"(^|[^.\w])experiments/|skill-rsi-experiments")
        for path in sorted(PKG_ROOT.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if path.suffix in {".py", ".sh", ".toml", ".json", ".md"} or path.name == "Dockerfile":
                text = path.read_text(encoding="utf-8", errors="replace")
                self.assertIsNone(pattern.search(text), f"包源码禁止引用实验目录: {path.relative_to(REPO_ROOT)}")

    def test_experiment_workspaces_stay_inside_repo(self) -> None:
        """实验工作区 pack.toml 中的相对路径不得越出仓库根目录；仓外上游一律写作 `${NAME}` 变量。"""
        import tomllib

        exp_root = REPO_ROOT / "experiments" / "workspaces"
        if not exp_root.is_dir():
            self.skipTest("仓内无 experiments/workspaces")

        def _iter_paths(raw: dict) -> list[str]:
            up = raw.get("upstream") or {}
            im = raw.get("image") or {}
            vals = [str(x) for x in (up.get("roots") or [])]
            vals += [str(v) for v in (im.get("context_staging") or {}).values()]
            if im.get("dockerfile"):
                vals.append(str(im["dockerfile"]))
            return vals

        for toml_path in sorted(exp_root.glob("*/pack.toml")):
            raw = tomllib.loads(toml_path.read_text(encoding="utf-8"))
            for value in _iter_paths(raw):
                if value.startswith("${") or Path(value).is_absolute():
                    self.assertFalse(Path(value).is_absolute(), f"{toml_path}: 禁止写死宿主机绝对路径 {value!r}")
                    continue
                resolved = (toml_path.parent / value).resolve()
                self.assertTrue(
                    resolved.is_relative_to(REPO_ROOT.resolve()),
                    f"{toml_path.relative_to(REPO_ROOT)}: 相对路径 {value!r} 越出仓库，请改用 ${{NAME}} 变量",
                )


if __name__ == "__main__":
    unittest.main()
