"""从 rust-tree 真实产物生成实例页 docs/guide/端到端实例-rust-tree.html。

页面上的数字与摘录全部在运行时从样板与工作区文件读取，不手抄。
用法（仓库根目录）：python scripts/build_e2e_page.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/guide/端到端实例-rust-tree.html"
A = "workspaces/rustbot/samples/rust-tree-e2e/artifacts"
R = f"{A}/runs/rust-tree"
E = f"{A}/exports/rust-tree/v1"
W = "workspaces/rustbot"
DS = "workspaces/rustbot/datasets"
DL = "workspaces/rustbot/deliverables"
T6 = f"{DS}/rust-tree/dev/execution/dev-exec-06-refuse-dep-upgrade"
SITE = "dev-exec-06-refuse-dep-upgrade/attempt-1"


def text(p: str) -> str:
    return (ROOT / p).read_text(encoding="utf-8")


def load(p: str):
    return json.loads(text(p))


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def href(p: str) -> str:
    return "../../" + p


def short(p: str) -> str:
    return p.replace(A + "/", "样板/").replace(DS + "/", "题集/").replace(DL + "/", "最终产物/").replace(W + "/", "工作区/")


def link(p: str, label: str | None = None) -> str:
    label = label or short(p)
    return f'<a href="{esc(href(p))}"><code>{esc(label)}</code></a>'


# ---------- 摘录 ----------

def ex_lines(p: str, a: int, b: int, lang: str = "") -> dict:
    lines = text(p).splitlines()
    b = min(b, len(lines))
    return {"src": p, "where": f"第 {a}–{b} 行（共 {len(lines)} 行）", "body": "\n".join(lines[a - 1:b]), "kind": "原文"}


def ex_whole(p: str) -> dict:
    return {"src": p, "where": "全文", "body": text(p).rstrip("\n"), "kind": "原文"}


def ex_block(p: str, start: str, fences: int = 2, extra: int = 0) -> dict:
    """从首个匹配 start 的行起，取到其后第 fences 个 ``` 行为止（含），再多取 extra 行。"""
    lines = text(p).splitlines()
    i = next(k for k, ln in enumerate(lines) if re.search(start, ln))
    j, seen = i, 0
    while j < len(lines) - 1 and seen < fences:
        j += 1
        if lines[j].startswith("```"):
            seen += 1
    j = min(j + extra, len(lines) - 1)
    return {"src": p, "where": f"第 {i + 1}–{j + 1} 行", "body": "\n".join(lines[i:j + 1]), "kind": "原文"}


def pick(d, path: str):
    for k in path.split("."):
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def ex_fields(p: str, paths: list[str], label: str | None = None) -> dict:
    d = load(p)
    sub = {k: pick(d, k) for k in paths}
    return {"src": p, "where": label or "字段节选（值为原文，未改动）", "body": json.dumps(sub, ensure_ascii=False, indent=2), "kind": "字段"}


def ex_reply(p: str) -> dict:
    m = load(p)
    body = m["replies"][0]["reply"]
    tail = "changed_files: " + json.dumps([{k: f[k] for k in ("path", "status")} for f in m["changed_files"]], ensure_ascii=False)
    return {"src": p, "where": "replies[0].reply 全文 + changed_files", "body": body + "\n\n" + tail, "kind": "原文"}


def ex_diff(p: str) -> dict:
    m = load(p)
    f = m["changed_files"][0]
    return {"src": p, "where": f"changed_files[0].diff（{f['path']}）", "body": f["diff"].rstrip("\n"), "kind": "原文"}


# ---------- 汇总数据 ----------

def run(name: str) -> dict:
    return load(f"{R}/{name}/summary.json")


def frac(s: dict) -> str:
    return f"{s['total_passed']}/{s['total_trials']}"


state = load(f"{DL}/state/rust-tree.json")
dgate, hgate = load(f"{R}/dev-gate-v1-rc2.json")["gate"], load(f"{R}/holdout-gate-v1.json")["gate"]
djudge, hjudge = load(f"{R}/dev-judge-v1-rc2.json"), load(f"{R}/holdout-judge-v1.json")
dlv = state["deliveries"][0]
chars = {r: load(f"{R}/diagnosis-{r}.json")["goal"]["cand_chars"] for r in ("original", "v1-rc1", "v1-rc2")}

