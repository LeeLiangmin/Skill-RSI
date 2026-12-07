# Changelog

## 1.0.0a1 (2026-12-07)

### Architecture & Packaging
- Reorganized engine from prototype `harness_core/` + `scripts/harness.py` into standard `src/skill_rsi/` package with `pyproject.toml` and `skill-rsi` CLI entrypoint.
- Packaged `runners/`, `docker/base-agent/`, and default config templates as internal `skill_rsi.assets` located via `runtime.assets` without `REPO_ROOT` assumptions.
- Physically separated tool repository from experimental workspaces (`skill-rsi-experiments/`) and external upstream/reference repos (`rustbot/`, `SkillEvaluator/`).
- Introduced `.artifacts/` process artifact layout (`candidates/`, `runs/`, `exports/`, `archive/`) separated from controlled workspace assets (`pack.toml`, `datasets/`, `state/`, `releases/`, `deliveries/`), with backward compatibility for flat legacy directories.
- Implemented three-layer host/workspace/CLI config resolution (`~/.config/skill-rsi/config.toml` / `SKILL_RSI_CONFIG` -> `--workspace` / `SKILL_RSI_WORKSPACE` / upward `pack.toml` -> CLI flags) and removed `rustbot` / `RustPilot` hardcoding.
- Added `examples/minimal-skill-pack/` and GitHub Actions CI workflow.
