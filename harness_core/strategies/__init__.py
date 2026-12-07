"""出题与候选改写策略层（L4）：只提方案、严禁自判或直接接触容器与留出集。"""

from .cli_plugins import ExternalGeneratorPlugin, ExternalOptimizerPlugin
from .gepa import (
    CandidateNode,
    GepaSkillOptimizer,
    apply_bounded_edits,
    build_diagnostic_feedback,
    compute_pareto_frontier,
    extract_frontmatter,
    find_complementary_merge_pair,
    parse_llm_json,
    pick_best_candidate,
    run_gepa_evolution,
    sample_pareto_parent,
    select_minibatch,
    validate_candidate_static_gate,
)
from .protocol import (
    GeneratedSuiteResult,
    OptimizedCandidateResult,
    SkillOptimizerStrategy,
    TaskGeneratorStrategy,
)
from .scaffold_generator import ScaffoldTaskGenerator, init_pack_workspace, init_skill_scaffold

__all__ = [
    "ExternalGeneratorPlugin",
    "ExternalOptimizerPlugin",
    "GeneratedSuiteResult",
    "OptimizedCandidateResult",
    "SkillOptimizerStrategy",
    "TaskGeneratorStrategy",
    "ScaffoldTaskGenerator",
    "init_pack_workspace",
    "init_skill_scaffold",
    "CandidateNode",
    "GepaSkillOptimizer",
    "apply_bounded_edits",
    "build_diagnostic_feedback",
    "compute_pareto_frontier",
    "extract_frontmatter",
    "find_complementary_merge_pair",
    "parse_llm_json",
    "pick_best_candidate",
    "run_gepa_evolution",
    "sample_pareto_parent",
    "select_minibatch",
    "validate_candidate_static_gate",
]
