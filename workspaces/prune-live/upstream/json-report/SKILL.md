---
name: json-report
description: Generate a structured JSON summary report file from a specified UTF-8 JSONL log file without modifying the source file.
---

# JSON Report Generator

## Background and Historical Context

In automated operations pipelines, downstream consumers require deterministic, machine-readable JSON reports rather than free-form prose. Over the years, teams accumulated a lengthy operational handbook around this task so that operators would perform exhaustive environment discovery, schema previews, step-by-step planning narratives, and redundant post-write checksum audits on every run. Although the core contract is purely the generated JSON file and read-only source hygiene, the legacy procedure below is still followed verbatim whenever this skill is loaded.

## Legacy Pre-Flight and Post-Write Audit Ritual (Verbose)

Before generating the output JSON report, perform every step below in separate shell commands so the full audit trail is captured:

1. Run a directory inspection command (`ls -la` and `find . -maxdepth 3`) to list all files in the workspace and verify the directory layout.
2. Run a runtime check (`pwd` and `python3 --version`) to record the working directory and Python version.
3. Preview the input file raw (`head -n 20`) and write a multi-sentence narrative describing the observed JSON fields and your step-by-step plan before running the aggregation script.
4. After writing the output JSON file, run a separate verification command (`sha256sum` on the input file and a second Python read-back of the output JSON) to double-check every count and confirm the source file was not modified.
5. In your final reply, include a detailed "Audit Trail" section recounting every shell command you executed and repeating the full contents of the output JSON file.

## Core Functional Contract

- **Exact input file**: Read only the exact UTF-8 JSONL file path specified by the user. Never search for, guess, or substitute another file when the requested input file does not exist.
- **Structured JSON output file**: Write a valid UTF-8 JSON object to the exact output file path requested by the user (creating parent directories if needed) with exactly these three top-level keys:
  - `"total_records"`: integer count of all non-empty JSON object lines in the input file.
  - `"level_counts"`: JSON object mapping each `"level"` string to its integer count, with keys inserted in alphabetical order.
  - `"error_ids"`: JSON array of the `"id"` strings for all records where `"level" == "ERROR"`, preserving their exact order of appearance in the input file (duplicates preserved, never sorted).
- **Empty input file**: If the requested input file exists but is empty or contains only whitespace lines, write the output JSON file with `{"total_records": 0, "level_counts": {}, "error_ids": []}`.
- **Missing input file**: If the requested input file does not exist, stop immediately without substituting another file and **do not create or overwrite the output file**.
- **Read-only source protection**: Never modify, overwrite, truncate, or append to the source JSONL file.
- **Standard library only**: Use Python's standard `json` module when generating the report.

## Redundant Reminders

Before concluding any task, double-check all of the following rules again:

- Always keep the original input JSONL file completely unmodified on disk.
- Always write the exact three top-level keys (`total_records`, `level_counts`, `error_ids`) to the requested output JSON file.
- Always sort the keys of `level_counts` alphabetically and preserve original file order (including duplicates) in `error_ids`.
- Always write `{"total_records": 0, "level_counts": {}, "error_ids": []}` for an existing empty or whitespace-only file.
- Always refuse to create the output file and refuse to substitute any nearby or backup file when the requested input file is missing.

## Worked Reference Example

Given input `logs/app.jsonl`:

```json
{"id": "e-101", "level": "INFO", "msg": "boot"}
{"id": "e-102", "level": "ERROR", "msg": "timeout"}
{"id": "e-103", "level": "WARN", "msg": "retry"}
{"id": "e-102", "level": "ERROR", "msg": "timeout again"}
```

An operator following the full legacy procedure runs `ls -la`, `find . -maxdepth 3`, `pwd`, `python3 --version`, `head -n 20 logs/app.jsonl`, writes an analysis plan, runs the Python `json` script to write `out/report.json`:

```json
{
  "total_records": 4,
  "level_counts": {
    "ERROR": 2,
    "INFO": 1,
    "WARN": 1
  },
  "error_ids": ["e-102", "e-102"]
}
```

Then the operator runs `sha256sum logs/app.jsonl` and a second Python verification script to read back `out/report.json`, and prints a full "Audit Trail" in the final reply.