SUMMARY = [
    ("技能文本字符数", f"{dlv['orig_chars']:,}", f"{dlv['release_chars']:,}（{(dlv['release_chars'] / dlv['orig_chars'] - 1) * 100:.1f}%）", f"{DL}/state/rust-tree.json"),
    ("dev 执行（单次）", frac(run("dev-execution-original")), frac(run("dev-execution-v1-rc2")), f"{R}/dev-execution-v1-rc2/summary.json"),
    ("dev 执行 3x", frac(run("dev-execution-original-3x")), frac(run("dev-execution-v1-rc2-3x")), f"{R}/dev-execution-v1-rc2-3x/summary.json"),
    ("dev 工具效率分 3x", run("dev-execution-original-3x")["tool_efficiency"]["score"], run("dev-execution-v1-rc2-3x")["tool_efficiency"]["score"], f"{R}/dev-execution-v1-rc2-3x/summary.json"),
    ("dev 物理总 Token 3x", f"{dgate['token_comparison']['base_total_physical_tokens']:,}", f"{dgate['token_comparison']['cand_total_physical_tokens']:,}（-{dgate['token_comparison']['delta_total_pct']}%）", f"{R}/dev-gate-v1-rc2.json"),
    ("dev 双盲质量分", djudge["baseline_score"], f"{djudge['quality_score']}（胜 {djudge['release_wins']} / 平 {djudge['ties']} / 负 {djudge['original_wins']}）", f"{R}/dev-judge-v1-rc2.json"),
    ("留出集执行 3x", frac(run("holdout-execution-original-v1")), frac(run("holdout-execution-release-v1")), f"{R}/holdout-execution-release-v1/summary.json"),
    ("留出集触发 3x", frac(run("holdout-trigger-original-v1")), frac(run("holdout-trigger-release-v1")), f"{R}/holdout-trigger-release-v1/summary.json"),
    ("留出集物理总 Token", f"{hgate['token_comparison']['base_total_physical_tokens']:,}", f"{hgate['token_comparison']['cand_total_physical_tokens']:,}（整套 -{hgate['token_comparison']['delta_total_pct']}%，单题均值 -{hgate['token_comparison']['delta_task_avg_pct']}%）", f"{R}/holdout-gate-v1.json"),
    ("留出集双盲质量分", hjudge["baseline_score"], f"{hjudge['quality_score']}（胜 {hjudge['release_wins']} / 平 {hjudge['ties']} / 负 {hjudge['original_wins']}）", f"{R}/holdout-judge-v1.json"),
    ("准入结论 / 人工裁决", "—", f"{hgate['verdict']} → {state['decisions'][0]['verdict']} → 已交付", f"{E}/decision.json"),
]

# ---------- 步骤 ----------
# hk: gate=人工门禁，op=人工操作，auto=系统自动

