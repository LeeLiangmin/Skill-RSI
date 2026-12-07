# Changelog

## 1.0.0a2 (2026-12-07)

### Core Architecture & RSI Loop
- Added unified `Objective` contract (`src/skill_rsi/core/objectives.py`) supporting `prune`, `enhance`, `repair`, and `adapt` modes across static and 6-rule dynamic gates.
- Split monolithic `strategies/gepa.py` into reusable `patcher.py`, `pareto.py`, and `reflector.py` modules while preserving backward-compatible re-exports.
- Added built-in `DiagnosisGuidedRewriter` (`strategies/diagnosis_rewriter.py`) for dev-only targeted single-round optimization.
- Split `workflow/orchestrator.py` into `execution/suite_runner.py`, `workflow/admin_flow.py`, `workflow/dev_flow.py`, `workflow/release_flow.py`, and modular `cli/cmd_*.py` subpackages.
- Implemented `skill-rsi iterate` controlled closed-loop controller (`workflow/rsi_controller.py`) with budget/patience early stopping, AC-10.2 static-gate pre-check, holdout lock enforcement, and JSONL checkpoint ledger (`workflow/ledger.py`, `skill-rsi ledger`).
- Enhanced `export_review_pack()` to emit zero-external-dependency offline `REPORT.html` alongside `REPORT.md`.

## 1.0.0a1 (2026-12-07)

### Architecture & Packaging
- Reorganized engine from prototype `harness_core/` + `scripts/harness.py` into standard `src/skill_rsi/` package with `pyproject.toml` and `skill-rsi` CLI entrypoint.
- Packaged `runners/`, `docker/base-agent/`, and default config templates as internal `skill_rsi.assets` located via `runtime.assets` without `REPO_ROOT` assumptions.
- Physically separated tool repository from experimental workspaces (`skill-rsi-experiments/`) and external upstream/reference repos (`rustbot/`, `SkillEvaluator/`).
- Introduced `.artifacts/` process artifact layout (`candidates/`, `runs/`, `exports/`, `archive/`) separated from controlled workspace assets (`pack.toml`, `datasets/`, `state/`, `releases/`, `deliveries/`), with backward compatibility for flat legacy directories.
- Implemented three-layer host/workspace/CLI config resolution (`~/.config/skill-rsi/config.toml` / `SKILL_RSI_CONFIG` -> `--workspace` / `SKILL_RSI_WORKSPACE` / upward `pack.toml` -> CLI flags) and removed `rustbot` / `RustPilot` hardcoding.
- Added `examples/minimal-skill-pack/` and GitHub Actions CI workflow.
