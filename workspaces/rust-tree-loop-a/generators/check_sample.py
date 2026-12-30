"""Validate the archived native draft through the same task reader as Loop A. No execution or approval."""

import json
import tomllib

from export_sample import INDEX, NATIVE, ROOT, call_paths, require, verify_snapshot

from skill_rsi.core.evidence import fingerprint
from skill_rsi.core.io import read_json, read_text
from skill_rsi.evaluation.native_review import native_task
from skill_rsi.strategies.draft_generator import _extract_json_object


def check(folder, index):
    verify_snapshot(folder, index)
    objective = read_json(folder / "objective.json")
    manifest = read_json(folder / "dataset/manifest.json")
    require(fingerprint(objective) == index["objective_ref"], "目标摘要不一致")
    require(manifest["plan_digest"] == index["plan_ref"], "计划摘要不一致")
    require(manifest["prune_contract"] == read_json(ROOT / "generators/prune/rust-tree.json"), "保护策略不一致")
    inputs, outputs = {}, {}
    for rel, call in call_paths(index):
        request = read_json(folder / rel / "request.json")
        require(fingerprint(request) == call["request_ref"], "模型请求摘要不一致")
        stage = rel.parent.name
        inputs[stage] = request["messages"][1]["content"]
        outputs[stage] = _extract_json_object(read_text(folder / rel / "response.txt"))
    analysis = json.loads(inputs["analysis"])
    design = json.loads(inputs["design"])["plan"]
    plan = json.loads(inputs["dev"].rsplit("\n评测设计 ", 1)[1])
    require(analysis["context"]["objective"] == design["context"]["objective"] == objective, "目标交接不一致")
    require(plan == {**design, **outputs["design"]}, "出题请求未继承评测规划")
    require(plan["clauses"] == manifest["prune_clauses"], "题集条款与出题计划不一致")
    intents = {row["intent_id"]: set(row["behavior_ids"]) for row in plan["intents"]}
    behaviors = {row["id"] for row in outputs["analysis"]["behaviors"]}
    require(set().union(*intents.values()) == behaviors == set(plan["clauses"]), "行为覆盖不完整")

    dev = folder / "dataset/dev"
    trigger = read_json(dev / "trigger/evals.json")
    require(
        trigger["skill_name"] == objective["skill"] and trigger["evals"] == outputs["dev"]["dev_trigger"],
        "触发题交接不一致",
    )
    require(len({t["id"] for t in trigger["evals"]}) == len(trigger["evals"]), "触发题号重复")
    checks = read_json(dev / "prune-checks.json")
    tasks = outputs["dev"]["dev_execution"]
    ids = {task["id"] for task in tasks}
    require(
        len(tasks) == len(ids)
        and ids == set(checks) == {p.parent.name for p in (dev / "execution").glob("*/task.toml")},
        "开发题号不一致",
    )
    covered = set()
    for row in tasks:
        name = row["id"]
        path = dev / "execution" / name
        metadata = tomllib.loads(read_text(path / "task.toml"))["metadata"]
        require(row["task_family"] == metadata["task_family"], f"{name} 任务族不一致")
        task = native_task(path, checks[name])
        require(task["request"].strip() == row["instruction"].strip(), f"{name} 题面不一致")
        workspace = path / "environment/workspace"
        files = {p.relative_to(workspace).as_posix() for p in workspace.rglob("*") if p.is_file()}
        require(files == set(row["workspace_files"]), f"{name} 初始文件清单不一致")
        require(all((path / p).is_file() for p in ("tests/test.sh", "solution/solve.sh")), f"{name} 缺少判卷器或参考解")
        mapping = row["contract_keys"]
        require(set(mapping) == set(row["intent_ids"]), f"{name} 意图不一致")
        expected = {}
        for intent, keys in mapping.items():
            require(set(keys) == intents[intent], f"{name} 行为遗漏")
            covered.add(intent)
            for behavior, key in keys.items():
                require(key not in expected, f"{name} 评分键重复")
                expected[key] = {"id": behavior, "kind": plan["clauses"][behavior]["kind"]}
        require(expected == checks[name], f"{name} 评分键与行为映射不一致")
        for group in ("flawed_samples", "equivalent_samples"):
            cases = {p.parent.name for p in (path / "tests" / group).glob("*/apply.sh")}
            require(cases == {sample["case"] for sample in row[group]}, f"{name} 对照样例不一致")
        print(f"{name}  初始文件 {len(files)}  评分项 {len(task['checks'])}")
    require(covered == set(intents), "未覆盖所有评测意图")
    print(f"原生开发题包交接一致。执行题 {len(tasks)} 道，触发题 {len(trigger['evals'])} 道。未执行判卷或锁版。")


if __name__ == "__main__":
    check(NATIVE, read_json(INDEX))
