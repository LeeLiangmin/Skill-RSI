"""汇总各工作区技能的试点状态，重写 workspaces/README.md 中的“试点总览”表。

按各项目 pack.toml 定位题集与最终产物，只读取已入库的题集、state/、releases/、deliveries/
与项目内 samples/ 下的端到端样板，不访问上游或运行产物。
用法（仓库根目录）：python scripts/pilot_overview.py [--check]
  --check：只比对，表格与当前状态不一致时返回 1（可用于 CI）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skill_rsi.runtime.config import load_pack_config  # noqa: E402

README = ROOT / "workspaces" / "README.md"
START, END = "<!-- pilot-overview:start -->", "<!-- pilot-overview:end -->"


def _versions(d: Path) -> list[str]:
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.is_dir() else []


def rows() -> list[str]:
    out = []
    for toml in sorted((ROOT / "workspaces").glob("*/pack.toml")):
        pack = load_pack_config(str(toml.parent))
        skills = {p.stem for p in pack.state_dir.glob("*.json")} | set(_versions(pack.datasets_dir))
        for s in sorted(skills):
            st_p = pack.state_dir / f"{s}.json"
            st = json.loads(st_p.read_text(encoding="utf-8")) if st_p.is_file() else {}
            lock = "已锁版" if st.get("dataset_lock") else ("有题集未锁" if (pack.datasets_dir / s).is_dir() else "—")
            dec = st.get("decisions") or []
            verdict = f"{dec[-1]['verdict']}（{dec[-1]['version']}）" if dec else "—"
            rel = "、".join(_versions(pack.releases_dir / s)) or "—"
            dlv = "、".join(_versions(pack.deliveries_dir / s)) or "—"
            sample = toml.parent / "samples" / f"{s}-e2e"
            rel_s = f"{toml.parent.name}/samples/{sample.name}/"
            smp = f"[`{rel_s}`]({rel_s})" if sample.is_dir() else "—"
            out.append(f"| `{pack.name}` | `{s}` | {lock} | {rel} | {verdict} | {dlv} | {smp} |")
    return out


def table() -> str:
    head = ["| 项目 | 技能 | 题集 | 定稿 | 人工裁决 | 交付 | 端到端样板 |", "| --- | --- | --- | --- | --- | --- | --- |"]
    return "\n".join([START, *head, *rows(), END])


def main(argv: list[str]) -> int:
    text = README.read_text(encoding="utf-8")
    a, b = text.index(START), text.index(END) + len(END)
    new = text[:a] + table() + text[b:]
    if "--check" in argv:
        if new != text:
            print("workspaces/README.md 的试点总览已过期，请运行 python scripts/pilot_overview.py")
            return 1
        return 0
    README.write_text(new, encoding="utf-8")
    print(f"updated {README.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
