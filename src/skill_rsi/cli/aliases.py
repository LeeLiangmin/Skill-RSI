"""`v1.0` 命令名与参数名到分组写法的映射：`v2.x` 中继续生效并提示弃用，`v3.0` 删除。

弃用名称在解析前改写为新写法，因此不出现在 `--help` 中。
"""

from __future__ import annotations

from skill_rsi.core.config_schema import deprecation_notice

TOP_LEVEL_ALIASES: dict[str, list[str]] = {
    "pack": ["workspace"],
    "skill": ["dataset"],
    "preflight": ["dataset", "preflight"],
    "iterate": ["dev", "iterate"],
    "ledger": ["dev", "ledger"],
    "evolve": ["dev", "evolve"],
    "freeze": ["release", "freeze"],
    "ship": ["release", "ship"],
    "deliver": ["release", "deliver"],
    "batch-matrix": ["release", "batch-matrix"],
    "diagnose": ["tool", "diagnose"],
    "static-gate": ["tool", "static-gate"],
    "accept": ["tool", "accept"],
    "judge": ["tool", "judge"],
    "export": ["tool", "export"],
    "sync": ["tool", "sync"],
}
SUB_ALIASES: dict[str, dict[str, str]] = {"dataset": {"lock-dataset": "lock", "init": "generate"}}
FLAG_ALIASES: dict[str, str] = {
    "--pack": "--workspace",
    "--candidate": "--revision",
    "--seed-candidate": "--seed-revision",
    "--target": "--arm",
}


_LEGACY_TOOL_RUN_FLAGS = ("--target", "--arm", "--split", "--track")


def normalize_argv(argv: list[str]) -> list[str]:
    """把弃用的命令名与参数名改写为新写法，每种弃用名称输出一行提示。"""
    out = list(argv)
    if out and out[0] == "run" and any(tok.partition("=")[0] in _LEGACY_TOOL_RUN_FLAGS for tok in out[1:]):
        deprecation_notice("命令 `run`（单套执行）已弃用，请改用 `skill-rsi tool run`")
        out = ["tool", "run", *out[1:]]
    elif out and out[0] in TOP_LEVEL_ALIASES:
        new = TOP_LEVEL_ALIASES[out[0]]
        deprecation_notice(f"命令 `{out[0]}` 已弃用，请改用 `skill-rsi {' '.join(new)}`")
        out = [*new, *out[1:]]
    if len(out) >= 2 and out[1] in SUB_ALIASES.get(out[0], {}):
        new_sub = SUB_ALIASES[out[0]][out[1]]
        deprecation_notice(f"命令 `{out[0]} {out[1]}` 已弃用，请改用 `skill-rsi {out[0]} {new_sub}`")
        out[1] = new_sub
    for i, tok in enumerate(out):
        name, sep, value = tok.partition("=")
        if name in FLAG_ALIASES:
            deprecation_notice(f"参数 `{name}` 已弃用，请改用 `{FLAG_ALIASES[name]}`")
            out[i] = FLAG_ALIASES[name] + sep + value
    return out
