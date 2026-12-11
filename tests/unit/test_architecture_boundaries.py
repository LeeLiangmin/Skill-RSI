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
    "core": {"runtime", "execution", "evaluation", "strategies", "workflow", "cli", "ui"},
    "runtime": {"execution", "evaluation", "strategies", "workflow", "cli", "ui"},
    "execution": {"evaluation", "strategies", "workflow", "cli", "ui"},
    "evaluation": {"strategies", "workflow", "cli", "ui"},
    "strategies": {"runtime", "execution", "workflow", "cli", "ui"},
    "workflow": {"cli", "ui"},
    "cli": {"ui"},
    "ui": {"cli"},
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


def _engine_py_files() -> list[Path]:
    """引擎包内的 Python 源文件，不含随包分发、在执行环境运行的 `assets/`。"""
    assets = PKG_ROOT / "assets"
    return [p for p in sorted(PKG_ROOT.rglob("*.py")) if assets not in p.parents and "__pycache__" not in p.parts]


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

    def test_dataset_review_keeps_the_original_layer_chain(self) -> None:
        review = PKG_ROOT / "workflow" / "dataset_review.py"
        draft = PKG_ROOT / "strategies" / "draft_generator.py"
        assessment = PKG_ROOT / "evaluation" / "dataset_assessment.py"
        review_deps = {layer for _, _, layer in _collect_imported_layers(review, "workflow")}
        draft_deps = {layer for _, _, layer in _collect_imported_layers(draft, "strategies")}
        assessment_deps = {layer for _, _, layer in _collect_imported_layers(assessment, "evaluation")}
        self.assertTrue({"evaluation", "strategies"} <= review_deps)
        self.assertNotIn("execution", review_deps)
        self.assertTrue(draft_deps.isdisjoint({"evaluation", "execution", "runtime"}))
        self.assertIn("execution", assessment_deps)

    def test_l3_pure_computation_modules_forbid_execution_and_runtime(self) -> None:
        pure_modules = ("stats.py", "cost_pareto.py", "gate.py", "diagnosis.py", "token_metrics.py")
        for filename in pure_modules:
            mod_path = PKG_ROOT / "evaluation" / filename
            self.assertTrue(mod_path.is_file(), f"Missing L3 pure module: {mod_path}")
            deps = {layer for _, _, layer in _collect_imported_layers(mod_path, "evaluation")}
            self.assertTrue(
                deps.isdisjoint({"execution", "runtime"}),
                f"L3 纯计算模块 {filename} 禁止导入 execution/runtime，实际导入: {sorted(deps)}",
            )

    def test_l4_benchmark_and_optimizer_subpackages_are_orthogonal(self) -> None:
        bench_dir = PKG_ROOT / "strategies" / "benchmark"
        opt_dir = PKG_ROOT / "strategies" / "optimizer"
        self.assertTrue(bench_dir.is_dir(), f"Missing L4 subpackage: {bench_dir}")
        self.assertTrue(opt_dir.is_dir(), f"Missing L4 subpackage: {opt_dir}")
        for src_dir, forbidden_pkg in ((bench_dir, "optimizer"), (opt_dir, "benchmark")):
            for py_file in sorted(src_dir.rglob("*.py")):
                text = py_file.read_text(encoding="utf-8")
                tree = ast.parse(text, filename=str(py_file))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotIn(
                                f"strategies.{forbidden_pkg}",
                                alias.name,
                                f"{py_file.relative_to(REPO_ROOT)} 禁止导入 strategies.{forbidden_pkg}",
                            )
                    elif isinstance(node, ast.ImportFrom):
                        mod = node.module or ""
                        self.assertNotIn(
                            forbidden_pkg,
                            mod.split("."),
                            f"{py_file.relative_to(REPO_ROOT)} 禁止导入 {forbidden_pkg}",
                        )

    def test_evaluation_pure_kernels_forbid_execution_and_runtime(self) -> None:
        """L3 纯计算内核禁止导入 execution 或 runtime，确保历史证据可脱离 Docker 离线重判。"""
        pure_modules = ("stats.py", "cost_pareto.py", "gate.py", "diagnosis.py", "token_metrics.py")
        for fname in pure_modules:
            mod_path = PKG_ROOT / "evaluation" / fname
            self.assertTrue(mod_path.is_file(), f"Missing pure evaluation module: {mod_path}")
            deps = {layer for _, _, layer in _collect_imported_layers(mod_path, "evaluation")}
            self.assertTrue(
                deps.isdisjoint({"execution", "runtime"}),
                f"evaluation/{fname} 属于纯计算内核，禁止导入 execution/runtime，实际导入: {sorted(deps)}",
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

    def test_package_never_references_repo_data_zones(self) -> None:
        """引擎源码与仓库内容隔离：包源码不得引用仓库的项目目录 workspaces/ 与文档目录 docs/。"""
        pattern = re.compile(r"(^|[^.\w])(experiments|workspaces|docs)/|skill-rsi-experiments")
        for path in sorted(PKG_ROOT.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if path.suffix in {".py", ".sh", ".toml", ".json", ".md"} or path.name == "Dockerfile":
                text = path.read_text(encoding="utf-8", errors="replace")
                self.assertIsNone(pattern.search(text), f"包源码禁止引用仓库项目或文档目录: {path.relative_to(REPO_ROOT)}")

    def test_file_writes_go_through_unified_io(self) -> None:
        """文件写入、复制与删除只经过 `core.io` 与 `core.fs`（随包分发的 `assets/` 在执行环境运行，不在此列）。"""
        allowed = {PKG_ROOT / "core" / "io.py", PKG_ROOT / "core" / "fs.py"}
        path_methods = {"write_text", "write_bytes", "unlink", "rename", "rmdir", "touch"}
        module_funcs = {
            "shutil": {"copy", "copy2", "copyfile", "copytree", "rmtree", "move"},
            "json": {"dump"},
            "os": {"remove", "unlink", "rename", "replace", "rmdir", "removedirs"},
        }

        def _write_mode(call: ast.Call, pos: int) -> bool:
            mode = call.args[pos] if len(call.args) > pos else next((k.value for k in call.keywords if k.arg == "mode"), None)
            return isinstance(mode, ast.Constant) and isinstance(mode.value, str) and bool(set(mode.value) & set("wax+"))

        for py_file in _engine_py_files():
            if py_file in allowed:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                where = f"{py_file.relative_to(REPO_ROOT)}:{node.lineno}"
                if isinstance(func, ast.Name) and func.id == "open":
                    self.assertFalse(_write_mode(node, 1), f"{where}: 以写模式 open() 须改用 skill_rsi.core.io")
                if not isinstance(func, ast.Attribute):
                    continue
                owner = func.value.id if isinstance(func.value, ast.Name) else ""
                if owner in module_funcs:
                    self.assertNotIn(func.attr, module_funcs[owner], f"{where}: {owner}.{func.attr} 须改用 skill_rsi.core.io")
                elif owner not in {"fio", "tarfile"}:
                    self.assertNotIn(func.attr, path_methods, f"{where}: .{func.attr}() 须改用 skill_rsi.core.io")
                    if func.attr == "open":
                        self.assertFalse(_write_mode(node, 0), f"{where}: 以写模式 .open() 须改用 skill_rsi.core.io")

    def test_artifact_paths_come_from_layout(self) -> None:
        """产物目录名与文件名只在 `core.layout`（及解析工作区根目录的 `core.models`）中拼写；文档字符串与 help 文本除外。"""
        allowed = {PKG_ROOT / "core" / "layout.py", PKG_ROOT / "core" / "models.py"}
        pattern = re.compile(
            r"(^|/)(dev-gate-|holdout-gate-|dev-judge-|holdout-judge-|diagnosis-|packs/)"
            r"|\.artifacts|ledger\.jsonl|journal\.jsonl|probes-report\.json|decision\.json"
            r"|_batch-matrix|_staged-matrix|rotated-holdout"
        )
        for py_file in _engine_py_files():
            if py_file in allowed:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            skipped: set[int] = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    body = node.body
                    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                        skipped.add(id(body[0].value))
                elif isinstance(node, ast.keyword) and node.arg == "help":
                    skipped.update(id(n) for n in ast.walk(node.value))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skipped:
                    self.assertIsNone(
                        pattern.search(node.value),
                        f"{py_file.relative_to(REPO_ROOT)}:{node.lineno}: 产物路径 {node.value[:60]!r} 须改用 skill_rsi.core.layout",
                    )

    def test_workspaces_stay_inside_repo(self) -> None:
        """工作区 pack.toml 中的相对路径（含 [layout]）不得越出仓库根目录；仓外上游一律写作 `${NAME}` 变量。"""
        import tomllib

        ws_root = REPO_ROOT / "workspaces"
        if not ws_root.is_dir():
            self.skipTest("仓内无 workspaces/")

        def _iter_paths(raw: dict) -> list[str]:
            up = raw.get("upstream") or {}
            im = raw.get("image") or {}
            vals = [str(x) for x in (up.get("roots") or [])]
            vals += [str(v) for v in (im.get("context_staging") or {}).values()]
            if im.get("dockerfile"):
                vals.append(str(im["dockerfile"]))
            vals += [str(v) for v in (raw.get("layout") or {}).values()]
            return vals

        for toml_path in sorted(ws_root.glob("*/pack.toml")):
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
