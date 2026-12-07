"""静态检查、预检、物理指标统计、准入判定、双盲评审与报告导出层（L3）。"""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS: dict[str, tuple[str, str]] = {
    "evaluate_probe_results": (".dataset_probes", "evaluate_probe_results"),
    "build_dev_diagnosis_payload": (".diagnosis", "build_dev_diagnosis_payload"),
    "compute_routing_hint": (".diagnosis", "compute_routing_hint"),
    "render_dev_diagnosis": (".diagnosis", "render_dev_diagnosis"),
    "evaluate_six_rule_gate": (".gate", "evaluate_six_rule_gate"),
    "check_candidate_and_anchors": (".preflight", "check_candidate_and_anchors"),
    "check_execution_dir": (".preflight", "check_execution_dir"),
    "check_trigger_file": (".preflight", "check_trigger_file"),
    "hash_workspace": (".preflight", "hash_workspace"),
    "run_preflight": (".preflight", "run_preflight"),
    "check_anchors": (".static_gate", "check_anchors"),
    "evaluate_static_gate": (".static_gate", "evaluate_static_gate"),
    "extract_frontmatter": (".static_gate", "extract_frontmatter"),
    "has_frontmatter_changed": (".static_gate", "has_frontmatter_changed"),
    "measure_skill_text": (".static_gate", "measure_skill_text"),
    "detect_trial_skill_activation": (".summarize_run", "detect_trial_skill_activation"),
    "export_trial_artifacts": (".summarize_run", "export_trial_artifacts"),
    "summarize_job": (".summarize_run", "summarize_job"),
    "analyze_trial_tool_efficiency": (".token_metrics", "analyze_trial_tool_efficiency"),
    "collect_trial_tokens": (".token_metrics", "collect_trial_tokens"),
    "collect_trial_turns_and_refs": (".token_metrics", "collect_trial_turns_and_refs"),
    "compute_physical_token_comparison": (".token_metrics", "compute_physical_token_comparison"),
    "get_trial_physical_tokens": (".token_metrics", "get_trial_physical_tokens"),
    "parse_iso": (".token_metrics", "parse_iso"),
    "summary_physical_token_stats": (".token_metrics", "summary_physical_token_stats"),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    submod_name, attr_name = target
    mod = importlib.import_module(submod_name, package=__name__)
    val = getattr(mod, attr_name)
    globals()[name] = val
    return val
