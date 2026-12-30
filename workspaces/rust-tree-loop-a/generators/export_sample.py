"""Copy the pinned review's development files verbatim. Never synthesize a second task format."""

import hashlib
import re
import shutil
import tempfile
from pathlib import Path

from skill_rsi.core.evidence import fingerprint
from skill_rsi.core.fs import win_long_path
from skill_rsi.core.io import read_json, read_text
from skill_rsi.strategies.draft_generator import _extract_json_object

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples"
NATIVE = SAMPLE / "native"
INDEX = SAMPLE / "handoff.json"
STAGES = ("analysis", "design", "dev")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def review_path(index):
    path = (SAMPLE / index["review_dir"]).resolve()
    require(path.is_relative_to((ROOT / ".artifacts/runs").resolve()), "审题路径越界")
    require(path.name == index["review_id"] and path.parent.name == "reviews", "审题批次不一致")
    return path


def call_paths(index):
    """Only copy the three pinned development requests, never a whole trace directory."""
    review = review_path(index)
    require(len(index["calls"]) == len(STAGES), "缺少阶段调用")
    for stage, call in zip(STAGES, index["calls"], strict=True):
        path = (SAMPLE / call["trace"]).resolve()
        require(
            path.parent == review / "authoring" / stage and re.fullmatch(r"call-[\w-]+", path.name),
            f"{stage} 调用不属于当前批次",
        )
        yield path.relative_to(review), call


def inventory(root):
    root = win_long_path(root, always=True)
    require(root.is_dir(), f"未找到 {root}")
    result = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), f"不接受链接 {path.name}")
        if path.is_file():
            result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def selected_files(index):
    root = win_long_path(review_path(index), always=True)
    yield Path("objective.json")
    yield Path("dataset/manifest.json")
    yield Path("dataset/clauses.md")
    for rel, call in call_paths(index):
        request = read_json(root / rel / "request.json")
        require(set(request) <= {"model", "messages", "temperature", "thinking", "max_tokens"}, "请求含未授权字段")
        require(fingerprint(request) == call["request_ref"], "请求与批次不符")
        for name in ("request.json", "response.txt", "usage.json"):
            yield rel / name
    for name in inventory(root / "dataset/dev"):
        yield Path("dataset/dev") / name


def original_files(index):
    root = win_long_path(review_path(index), always=True)
    return {rel.as_posix(): root / rel for rel in selected_files(index)}


def verify_snapshot(folder, index):
    files = inventory(folder)
    require(fingerprint(files) == index["native_sha256"], "原生文件清单或内容已变化")
    for rel, _ in call_paths(index):
        response = _extract_json_object(read_text(folder / rel / "response.txt"))
        require(not any(v for k, v in response.items() if k.startswith("holdout_")), "开发返回包含留出内容")
    return files


def export():
    index = read_json(INDEX)
    source = original_files(index)
    if NATIVE.exists():
        files = verify_snapshot(NATIVE, index)
    else:
        with tempfile.TemporaryDirectory(dir=SAMPLE) as tmp:
            stage = Path(tmp) / "native"
            for name, path in source.items():
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
            files = verify_snapshot(stage, index)
            stage.rename(NATIVE)
    require(
        files == {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in source.items()},
        "快照与审题原件不同，拒绝覆盖",
    )
    print(f"{index['review_id']}，{len(files)} 份文件与原件逐字节一致。")


if __name__ == "__main__":
    export()
