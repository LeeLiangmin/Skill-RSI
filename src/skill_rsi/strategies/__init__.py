"""L4 出题与改写策略层（默认内置策略 + 可插拔外部 CLI 适配器）。"""

from .cli_plugins import ExternalGeneratorPlugin, ExternalOptimizerPlugin
from .diagnosis_rewriter import DiagnosisGuidedRewriter
from .gepa import GepaSkillOptimizer, run_gepa_evolution
from .protocol import (
    GeneratedSuiteResult,
    OptimizedCandidateResult,
    SkillOptimizerStrategy,
    TaskGeneratorStrategy,
)
from .scaffold_generator import ScaffoldTaskGenerator, init_pack_workspace, init_skill_scaffold

__all__ = [
    "DiagnosisGuidedRewriter",
    "ExternalGeneratorPlugin",
    "ExternalOptimizerPlugin",
    "GeneratedSuiteResult",
    "GepaSkillOptimizer",
    "OptimizedCandidateResult",
    "ScaffoldTaskGenerator",
    "SkillOptimizerStrategy",
    "TaskGeneratorStrategy",
    "init_pack_workspace",
    "init_skill_scaffold",
    "run_gepa_evolution",
]
