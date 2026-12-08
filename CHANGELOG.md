# Changelog

## Unreleased

### v2.0 phase 4: lint and doc debt
- `pyproject.toml` now lists the ruff rules explicitly (`[tool.ruff.lint] select`), so results no longer change with ruff's default rule set; full-width punctuation rules (`RUF001`–`RUF003`) are ignored for the Chinese text, and nested `with` (`SIM117`) is allowed in tests. `ruff check src tests scripts` passes and runs in CI; the dev extra requires `ruff>=0.15,<1`.
- `except Exception` narrowed to the errors that can actually occur (mostly `OSError`/`ValueError` around JSON/TOML parsing) at 25 sites. Two intentional broad catches remain, annotated: the GEPA reflection call, and strategy proposals in `dev iterate`, which now re-raise `ExecutionEnvironmentError` (exit `4`) instead of logging it as a rejected proposal and continuing. `dataset lock --verify-probes` likewise lets environment errors exit `4` instead of `1`.
- CI preflight uses `skill-rsi dataset preflight`.
- Docs: `repair` and `adapt` are described as implemented (gate criteria via the `Objective` interface, no live pilot yet) rather than planned; the leftover v1.0 target markers are removed.

### v2.0 phase 3: process stages, command contracts and CLI groups
- Each skill's stage is recorded in `state/<skill>.json` (`stage`, `revision`, `version`) with an append-only `stage_history[]` (`from`, `to`, `command`, `step_id`, `transitioned_at_utc`). The first stage-advancing command on a v1 state file first writes the stage inferred from disk as a `migrate` entry.
- Command contracts (`skill_rsi.workflow.stages`): `dataset generate|lock|rotate-holdout`, `dev baseline|check|optimize|evolve|iterate|verify` and `release freeze|ship|decide|deliver` check the current stage and, where required, the holdout hash lock before running; otherwise they exit `3` with the current stage, the required stages and the suggested command, and write nothing but the journal entry. Beyond the spec draft: `release ship` also runs from `holdout_done`, `dev baseline` from `rejected` returns to `baselined`, and `dev iterate --auto-verify` with an `adopt` dev gate reaches `dev_verified`.
- Execution journal: every contract command, successful or not, appends a `skill-rsi/journal-step` line to `.artifacts/runs/<fp>/<skill>/journal.jsonl` (argv, start/finish time, exit code, target fingerprint, upstream commit, `pack.toml` and effective-config hashes, stage before/after, `--allow-unverified`/`--ack-regressions` overrides, outputs collapsed per run/candidate/release directory with `sha256` for controlled assets). The `step_id` matches the `stage_history[]` entry.
- CLI regrouped by stage: `env`, `image`, `workspace {init, list, status, config show}`, `status`, `dataset {generate, preflight, lock, rotate-holdout}`, `dev {baseline, check, optimize, evolve, iterate, verify, ledger}`, `release {freeze, ship, decide, deliver, batch-matrix}`, `tool {run, diagnose, static-gate, accept, judge, export, sync}`. The v1 top-level commands (`preflight`, `iterate`, `freeze`, `ship`, `run`, ...), `pack`, `skill`, `dataset init`/`lock-dataset` and the flags `--pack`, `--candidate`, `--seed-candidate`, `--target` are rewritten to the new form with a stderr deprecation notice and hidden from `--help`; they are removed in 3.0. `tool run` selects the arm with `--arm`.
- Exit codes: `0` success, `1` judgment failed, `2` usage/config error or unreadable record version, `3` precondition not met (stage, hash lock, missing prerequisite, immutable artifact), `4` execution environment error (`ExecutionEnvironmentError` from the executor and suite runner) or interrupt. `release freeze` without a dev gate now exits `3`.
- `status` reads the recorded stage (inferred stages are marked `*`), reports `inconsistent` with the differences when the record disagrees with the files on disk, shows `TAMPERED` in the Lock column, suggests the next grouped command, lists skills that only have a state file, and supports `--skill` and `--json`.
- Docs: the v2.0 markers in `docs/product/` are removed, the command-contract table and S-8 describe the implemented behaviour, and the guides use the grouped command names.

