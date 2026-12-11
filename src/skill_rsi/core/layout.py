"""产物路径与文件名的唯一来源。

本机路径以 `PackConfig` 解析出的受控资产目录（`[layout]`）与过程产物目录（`.artifacts/`）为根；
远端路径为相对执行后端 `remote_root` 的 POSIX 路径。运行记录与审阅包始终按目标指纹 `<agent>__<model>` 隔离。
引擎包内其他模块不得自行拼写这些路径，由 `tests/unit/test_architecture_boundaries.py` 校验。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .fs import win_long_path
from .models import PackConfig

# 文件名
SUMMARY_FILE = "summary.json"
PROBES_REPORT_FILE = "probes-report.json"
LEDGER_FILE = "ledger.jsonl"
JOURNAL_FILE = "journal.jsonl"
DECISION_FILE = "decision.json"
REVIEW_MANIFEST_FILE = "manifest.json"

# 引擎自用目录（以 `_` 开头，连字符分词）
BATCH_MATRIX_DIR = "_batch-matrix"
REMOTE_STAGED_MATRIX_DIR = "_staged-matrix"
ROTATED_HOLDOUT_DIR = "rotated-holdout"

# 执行后端 `remote_root` 下的顶层目录
REMOTE_PACKS_DIR = "packs"
REMOTE_STAGED_DIR = "staged"


def job_name(split: str, track: str, arm_tag: str, tag: str = "") -> str:
    """运行目录名的唯一生成规则：`<split>-<track>-<arm>[-<tag>]`。

    dev 上 `tag` 为 attempts>1 时的 `Nx`；留出集上为版本号（如 `holdout-execution-release-v1`）。
    """
    return f"{split}-{track}-{arm_tag}-{tag}" if tag else f"{split}-{track}-{arm_tag}"


def attempts_tag(attempts: int) -> str:
    return f"{attempts}x" if attempts > 1 else ""


def remote_pack_rel(pack: PackConfig) -> str:
    return f"{REMOTE_PACKS_DIR}/{pack.name}"


def remote_image_build_rel(name: str) -> str:
    """镜像构建上下文的远端暂存目录。"""
    return f"{REMOTE_STAGED_DIR}/image-build-{name}"


def remote_staged_globs() -> list[str]:
    """`env prune` 清理的远端暂存目录匹配式（含 v1.x 遗留位置）。"""
    return [
        f"{REMOTE_STAGED_DIR}/*",
        f"{REMOTE_PACKS_DIR}/*/_staged*",
        f"{REMOTE_PACKS_DIR}/*/runs/_staged*",
        f"{REMOTE_PACKS_DIR}/*/runs/*/_staged*",
    ]


def remote_pack_toml_rel(pack: PackConfig) -> str:
    return f"{remote_pack_rel(pack)}/pack.toml"


def remote_upstream_root_rel(pack: PackConfig) -> str:
    return f"{remote_pack_rel(pack)}/upstream-skills"


def remote_datasets_root_rel(pack: PackConfig) -> str:
    return f"{remote_pack_rel(pack)}/datasets"


def remote_releases_root_rel(pack: PackConfig) -> str:
    return f"{remote_pack_rel(pack)}/releases"


def batch_matrix_dir(pack: PackConfig, tag: str) -> Path:
    """联合触发回归的本机目录：`.artifacts/runs/<fp>/_batch-matrix/<tag>/`。"""
    return pack.runs_dir / pack.target.fingerprint / BATCH_MATRIX_DIR / tag


def remote_batch_matrix_rel(pack: PackConfig, tag: str) -> str:
    return f"{remote_pack_rel(pack)}/runs/{pack.target.fingerprint}/{BATCH_MATRIX_DIR}/{tag}"


def remote_staged_matrix_rel(pack: PackConfig, tag: str) -> str:
    return f"{remote_pack_rel(pack)}/{REMOTE_STAGED_MATRIX_DIR}/{tag}"


@dataclass(frozen=True)
class SkillLayout:
    """单个技能在一个工作区与目标指纹下的全部产物位置。"""

    pack: PackConfig
    skill: str

    # ------------------------------------------------------------ 受控资产

    @property
    def dataset_dir(self) -> Path:
        return self.pack.datasets_dir / self.skill

    @property
    def state_file(self) -> Path:
        return self.pack.state_dir / f"{self.skill}.json"

    @property
    def releases_dir(self) -> Path:
        return self.pack.releases_dir / self.skill

    def release_dir(self, version: str) -> Path:
        return self.releases_dir / version

    @property
    def deliveries_dir(self) -> Path:
        return self.pack.deliveries_dir / self.skill

    def delivery_dir(self, version: str) -> Path:
        return self.deliveries_dir / version

    # ------------------------------------------------------------ 过程产物

    @property
    def candidates_dir(self) -> Path:
        return self.pack.candidates_dir / self.skill

    def candidate_dir(self, revision: str) -> Path:
        return self.candidates_dir / revision

    @property
    def runs_dir(self) -> Path:
        return self.pack.runs_dir / self.pack.target.fingerprint / self.skill

    @property
    def exports_dir(self) -> Path:
        return self.pack.exports_dir / self.pack.target.fingerprint / self.skill

    def export_dir(self, version: str) -> Path:
        return self.exports_dir / version

    def decision_file(self, version: str) -> Path:
        return self.export_dir(version) / DECISION_FILE

    def rotated_holdout_dir(self, rot_id: str) -> Path:
        return self.pack.archive_dir / ROTATED_HOLDOUT_DIR / self.skill / rot_id

    # ------------------------------------------------------------ 运行目录内的文件

    def job_dir(self, job: str) -> Path:
        return self.runs_dir / job

    def summary_file(self, job: str) -> Path:
        return self.job_dir(job) / SUMMARY_FILE

    @property
    def probes_report(self) -> Path:
        return self.runs_dir / PROBES_REPORT_FILE

    @property
    def checkpoints_dir(self) -> Path:
        return win_long_path(self.runs_dir / "checkpoints", always=True)

    @property
    def workflow_lock(self) -> Path:
        return self.pack.runs_dir / "_locks" / f"{self.skill}.lock"

    def remote_checkpoint_rel(self, job: str) -> str:
        return f"{self.remote_runs_rel}/checkpoints/{job}"

    @property
    def ledger_file(self) -> Path:
        return self.runs_dir / LEDGER_FILE

    @property
    def journal_file(self) -> Path:
        return self.runs_dir / JOURNAL_FILE

    def diagnosis_file(self, revision: str, tag: str = "") -> Path:
        name = f"diagnosis-{revision}-{tag}.json" if tag else f"diagnosis-{revision}.json"
        return self.runs_dir / name

    def dev_gate_file(self, revision: str) -> Path:
        return self.runs_dir / f"dev-gate-{revision}.json"

    def dev_judge_file(self, revision: str) -> Path:
        return self.runs_dir / f"dev-judge-{revision}.json"

    def holdout_gate_file(self, version: str) -> Path:
        return self.runs_dir / f"holdout-gate-{version}.json"

    def holdout_judge_file(self, version: str) -> Path:
        return self.runs_dir / f"holdout-judge-{version}.json"

    def evolve_dir(self, revision: str) -> Path:
        return self.runs_dir / f"evolve-{revision}"

    @property
    def trial_cache_dir(self) -> Path:
        return self.runs_dir / "_trial-cache"

    @property
    def rejected_edits_file(self) -> Path:
        return self.runs_dir / "rejected-edits.json"

    # ------------------------------------------------------------ 远端（相对 remote_root）

    @property
    def remote_runs_rel(self) -> str:
        return f"{remote_pack_rel(self.pack)}/runs/{self.pack.target.fingerprint}/{self.skill}"

    def remote_dataset_rel(self, split: str = "") -> str:
        base = f"{remote_datasets_root_rel(self.pack)}/{self.skill}"
        return f"{base}/{split}" if split else base

    @property
    def remote_candidates_rel(self) -> str:
        return f"{remote_pack_rel(self.pack)}/candidates/{self.skill}"

    def remote_candidate_rel(self, revision: str) -> str:
        return f"{self.remote_candidates_rel}/{revision}"

    @property
    def remote_releases_rel(self) -> str:
        return f"{remote_releases_root_rel(self.pack)}/{self.skill}"

    def remote_release_rel(self, version: str) -> str:
        return f"{self.remote_releases_rel}/{version}"

    @property
    def remote_upstream_rel(self) -> str:
        return f"{remote_upstream_root_rel(self.pack)}/{self.skill}"


def skill_layout(pack: PackConfig, skill: str) -> SkillLayout:
    return SkillLayout(pack, skill)