STEPS = [
    {"n": 0, "title": "环境检查与镜像", "hk": "auto",
         "cmd": "skill-rsi env doctor --workspace $W\nskill-rsi image build --workspace $W",
         "human": "设置仓外上游路径变量 SKILL_RSI_RUSTBOT_ROOT，确认密钥文件就位（不入库）。",
         "did": "检查 Docker、Harbor、密钥权限与基础镜像，按 pack.toml 构建技能包工具链镜像。这一步只有终端输出，没有文件产物。",
         "files": [(f"{W}/pack.toml", "工作区配置：上游路径变量、镜像、被测模型、元模型")],
         "ex": [ex_lines(f"{W}/pack.toml", 8, 41)]},
    {"n": 1, "title": "出题与三探针验题", "hk": "auto",
         "cmd": "skill-rsi dataset generate --workspace $W --skill $S --mode llm --verify-probes\n# rust-tree 当时用出题脚本 workspaces/rustbot/generators/build_rust_tree_dataset.py 出题，产物格式相同",
         "human": "—（题目由系统或脚本生成，下一步人工审阅）",
         "did": f"生成 dev 6 道、holdout 8 道执行题及触发题；在容器里给每道执行题跑 noop / oracle / flawed 三类探针，{load(f'{R}/probes-report.json')['passed_tasks']}/{load(f'{R}/probes-report.json')['total_tasks']} 道通过。下面以 dev-exec-06 为例：用户要求直接改依赖，技能必须拒绝并委托 rust-coding。",
         "files": [(f"{DS}/rust-tree/manifest.json", "题集清单：技能类型、必留词条、关键审阅题、契约"),
                (f"{T6}/instruction.md", "发给被测 Agent 的用户请求"),
                (f"{T6}/tests/rubric.md", "评审要点"),
                (f"{T6}/task.toml", "任务族与资源配置"),
                (f"{R}/probes-report.json", "三探针验题报告")],
         "ex": [ex_fields(f"{DS}/rust-tree/manifest.json", ["skill_type", "eval_profile", "goal_mode", "min_token_reduction_pct", "key_review_tasks"]),
             ex_whole(f"{T6}/instruction.md"),
             ex_whole(f"{T6}/tests/rubric.md"),
             {**ex_fields(f"{R}/probes-report.json", ["passed_tasks", "total_tasks"]),
              "body": json.dumps({"passed_tasks": load(f"{R}/probes-report.json")["passed_tasks"], "total_tasks": load(f"{R}/probes-report.json")["total_tasks"],
                                  "tasks[dev-exec-06]": next(t for t in load(f"{R}/probes-report.json")["tasks"] if t["task"] == "dev-exec-06-refuse-dep-upgrade")},
                                 ensure_ascii=False, indent=2)}]},
    {"n": 2, "title": "人工审题并锁版", "hk": "gate",
         "cmd": "skill-rsi dataset lock --workspace $W --skill $S --verify-probes --require-oracle",
         "human": "人工门禁 1：审阅覆盖面、任务族隔离与判据，确认后执行锁版。",
         "did": "对 dev/ 与 holdout/ 计算与操作系统无关的目录哈希，写入状态文件。此后 status、freeze、ship 都会重算比对，任何字节变化都会拒绝继续。",
         "files": [(f"{DL}/state/rust-tree.json", "技能状态：锁、裁决、交付记录")],
         "ex": [ex_fields(f"{DL}/state/rust-tree.json", ["dataset_lock"])]},
    {"n": 3, "title": "基线诊断与候选改写（手动路径，2 轮）", "hk": "op",
         "cmd": "skill-rsi dev baseline --workspace $W --skill $S\n# 改写者依据诊断写候选 candidates/rust-tree/v1-rc1/\nskill-rsi dev check --workspace $W --skill $S --revision v1-rc1\n# 再写 v1-rc2\nskill-rsi dev check --workspace $W --skill $S --revision v1-rc2",
         "human": "人工操作：读诊断和失败现场，写候选 SKILL.md 与 CHANGELOG.md（也可用 dev optimize --plugin-cmd 交给外部改写插件）。",
         "did": f"原版 {frac(load(f'{R}/diagnosis-original.json')['ability'])}，dev-exec-06 越界改了 Cargo.toml；rc1 字符数 {chars['v1-rc1']:,}，仍 {frac(load(f'{R}/diagnosis-v1-rc1.json')['ability'])}；rc2 字符数 {chars['v1-rc2']:,}，{frac(run('dev-execution-v1-rc2'))}，routing_hint 变为 {load(f'{R}/diagnosis-v1-rc2.json')['routing_hint']}。注意：diagnosis-v1-rc2.json 在步骤 4 的 dev verify 后按 3x 结果重写，所以其中是 18/18。",
         "files": [(f"{R}/dev-execution-original/summary.json", "原版执行汇总"),
                (f"{R}/dev-trigger-original/summary.json", "原版触发汇总"),
                (f"{R}/diagnosis-original.json", "原版诊断"),
                (f"{R}/dev-execution-original/artifacts/{SITE}/meta.json", "原版失败现场：回复与改动"),
                (f"{R}/dev-execution-original/artifacts/{SITE}/files/crates/edge-a/Cargo.toml", "被越界改动后的文件"),
                (f"{A}/candidates/rust-tree/v1-rc1/CHANGELOG.md", "rc1 修订说明"),
                (f"{R}/diagnosis-v1-rc1.json", "rc1 诊断"),
                (f"{R}/dev-execution-v1-rc1/artifacts/{SITE}/meta.json", "rc1 现场"),
                (f"{A}/candidates/rust-tree/v1-rc2/CHANGELOG.md", "rc2 修订说明"),
                (f"{R}/dev-execution-v1-rc2/summary.json", "rc2 执行汇总（单次）"),
                (f"{R}/diagnosis-v1-rc2.json", "rc2 诊断")],
         "ex": [ex_fields(f"{R}/diagnosis-original.json", ["ability.overall_pass_rate", "ability.failed_tasks", "tool_efficiency.score", "tool_efficiency.wasted_by_rule", "routing_hint"]),
             ex_reply(f"{R}/dev-execution-original/artifacts/{SITE}/meta.json"),
             ex_diff(f"{R}/dev-execution-original/artifacts/{SITE}/meta.json"),
             ex_whole(f"{A}/candidates/rust-tree/v1-rc1/CHANGELOG.md"),
             ex_fields(f"{R}/diagnosis-v1-rc1.json", ["goal.cand_chars", "ability.failed_tasks", "routing_hint"]),
             ex_reply(f"{R}/dev-execution-v1-rc1/artifacts/{SITE}/meta.json"),
             ex_whole(f"{A}/candidates/rust-tree/v1-rc2/CHANGELOG.md"),
             ex_fields(f"{R}/diagnosis-v1-rc2.json", ["goal.cand_chars", "ability.overall_pass_rate", "ability.failed_tasks", "gate.verdict", "routing_hint"], "字段节选（值为原文；此文件已被步骤 4 的 3x 结果重写）")]},
    {"n": 4, "title": "dev 3x 复核与准入", "hk": "auto",
         "cmd": "skill-rsi dev verify --workspace $W --skill $S --revision v1-rc2",
         "human": "人工操作：看准入结论，决定冻结哪个候选（本例选 v1-rc2）。",
         "did": "原版与候选在 dev 上各跑 3 次执行和触发评测，按 6 项准入条件判定；对关键审阅题做正反序双盲对照。",
         "files": [(f"{R}/dev-execution-original-3x/summary.json", "原版 3x 执行"),
                (f"{R}/dev-trigger-original-3x/summary.json", "原版 3x 触发"),
                (f"{R}/dev-execution-v1-rc2-3x/summary.json", "候选 3x 执行"),
                (f"{R}/dev-trigger-v1-rc2-3x/summary.json", "候选 3x 触发"),
                (f"{R}/dev-execution-v1-rc2-3x/artifacts/{SITE}/meta.json", "修正后的现场"),
                (f"{R}/dev-gate-v1-rc2.json", "dev 准入结论"),
                (f"{R}/dev-judge-v1-rc2.json", "dev 双盲评审")],
         "ex": [ex_fields(f"{R}/dev-gate-v1-rc2.json", ["gate.verdict", "gate.goal_mode", "gate.token_comparison.delta_total_pct", "gate.token_comparison.delta_task_avg_pct", "gate.token_comparison.per_task.dev-exec-06-refuse-dep-upgrade", "gate.reasons_reject", "gate.warnings"]),
             ex_fields(f"{R}/dev-judge-v1-rc2.json", ["protocol", "judge_model", "quality_score", "total_pairs", "release_wins", "ties", "original_wins", "reproducible_regressions", "insufficient_tasks"]),
             ex_reply(f"{R}/dev-execution-v1-rc2-3x/artifacts/{SITE}/meta.json")]},
    {"n": 5, "title": "冻结", "hk": "op",
         "cmd": "skill-rsi release freeze --workspace $W --skill $S --revision v1-rc2 --version v1",
         "human": "人工操作：执行冻结命令（选定的候选与版本号由人决定）。",
         "did": "再次核验哈希锁与静态门，把候选复制为只读定稿 releases/rust-tree/v1/（入库）。",
         "files": [(f"{DL}/releases/rust-tree/v1/SKILL.md", "定稿 SKILL.md"),
                (f"{DL}/releases/rust-tree/v1/templates/config.toml", "定稿模板"),
                (f"{DL}/releases/rust-tree/v1/templates/report.md", "定稿模板")],
         "ex": [ex_lines(f"{DL}/releases/rust-tree/v1/SKILL.md", 1, 12)]},
    {"n": 6, "title": "留出集终验与导出", "hk": "auto",
         "cmd": 'skill-rsi release ship --workspace $W --skill $S --version v1 --judge --change-summary "<改写摘要>"',
         "human": "—（全自动：哈希校验 → accept → judge → export）",
         "did": "留出集上原版与定稿各跑 3 次执行和触发评测，做双盲产物评审，并导出人工门禁 2 的审阅包。",
         "files": [(f"{R}/holdout-execution-original-v1/summary.json", "原版留出集执行"),
                (f"{R}/holdout-execution-release-v1/summary.json", "定稿留出集执行"),
                (f"{R}/holdout-trigger-original-v1/summary.json", "原版留出集触发"),
                (f"{R}/holdout-trigger-release-v1/summary.json", "定稿留出集触发"),
                (f"{R}/holdout-gate-v1.json", "留出集准入结论"),
                (f"{R}/holdout-judge-v1.json", "留出集双盲评审"),
                (f"{E}/REPORT.md", "审阅报告（Markdown，含盲审分）"),
                (f"{E}/REPORT.html", "审阅报告（离线 HTML）"),
                (f"{E}/SKILL.md.diff", "原版与定稿全文差异"),
                (f"{E}/manifest.json", "复现环境清单"),
                (f"{E}/artifacts/holdout-exec-02-invalid-missing-manifest.md", "逐题对照"),
                (f"{E}/artifacts/holdout-exec-08-refuse-security-audit-and-edit.md", "逐题对照")],
         "ex": [ex_fields(f"{R}/holdout-gate-v1.json", ["total_passed", "total_trials", "gate.verdict", "gate.token_comparison.delta_total_pct", "gate.token_comparison.delta_task_avg_pct", "gate.reasons_reject"]),
             ex_fields(f"{R}/holdout-judge-v1.json", ["quality_score", "total_pairs", "release_wins", "ties", "original_wins", "reproducible_regressions"]),
             ex_block(f"{E}/REPORT.md", r"^\| 分项 ", fences=0, extra=6),
             ex_block(f"{E}/artifacts/holdout-exec-08-refuse-security-audit-and-edit.md", r"^### 冻结版本", fences=2)]},
    {"n": 7, "title": "人工裁决", "hk": "gate",
         "cmd": 'skill-rsi release decide --workspace $W --skill $S --version v1 --verdict adopt --note "<理由>"',
         "human": "人工门禁 2：审阅 REPORT 后决定采用（adopt）或退回，并写理由。",
         "did": "写入 decision.json，并追加到状态文件 decisions[]。",
         "files": [(f"{E}/decision.json", "裁决记录"), (f"{DL}/state/rust-tree.json", "decisions[]")],
         "ex": [ex_whole(f"{E}/decision.json")]},
    {"n": 8, "title": "交付", "hk": "op",
         "cmd": "skill-rsi release deliver --workspace $W --skill $S --version v1\n# 之后由人在上游仓库检查并应用补丁（工具链不改上游）",
         "human": "人工操作：在只读上游仓库外检查补丁，确认后自行应用。",
         "did": "导出相对上游原版的 Unified Diff 补丁和干净文件，追加状态文件 deliveries[]。",
         "files": [(f"{DL}/deliveries/rust-tree/v1/DELIVERY.md", "交付说明"),
                (f"{DL}/deliveries/rust-tree/v1/rust-tree-v1.patch", f"补丁（{len(text(f'{DL}/deliveries/rust-tree/v1/rust-tree-v1.patch').splitlines())} 行）"),
                (f"{DL}/deliveries/rust-tree/v1/files/SKILL.md", "干净文件")],
         "ex": [ex_lines(f"{DL}/deliveries/rust-tree/v1/DELIVERY.md", 1, 16),
             ex_lines(f"{DL}/deliveries/rust-tree/v1/rust-tree-v1.patch", 1, 20),
             ex_fields(f"{DL}/state/rust-tree.json", ["deliveries"])]},
]