### v2.0 phase 2: startup configuration
- New config schema (`skill_rsi.core.config_schema`) registering every table and key of `pack.toml` and the host config. Unknown tables or keys, wrong types, out-of-range values and TOML syntax errors fail every subcommand with exit code `2`; the message names the file, table, key and allowed values, and suggests a close key name. A missing workspace or a missing `--host-config`/`SKILL_RSI_CONFIG` file also exits `2`.
- Both config files declare `schema_version = 2` at the top. Files without it are read as version 1 with a deprecation notice; the three in-repo workspaces and the bundled `harness.example.toml` now declare it. Add `schema_version = 2` to your own `~/.config/skill-rsi/config.toml` to silence the notice.
- Priority is now default < host < pack < env < CLI: `SKILL_RSI_WSL_DISTRO` overrides an `[executor] wsl_distro` set in `pack.toml` (previously the pack value won).
- Deprecated names keep working in 2.x with a one-line stderr notice and are removed in 3.0: `SKILL_HARNESS_CONFIG`, `harness.toml` in the current directory, and the `[target]` table name. Strategy plugins now receive `SKILL_RSI_*` environment variables; the `SKILL_HARNESS_*` names are still passed alongside.
- New `skill-rsi workspace config show [--json]`: the effective value and source (`default`, `host`, `pack`, `env`, `cli`) of every config item; credential settings show only the variable name and whether it is set.
- `workspace init` generates the same structure as the in-repo projects: `pack.toml` with `schema_version = 2` and a `[layout]` pointing `state`/`releases`/`deliveries` at `deliverables/`, a `README.md` skeleton, `datasets/`, `deliverables/{state,releases,deliveries}/`, `docker/` and a `.gitignore` for `.artifacts/` (created on first write, no longer at init). Without `--out-dir` it creates `workspaces/<name>/` when the current directory has `workspaces/`, otherwise `./<name>/`. An upstream inside the workspace or the same git repository is written as a relative path; otherwise as `${SKILL_RSI_<PACK>_ROOT}` with setup examples printed, never as a host absolute path. `init_pack_workspace()` no longer takes `repo_root`.

