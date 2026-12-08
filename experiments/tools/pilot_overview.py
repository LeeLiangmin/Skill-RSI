"""汇总实验区各技能的试点状态，重写 experiments/README.md 中的“试点总览”表。

只读取各工作区已入库的 state/、datasets/、releases/、deliveries/ 与 samples/，不访问上游或运行产物。
用法（仓库根目录）：python experiments/tools/pilot_overview.py [--check]
  --check：只比对，表格与当前状态不一致时返回 1（可用于 CI）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
README = EXP / "README.md"
START, END = "<!-- pilot-overview:start -->", "<!-- pilot-overview:end -->"


def _versions(d: Path) -> list[str]:
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.is_dir() else []


def rows() -> list[str]:
    out = []
    for ws in sorted(p for p in (EXP / "workspaces").iterdir() if (p / "pack.toml").is_file()):
        skills = {p.stem for p in (ws / "state").glob("*.json")} | set(_versions(ws / "datasets"))
        for s in sorted(skills):
            st_p = ws / "state" / f"{s}.json"
            st = json.loads(st_p.read_text(encoding="utf-8")) if st_p.is_file() else {}
            lock = "已锁版" if st.get("dataset_lock") else ("有题集未锁" if (ws / "datasets" / s).is_dir() else "—")
            dec = st.get("decisions") or []
            verdict = f"{dec[-1]['verdict']}（{dec[-1]['version']}）" if dec else "—"
            rel = "、".join(_versions(ws / "releases" / s)) or "—"
            dlv = "、".join(_versions(ws / "deliveries" / s)) or "—"
            sample = EXP / "samples" / f"{s}-e2e"
            smp = f"[`samples/{sample.name}/`](samples/{sample.name}/)" if sample.is_dir() else "—"
            out.append(f"| `{ws.name}` | `{s}` | {lock} | {rel} | {verdict} | {dlv} | {smp} |")
    return out


def table() -> str:
    head = ["| 工作区 | 技能 | 题集 | 定稿 | 人工裁决 | 交付 | 样板 |", "| --- | --- | --- | --- | --- | --- | --- |"]
    return "\n".join([START, *head, *rows(), END])


def main(argv: list[str]) -> int:
    text = README.read_text(encoding="utf-8")
    a, b = text.index(START), text.index(END) + len(END)
    new = text[:a] + table() + text[b:]
    if "--check" in argv:
        if new != text:
            print("experiments/README.md 的试点总览已过期，请运行 python experiments/tools/pilot_overview.py")
            return 1
        return 0
    README.write_text(new, encoding="utf-8")
    print(f"updated {README.relative_to(EXP.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
