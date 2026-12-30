"""Descriptor for a Harbor task whose environment is already built and pinned."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

NATIVE_MODE = "native-harbor-v1"
NATIVE_DESCRIPTOR = "assessment-native.json"


def native_image(task_dir: Path) -> str | None:
    descriptor = tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8-sig"))
    metadata = descriptor.get("metadata", {})
    sidecar = task_dir / NATIVE_DESCRIPTOR
    binding = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.is_file() else None
    mode = binding.get("format") if binding is not None else metadata.get("execution_environment")
    if mode is None:
        return None
    if mode != NATIVE_MODE:
        raise ValueError(f"未知执行环境 {mode!r}")
    environment = descriptor.get("environment", {})
    image = binding.get("image") if binding is not None else environment.get("docker_image")
    if not isinstance(image, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("原生任务须绑定本地镜像的完整 sha256 ID")
    if environment.get("workdir", "/workspace") != "/workspace":
        raise ValueError("原生任务须使用 /workspace")
    if (task_dir / "steps").exists():
        raise ValueError("原生环境试点暂只接受单步任务")
    if any((task_dir / "environment" / name).exists() for name in ("docker-compose.yaml", "docker-compose.yml")):
        raise ValueError("原生环境试点暂不支持 Docker Compose")
    if descriptor.get("verifier", {}).get("env") or descriptor.get("solution", {}).get("env"):
        raise ValueError("原生环境试点暂不支持判卷或参考解的额外环境变量")
    return image


def native_family(task_dir: Path) -> str:
    sidecar = task_dir / NATIVE_DESCRIPTOR
    if sidecar.is_file():
        return str(json.loads(sidecar.read_text(encoding="utf-8")).get("task_family") or "").strip()
    return ""


def bind_runtime_image(text: str, image: str) -> str:
    """Set the image and Skill path in the disposable Harbor task configuration."""
    section = re.search(r"(?m)^\s*\[\s*environment\s*\][^\S\n]*(?:#.*)?$", text)
    settings = f'docker_image = {json.dumps(image)}\nskills_dir = "/opt/pilot-skills"\n'
    if section is None:
        bound = text.rstrip() + "\n\n[environment]\n" + settings + 'workdir = "/workspace"\n'
    else:
        next_section = re.search(r"(?m)^\s*\[", text[section.end() :])
        end = section.end() + next_section.start() if next_section else len(text)
        body = text[section.end() : end]
        body = re.sub(r"(?m)^[^\S\n]*(?:docker_image|skills_dir)[^\S\n]*=.*(?:\n|$)", "", body)
        if not re.search(r"(?m)^[^\S\n]*workdir[^\S\n]*=", body):
            settings += 'workdir = "/workspace"\n'
        bound = text[: section.end()] + "\n" + settings + body + text[end:]
    environment = tomllib.loads(bound)["environment"]
    if environment.get("docker_image") != image or environment.get("skills_dir") != "/opt/pilot-skills":
        raise ValueError("未能绑定执行镜像和 Skill 路径")
    return bound