### v2.0 phase 1: unified IO and artifact layout
- Version bumped to `2.0.0.dev0`. The v2.0 target specs (process stages, artifact structure, startup configuration) are written into `docs/product/` (`01`, `02`, `04`, `06`); this phase implements the IO and artifact-structure parts.
- New `skill_rsi.core.io`: every file write, copy and delete in the engine goes through it (UTF-8 without BOM, LF, atomic temp-file + `os.replace`, fsync'd JSON Lines appends, one JSON format). Bundled `assets/` scripts that run inside the execution environment are out of scope.
- New `skill_rsi.core.layout`: the single source of artifact directory and file names (`SkillLayout`, `job_name`, remote paths, batch-matrix and staging dirs). Architecture tests now forbid direct file writes outside `core/io.py`/`core/fs.py` and artifact path literals outside `core/layout.py`/`core/models.py`.
- Record headers: state, run summary, probes report, diagnosis, gate, judge, ledger event, review manifest and decision records carry `schema` (`skill-rsi/<kind>`), `schema_version` (`1`) and `engine_version`. Records without a header are read as version `0`; a newer `schema_version` or a mismatched `schema` is rejected. Ledger lines use `recorded_at_utc` (`timestamp_utc` still read); review manifests use `decided_at_utc`.
- `runs/` and `exports/` always include the target-fingerprint level: `.artifacts/runs/<agent>__<model>/<skill>/` and `.artifacts/exports/<agent>__<model>/<skill>/<version>/`, also on the execution backend. The joint trigger regression moved to `runs/<fp>/_batch-matrix/<tag>/`.
- Immutable artifacts: `deliver` requires the latest decision for that version to be `adopt` and refuses to overwrite an existing delivery directory (exit code `3`); `freeze --force` refuses to overwrite a frozen version that already has a holdout result (exit code `3`); `dataset init`/`generate` refuse to regenerate a locked dataset (exit code `3`); `rotate-holdout` refuses an existing backup directory.
- `infer_skill_status(pack, skill)` derives its directories from the layout (was `infer_skill_status(pack, skill, runs_dir, exports_dir)`).
- Migration: move existing local run directories from `.artifacts/runs/<skill>/` to `.artifacts/runs/<agent>__<model>/<skill>/` (and `.artifacts/exports/<skill>/` likewise); runs from v1.x used the default fingerprint `opencode__deepseek-compat-deepseek-flash` unless the workspace configured another target. Locked datasets, state and deliveries are unchanged and their hash locks still verify.

### Monorepo consolidation
- Merged the former standalone `skill-rsi-experiments` repository into `experiments/` with full history preserved; moved `research/` to `docs/research/`; added `docs/guide/端到端讲解手册.md`.
- Added `${NAME}` path variables in `pack.toml` (environment variable first, then host config `[paths]` table); `env doctor` and `status` warn on unresolved variables. `rustbot` workspace now locates its out-of-repo upstream via `SKILL_RSI_RUSTBOT_ROOT`.
- Fixed OS-dependent ordering in `compute_dir_tree_sha256` that made Windows-created holdout locks report `holdout_tampered` on Linux/macOS; ordering is now case-insensitive per path component, so existing locks verify unchanged on all platforms.
- Consolidated built-in model/endpoint defaults into `skill_rsi.core.defaults`; shell runners now require an explicit `--model`.
- Scaffolded `clauses.md` records the upstream path relative to the workspace instead of a host absolute path.
- Added architecture checks (package must not reference `experiments/`; workspace relative paths must stay in-repo), hash-lock integrity tests for in-repo experiments, and CI checks for `py-ops` preflight and wheel/sdist exclusion of `experiments/`. CI now runs `pytest`.

### Human gate 2
- Offline `REPORT.html` now shows the blind A/B artifact quality score and lists `reproducible_regressions`.
- Fixed offline `REPORT.html` cards reading wrong scorecard keys (trigger/execution scores showed `0.0`, tool efficiency `N/A`).
- `decide --verdict adopt` refuses to record when the holdout judge reports reproducible regressions, unless `--ack-regressions` is given with a non-empty `--note`; acknowledged tasks are saved as `acknowledged_regressions`.

### Artifact hygiene
- Run directory names now come from a single helper `job_name()` (`<split>-<track>-<arm>[-<tag>]`); `iterate` usage accounting and `dev check` baseline lookup honour the attempts tag, and `dev check` prints which baseline run it compared against.
- `dev verify` writes `diagnosis-<rev>-<N>x.json` instead of overwriting the `dev check` result `diagnosis-<rev>.json`.
- Newly written state, delivery, review-pack and ledger records no longer contain host absolute paths: `patch_file`, `backup_dir` and `current_diagnosis_path` are workspace-relative; `DELIVERY.md` names the upstream skill and commit instead of a host path; `manifest.json`/`REPORT.md` show workspace-relative or bare directory names. Older records with absolute paths are still read.
- Removed the legacy flat-layout fallback (`<workspace>/runs|candidates|exports|archive`) and `resolve_existing_local_runs_dir`; all reads and writes use `<workspace>/.artifacts/`. Migration: move any legacy top-level directories into `.artifacts/`.
- GEPA working files moved from `runs/<skill>/<rev>/` to `runs/<skill>/evolve-<rev>/`.

### Dataset probes
- Flawed-sample probes now accept the flat `expect.json` style (`{"overall": 0.0, "<contract>": 0.0|1.0}`) used by the `rustbot` datasets and check every listed contract; previously only `overall` was checked for that style. Re-evaluating the recorded `rust-tree` (5 samples) and `rust-cicd` (7 samples) probe rewards under the new rule still passes.
- Added `docs/product/06-产物结构.md` (artifact naming, per-step inventory and file fields) and rewrote `docs/product/03-出卷与判卷.md` (dataset layout, generation, preflight and three-probe verification).

### Repository layout by project
- New optional `[layout]` table in `pack.toml` (`datasets`, `state`, `releases`, `deliveries`), resolved relative to the workspace and allowing `${NAME}` variables; unknown keys are rejected. Unset keys default to the same-named subdirectory of the workspace, so existing workspaces are unaffected. Process artifacts stay in `<workspace>/.artifacts/`; remote sync still maps to the fixed remote layout.
- `PackConfig.rel()` writes paths under the workspace or any layout directory as workspace-relative.
- Replaced `experiments/` with self-contained projects under `workspaces/<pack>/`: `pack.toml`, `docker/`, in-repo `upstream/`, `generators/`, `datasets/`, `deliverables/{releases,deliveries,state}/` (via `[layout]`) and `samples/` (selected run artifacts). The top level now holds only code (`src/`, `tests/`, `scripts/`), `docs/` and `workspaces/`. The minimal example became `workspaces/minimal` (pack name `minimal`). Old reports moved to `docs/slides/` and `docs/archive/`; helper scripts to `scripts/`. Locked assets were moved byte-for-byte and all hash locks still verify.
- Added `docs/README.md` (doc index), `docs/guide/端到端实例-rust-tree.md` (a full real run: every task, contract, command and per-task result), `docs/guide/端到端对照-rust-cicd.md`, and a README per project. `scripts/pilot_overview.py` writes the pilot table into `workspaces/README.md`; CI checks it with `--check`.
- Architecture checks forbid the package from referencing `workspaces/` or `docs/`; CI preflight and wheel/sdist exclusion follow the new layout.

## 1.0.0 (2026-12-07)

### General Availability Release
- Closed the qualitative `dev-judge` feedback loop (`DiagnosisGuidedRewriter`, `skill-rsi iterate --seed-revision`, task-level `summarize_judge_tasks` regression aggregation, and `parse_judge_json` malformed-quote recovery with automatic API retries in `evaluation/judge.py`).
- Switched `evaluation` and `workflow` package `__init__.py` exports to PEP 562 lazy loading to eliminate `runpy` `RuntimeWarning` noise when executing submodules via `python -m`.
- Completed end-to-end live WSL 2 + Docker verification across `rust-cicd` (`dev` 3x -> `freeze v1` -> `ship` 3x holdout -> blind A/B `judge` -> offline `REPORT.html` -> Human Gate 2 `reject` catching real `holdout-exec-03` overfitting) and cross-domain `py-ops` (`py-log-audit`).
- Added top-level `skill-rsi -V` / `--version` CLI support and verified clean wheel/sdist builds plus external-venv installation smoke tests.

## 1.0.0a3 (2026-12-07)

### LLM Draft Generation & Cross-Domain Live Verification
- Added built-in L4 LLM-assisted dataset generator `DraftTaskGenerator` (`src/skill_rsi/strategies/draft_generator.py`) with automatic clause extraction, disjoint `task_family` and workspace hash enforcement, `run_preflight` validation, and WSL `--remote-generate` delegation (`skill-rsi dataset generate --mode llm --verify-probes`).
- Added Windows extended-length path helpers (`src/skill_rsi/core/fs.py`) to prevent `MAX_PATH` (`WinError 3`) failures during deep container artifact pulls and export tree copies.
- Added WSL remote rewrite bridge (`--remote-rewrite` in `workflow/dev_flow.py`, `orchestrator.py`, and `rsi_controller.py`) so host-isolated secrets in WSL remain inaccessible to Windows.
- Fixed baseline `ready_to_verify` early-exit bug (`evaluation/diagnosis.py`, `workflow/rsi_controller.py`), excluded generated candidate `CHANGELOG.md` from `evaluation/static_gate.py` and runner active skill copies, and verified cross-domain end-to-end closed loops on both `rust-cicd` and non-Rust `py-log-audit` (`skill-harness/base-agent:latest`).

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