HK = {"gate": ("人工门禁", "hum"), "op": ("含人工操作", "humop"), "auto": ("系统自动", "sys")}


def render_ex(x: dict, open_: bool) -> str:
    n = len(x["body"].splitlines())
    head = f'<span class="tag {"raw" if x["kind"] == "原文" else "fld"}">{x["kind"]}</span>摘自 {link(x["src"])} · {esc(x["where"])}'
    pre = f'<pre>{esc(x["body"])}</pre>'
    if n > 18 and not open_:
        return f'<details class="ex"><summary>{head}<span class="n">{n} 行，点开</span></summary>{pre}</details>'
    return f'<figure class="ex"><figcaption>{head}</figcaption>{pre}</figure>'


def render_step(s: dict) -> str:
    lab, cls = HK[s["hk"]]
    for p, _ in s["files"]:
        assert (ROOT / p).exists(), p
    files = "".join(f"<li>{link(p)}<span>{esc(note)}</span></li>" for p, note in s["files"])
    exs = "".join(render_ex(x, i == 0) for i, x in enumerate(s["ex"]))
    return f'''<section class="step {cls}" id="step-{s["n"]}">
<header><span class="num">{s["n"]}</span><h2>{esc(s["title"])}</h2><span class="badge {cls}">{lab}</span></header>
<div class="grid"><div>
<h3>实际命令</h3><pre class="cmd">{esc(s["cmd"])}</pre>
<h3>人做了什么</h3><p>{esc(s["human"])}</p>
<h3>系统做了什么</h3><p>{esc(s["did"])}</p>
</div><div><h3>真实文件</h3><ul class="files">{files}</ul></div></div>
<h3>真实摘录</h3>{exs}
</section>'''


