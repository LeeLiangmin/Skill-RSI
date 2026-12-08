"""External CLI plug-in adapters for L4 TaskGeneratorStrategy and SkillOptimizerStrategy."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
from pathlib import Path
from typing import Any

from skill_rsi.evaluation.preflight import run_preflight
from skill_rsi.evaluation.static_gate import evaluate_static_gate

from .protocol import GeneratedSuiteResult, OptimizedCandidateResult


def _plugin_env(values: dict[str, str]) -> dict[str, str]:
    """传给插件的环境变量：`SKILL_RSI_<KEY>`；`v2.x` 同时传入弃用的 `SKILL_HARNESS_<KEY>`，`v3.0` 删除。"""
    env = os.environ.copy()
    for key, val in values.items():
        env[f"SKILL_RSI_{key}"] = val
        env[f"SKILL_HARNESS_{key}"] = val
    return env


def _format_cmd(cmd_template: str, mapping: dict[str, str]) -> list[str]:
    rendered = cmd_template
    for k, v in mapping.items():
        rendered = rendered.replace("{" + k + "}", v)
    return shlex.split(rendered)


class ExternalGeneratorPlugin:
    """External CLI L4 task generator validated by L3 preflight before acceptance."""

    name = "external-cli-generator"

    def __init__(self, plugin_cmd: str) -> None:
        if not plugin_cmd.strip():
            raise ValueError("plugin_cmd 不能为空")
        self.plugin_cmd = plugin_cmd.strip()

    def generate(
        self,
        *,
        pack_name: str,
        skill: str,
        upstream_skill_dir: Path,
        datasets_dir: Path,
        skill_type: str = "workflow",
        profile: str = "standard",
        force: bool = False,
        extra: dict[str, Any] | None = None,
    ) -> GeneratedSuiteResult:
        out_ds = (datasets_dir / skill).resolve()
        if (out_ds / "manifest.json").exists() and not force:
            raise FileExistsError(f"技能数据集已存在: {out_ds / 'manifest.json'}（如需覆盖请传 --force）")
        out_ds.mkdir(parents=True, exist_ok=True)

        env = _plugin_env({
            "PACK": pack_name,
            "SKILL": skill,
            "UPSTREAM_DIR": str(upstream_skill_dir.resolve()),
            "OUT_DIR": str(out_ds),
            "SKILL_TYPE": skill_type,
            "PROFILE": profile,
        })

        argv = _format_cmd(
            self.plugin_cmd,
            {
                "pack": pack_name,
                "skill": skill,
                "upstream_dir": str(upstream_skill_dir.resolve()),
                "out_dir": str(out_ds),
                "skill_type": skill_type,
                "profile": profile,
            },
        )
        proc = subprocess.run(argv, env=env, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"外部出题插件执行失败 (rc={proc.returncode}): {self.plugin_cmd}")

        rc, pf_res = run_preflight(skill=skill, datasets_dir=out_ds, verbose=False)
        if rc != 0:
            raise RuntimeError(f"外部出题插件产出未通过 L3 预检: {pf_res['errors']}")

        manifest_p = out_ds / "manifest.json"
        return GeneratedSuiteResult(
            skill=skill,
            datasets_dir=out_ds,
            manifest_path=manifest_p,
            strategy_name=self.name,
            metadata={"plugin_cmd": self.plugin_cmd, "preflight": pf_res},
        )


class ExternalOptimizerPlugin:
    """External CLI L4 skill optimizer strictly restricted to dev diagnosis and static gate."""

    name = "external-cli-optimizer"

    def __init__(self, plugin_cmd: str) -> None:
        if not plugin_cmd.strip():
            raise ValueError("plugin_cmd 不能为空")
        self.plugin_cmd = plugin_cmd.strip()

    def optimize(
        self,
        *,
        skill: str,
        orig_dir: Path,
        out_cand_dir: Path,
        revision: str,
        diagnosis_path: Path | None = None,
        seed_cand_dir: Path | None = None,
        extra: dict[str, Any] | None = None,
    ) -> OptimizedCandidateResult:
        opts = dict(extra or {})
        if diagnosis_path is not None:
            if not diagnosis_path.is_file():
                raise FileNotFoundError(f"未找到诊断文件: {diagnosis_path}")
            diag_doc = json.loads(diagnosis_path.read_text(encoding="utf-8-sig"))
            if diag_doc.get("split") != "dev":
                raise PermissionError(
                    f"安全拦截：外部改写插件仅允许消费开发集诊断文件 (split='dev')，实际为 {diag_doc.get('split')!r}"
                )

        out_cand_dir = out_cand_dir.resolve()
        out_cand_dir.mkdir(parents=True, exist_ok=True)

        env = _plugin_env({
            "SKILL": skill,
            "ORIG_DIR": str(orig_dir.resolve()),
            "OUT_DIR": str(out_cand_dir),
            "REVISION": revision,
            "DIAGNOSIS": str(diagnosis_path.resolve()) if diagnosis_path else "",
            "SEED_DIR": str(seed_cand_dir.resolve()) if seed_cand_dir else "",
        })

        argv = _format_cmd(
            self.plugin_cmd,
            {
                "skill": skill,
                "orig_dir": str(orig_dir.resolve()),
                "out_dir": str(out_cand_dir),
                "revision": revision,
                "diagnosis": str(diagnosis_path.resolve()) if diagnosis_path else "",
                "seed_dir": str(seed_cand_dir.resolve()) if seed_cand_dir else "",
            },
        )
        proc = subprocess.run(argv, env=env, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"外部改写插件执行失败 (rc={proc.returncode}): {self.plugin_cmd}")

        if not (out_cand_dir / "SKILL.md").is_file():
            raise RuntimeError(f"外部改写插件产物缺少 SKILL.md: {out_cand_dir}")
        if (out_cand_dir / "scripts").exists():
            raise RuntimeError(f"外部改写插件产物严禁包含 scripts/: {out_cand_dir / 'scripts'}")

        anchors = list(opts.get("required_anchors") or [])
        goal_mode = str(opts.get("goal_mode") or "prune")
        max_chars_budget = opts.get("max_chars_budget")
        gate_res = evaluate_static_gate(
            candidate_dir=out_cand_dir,
            baseline_dir=orig_dir,
            anchors=anchors,
            goal_mode=goal_mode,
            max_chars_budget=int(max_chars_budget) if max_chars_budget is not None else None,
        )
        if not gate_res["passed"]:
            raise RuntimeError(f"外部改写插件产物未通过静态门: {gate_res}")

        return OptimizedCandidateResult(
            skill=skill,
            revision=revision,
            candidate_dir=out_cand_dir,
            strategy_name=self.name,
            changes_summary=str(opts.get("changes_summary") or f"external plugin: {self.plugin_cmd}"),
            metadata={"plugin_cmd": self.plugin_cmd, "static_gate": gate_res},
        )