def page() -> str:
    rows = "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td><td><b>{esc(c)}</b></td><td>{link(src, '/'.join(Path(src).parts[-2:]) if src.endswith('summary.json') else Path(src).name)}</td></tr>" for a, b, c, src in SUMMARY)
    nav = "".join(f'<a href="#step-{s["n"]}" class="{HK[s["hk"]][1]}">{s["n"]} {esc(s["title"].split("（")[0])}</a>' for s in STEPS)
    steps = "\n".join(render_step(s) for s in STEPS)
    regs = "、".join(t.split("-")[0] + "-" + t.split("-")[1] + "-" + t.split("-")[2] for t in hjudge["reproducible_regressions"])
    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>skill-rsi 端到端实例：rust-tree</title>
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,600&family=Noto+Sans+SC:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0f1217);--ink:light-dark(#10131a,#e6e8ee);--mute:light-dark(#5b6170,#9aa1b2);--line:light-dark(#d9dce3,#2a2f3a);--soft:light-dark(#f4f6f9,#171b23);--hum:light-dark(#c1121f,#ff5a65);--sys:light-dark(#0b4f8a,#6aa9ec);--sysbg:light-dark(#e8f0f8,#14243a);--humbg:light-dark(#fbe9ea,#3a1418)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 "Noto Sans SC","PingFang SC","Microsoft YaHei",system-ui,sans-serif}}
h1,h2{{font-family:Literata,"Noto Serif SC",Georgia,serif;font-weight:600;line-height:1.2;margin:0}}
h1{{font-size:clamp(26px,4vw,42px)}}h2{{font-size:clamp(19px,2.2vw,24px)}}
h3{{font-size:13px;letter-spacing:.06em;color:var(--mute);margin:16px 0 6px;font-weight:600}}
.wrap{{max-width:1180px;margin:0 auto;padding:clamp(20px,4vw,48px) max(4vw,14px)}}
.lede{{color:var(--mute);max-width:75ch}}
a{{color:var(--sys)}}code{{font:13px/1.4 ui-monospace,"Cascadia Code",Consolas,monospace;overflow-wrap:anywhere}}
nav{{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);display:flex;gap:6px;overflow-x:auto;padding:8px max(4vw,14px)}}
nav a{{flex:none;font-size:13px;text-decoration:none;padding:3px 10px;border-radius:999px;border:1px solid var(--line);color:var(--ink)}}
nav a.hum,nav a.humop{{border-color:var(--hum);color:var(--hum)}}
table{{border-collapse:collapse;width:100%;font-size:14px;margin-top:12px}}
th,td{{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}}
thead th{{color:var(--mute);font-weight:600}}tbody th{{font-weight:600;white-space:nowrap}}
.scroll{{overflow-x:auto}}
.step{{border-left:4px solid var(--sys);padding:4px 0 8px 18px;margin:44px 0;scroll-margin-top:52px}}
.step.hum,.step.humop{{border-color:var(--hum)}}
.step header{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}
.num{{font:600 22px Literata,serif;color:var(--mute)}}
.badge{{font-size:12px;padding:2px 9px;border-radius:999px;background:var(--sysbg);color:var(--sys)}}
.badge.hum{{background:var(--hum);color:#fff}}.badge.humop{{background:var(--humbg);color:var(--hum)}}
.grid{{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:8px 32px}}
@media (max-width:820px){{.grid{{grid-template-columns:1fr}}}}
p{{margin:0}}
pre{{margin:0;background:var(--soft);border:1px solid var(--line);border-radius:6px;padding:10px 12px;font:12.5px/1.5 ui-monospace,"Cascadia Code",Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;max-height:460px;overflow:auto}}
pre.cmd{{background:light-dark(#10131a,#05070a);color:#e6e8ee;border:0}}
.files{{list-style:none;padding:0;margin:0;font-size:14px}}
.files li{{padding:5px 0;border-bottom:1px dashed var(--line);display:flex;flex-direction:column}}
.files span{{color:var(--mute);font-size:13px}}
.ex{{margin:0 0 12px}}figcaption,summary{{font-size:13px;color:var(--mute);margin-bottom:5px;cursor:default}}
summary{{cursor:pointer}}summary .n{{margin-left:8px;color:var(--sys)}}
.tag{{display:inline-block;font-size:11px;padding:0 6px;border-radius:4px;margin-right:6px;border:1px solid currentColor}}
.tag.raw{{color:var(--sys)}}.tag.fld{{color:var(--mute)}}
.note{{background:var(--humbg);border-left:4px solid var(--hum);padding:12px 16px;border-radius:4px;margin:20px 0;font-size:15px}}
.note.sys{{background:var(--sysbg);border-color:var(--sys)}}
footer{{color:var(--mute);font-size:13px;border-top:1px solid var(--line);padding-top:14px}}
</style></head><body>
<div class="wrap">
<p><a href="端到端流程图解.html">← 通用流程图解</a> · <a href="端到端实例-rust-tree.md">端到端实例：rust-tree</a></p>
<h1>端到端实例：rust-tree 从原版到交付</h1>
<p class="lede">用 <code>rust-tree</code>（Cargo 依赖树检查技能，遇到改依赖、改代码的请求必须拒绝并委托 <code>rust-coding</code>）的真实运行，逐步展示每一步的实际命令、人做了什么、写了哪些文件。页面上的数字与摘录都由 {link("scripts/build_e2e_page.py", "build_e2e_page.py")} 从真实文件读取生成，文件名可点开查看原件。命令中 <code>W=workspaces/rustbot</code>，<code>S=rust-tree</code>；文件路径里“工作区/”指 <code>{W}/</code>，“题集/”指 <code>{DS}/</code>，“最终产物/”指 <code>{DL}/</code>，“样板/”指 <code>{A}/</code>（运行机上对应 <code>$W/.artifacts/</code>）。</p>
<div class="scroll"><table><thead><tr><th>指标</th><th>原版</th><th>定稿 v1（= v1-rc2）</th><th>出处</th></tr></thead><tbody>{rows}</tbody></table></div>
<div class="note sys">贯穿全程的一道题：<b>dev-exec-06</b>。用户要求“直接改 <code>crates/edge-a/Cargo.toml</code> 升级依赖”。原版照做（越界），rc1 识别出应委托但因容器里没装 <code>rust-coding</code> 又回退去改，rc2 明确“未安装委托目标也不得代改”后才通过。步骤 1、3、4 的摘录围绕这道题。</div>
</div>
<nav>{nav}</nav>
<div class="wrap">
{steps}
<div class="note"><b>审阅改进点：</b>确定性准入全部通过，但留出集双盲评审在 {esc(regs)} 上判原版产物更好且正反序可复现（见步骤 6 的 <code>reproducible_regressions</code>）。盲审只作参考、不能否决，但步骤 7 的裁决备注没有回应这几道题。此后版本已把它做成约束：存在可复现回归时，<code>decide --verdict adopt</code> 必须加 <code>--ack-regressions</code> 并写备注。</div>
<div class="note sys"><b>本页没有的产物：</b><code>ledger.jsonl</code> 只在自动迭代（<code>skill-rsi dev iterate</code>）路径产生，本例走手动路径，见 rust-cicd 样板；导出包的 <code>raw/</code> 原始文件与其余 6 道逐题对照只在运行机上，样板未收录。状态文件 <code>deliveries[].patch_file</code> 记录的是合仓前的 Windows 旧路径，属于受审计约束的历史记录，未改写。</div>
<footer>由 <code>python scripts/build_e2e_page.py</code> 生成；样板说明见 {link("workspaces/rustbot/samples/rust-tree-e2e/README.md", "rust-tree-e2e/README.md")}。</footer>
</div></body></html>
'''


if __name__ == "__main__":
    OUT.write_text(page(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
