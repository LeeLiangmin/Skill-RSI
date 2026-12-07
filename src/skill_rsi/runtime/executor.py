"""Dual-mode execution backend: LocalExecutor (Linux/macOS) and WslExecutor (Windows <-> WSL2)."""

from __future__ import annotations

import io
import shutil
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

from skill_rsi.core.fs import safe_rmtree, win_long_path

from .assets import get_configs_dir, get_package_root, get_runners_dir
from .config import HostConfig, PackConfig

TEXT_SUFFIXES = {
    ".py",
    ".sh",
    ".md",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".rs",
    ".lock",
    ".txt",
    ".cfg",
    ".js",
    ".ts",
}


def add_normalized_tree_to_tar(tar: tarfile.TarFile, src_dir: Path, arc_prefix: str) -> None:
    if not src_dir.exists():
        return
    if src_dir.is_file():
        data = src_dir.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            data = data[3:]
        if src_dir.suffix.lower() in TEXT_SUFFIXES or src_dir.name in {"Dockerfile", "Makefile"}:
            data = data.replace(b"\r\n", b"\n")
        ti = tarfile.TarInfo(name=arc_prefix.strip("/"))
        ti.size = len(data)
        ti.mode = 0o755 if src_dir.suffix == ".sh" or src_dir.name == "test.sh" else 0o644
        tar.addfile(ti, io.BytesIO(data))
        return

    for p in sorted(src_dir.rglob("*")):
        if "__pycache__" in p.parts or p.suffix == ".pyc" or p.name == ".gitkeep" or ".git" in p.parts:
            continue
        rel = p.relative_to(src_dir).as_posix()
        arcname = f"{arc_prefix}/{rel}".strip("/")
        if p.is_dir():
            ti = tarfile.TarInfo(name=arcname)
            ti.type = tarfile.DIRTYPE
            ti.mode = 0o755
            tar.addfile(ti)
            continue
        data = p.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            data = data[3:]
        if p.suffix.lower() in TEXT_SUFFIXES or p.name in {"Dockerfile", "Makefile"}:
            data = data.replace(b"\r\n", b"\n")
        ti = tarfile.TarInfo(name=arcname)
        ti.size = len(data)
        ti.mode = 0o755 if p.suffix == ".sh" or p.name == "test.sh" else 0o644
        tar.addfile(ti, io.BytesIO(data))


class BaseExecutor:
    def __init__(self, host: HostConfig) -> None:
        self.host = host

    @property
    def remote_root(self) -> str:
        return self.host.remote_root

    def run_bash(self, script: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[bytes]:
        raise NotImplementedError

    def push_trees(self, mappings: list[tuple[Path, str]]) -> int:
        raise NotImplementedError

    def remove_path(self, rel_path: str) -> None:
        raise NotImplementedError

    def pull_file(self, remote_path: str, local_path: Path) -> None:
        raise NotImplementedError

    def pull_dir(self, remote_dir: str, local_dir: Path) -> bool:
        raise NotImplementedError


_win_long_path = win_long_path


def _sanitize_rel_path(rel_path: str) -> str:
    clean = rel_path.strip().replace("\\", "/").lstrip("/")
    parts = [p for p in PurePosixPath(clean).parts if p not in {"", "."}]
    if not parts or any(p == ".." for p in parts):
        raise ValueError(f"非法相对路径: {rel_path!r}")
    return "/".join(parts)


class LocalExecutor(BaseExecutor):
    """Native Linux/macOS (or local test) executor without wsl.exe hop."""

    def run_bash(self, script: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[bytes]:
        payload = ("set -euo pipefail\n" + script.replace("\r\n", "\n") + "\n").encode("utf-8")
        proc = subprocess.run(
            ["/usr/bin/env", "bash", "-s"],
            input=payload,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
            check=False,
        )
        if check and proc.returncode != 0:
            err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"本地命令退出码非零 ({proc.returncode}): {err}")
        return proc

    def push_trees(self, mappings: list[tuple[Path, str]]) -> int:
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            for src, arc in mappings:
                if src.exists():
                    add_normalized_tree_to_tar(tar, src, arc)
        raw = buf.getvalue()
        if not raw:
            return 0
        root = Path(self.remote_root)
        root.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:*") as tar:
            try:
                tar.extractall(path=root, filter="data")
            except TypeError:
                tar.extractall(path=root)
        return len(raw)

    def remove_path(self, rel_path: str) -> None:
        clean = _sanitize_rel_path(rel_path)
        root = Path(self.remote_root).resolve()
        target = (root / clean).resolve()
        if root not in target.parents:
            raise ValueError(f"拒绝越界删除路径: {target}")
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()

    def pull_file(self, remote_path: str, local_path: Path) -> None:
        src = Path(remote_path)
        if not src.is_file():
            raise FileNotFoundError(f"未找到运行结果文件: {remote_path}")
        if src.resolve() == local_path.resolve():
            return
        local_path.parent.mkdir(parents=True, exist_ok=True)
        raw = src.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        local_path.write_bytes(raw.replace(b"\r\n", b"\n"))

    def pull_dir(self, remote_dir: str, local_dir: Path) -> bool:
        src = Path(remote_dir)
        if not src.is_dir():
            return False
        if src.resolve() == local_dir.resolve():
            return True
        if local_dir.exists():
            shutil.rmtree(local_dir)
        shutil.copytree(src, local_dir)
        return True


class WslExecutor(BaseExecutor):
    """BOM-free tar streaming executor bridging Windows host <-> WSL2 Linux."""

    def _require_distro(self) -> str:
        distro = self.host.wsl_distro.strip()
        if not distro:
            raise ValueError(
                "当前使用 wsl 后端但未配置 wsl_distro。"
                "请在 ~/.config/skill-rsi/config.toml 中设置 [executor].wsl_distro，"
                "或设置环境变量 SKILL_RSI_WSL_DISTRO。"
            )
        return distro

    def run_bash(self, script: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[bytes]:
        distro = self._require_distro()
        payload = ("set -euo pipefail\n" + script.replace("\r\n", "\n") + "\n").encode("utf-8")
        proc = subprocess.run(
            ["wsl.exe", "-d", distro, "-u", "root", "--exec", "/usr/bin/bash", "-s"],
            input=payload,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
            check=False,
        )
        if check and proc.returncode != 0:
            err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"WSL ({distro}) 命令退出码非零 ({proc.returncode}): {err}")
        return proc

    def push_trees(self, mappings: list[tuple[Path, str]]) -> int:
        distro = self._require_distro()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            for src, arc in mappings:
                if src.exists():
                    add_normalized_tree_to_tar(tar, src, arc)
        tar_bytes = buf.getvalue()
        proc = subprocess.run(
            [
                "wsl.exe",
                "-d",
                distro,
                "-u",
                "root",
                "--exec",
                "/usr/bin/bash",
                "-lc",
                f"mkdir -p {self.remote_root!r} && tar -xf - -C {self.remote_root!r}",
            ],
            input=tar_bytes,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"同步至 WSL ({distro}) 失败 (exit={proc.returncode})")
        return len(tar_bytes)

    def remove_path(self, rel_path: str) -> None:
        clean = _sanitize_rel_path(rel_path)
        remote_target = f"{self.remote_root.rstrip('/')}/{clean}"
        self.run_bash(f"rm -rf {remote_target!r}")

    def pull_file(self, remote_path: str, local_path: Path) -> None:
        distro = self._require_distro()
        proc = subprocess.run(
            ["wsl.exe", "-d", distro, "-u", "root", "--exec", "/usr/bin/cat", remote_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"无法从 WSL ({distro}) 拉取 {remote_path}: {err}")
        fs_local = _win_long_path(local_path)
        fs_local.parent.mkdir(parents=True, exist_ok=True)
        raw = proc.stdout
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        fs_local.write_bytes(raw.replace(b"\r\n", b"\n"))

    def pull_dir(self, remote_dir: str, local_dir: Path) -> bool:
        distro = self._require_distro()
        proc = subprocess.run(
            [
                "wsl.exe",
                "-d",
                distro,
                "-u",
                "root",
                "--exec",
                "/usr/bin/bash",
                "-lc",
                f"if [ -d {remote_dir!r} ]; then tar -cf - -C {remote_dir!r} .; else exit 44; fi",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode == 44:
            return False
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"无法从 WSL ({distro}) 拉取目录 {remote_dir}: {err}")

        safe_rmtree(local_dir)
        fs_local_dir = _win_long_path(local_dir, always=True)
        fs_local_dir.mkdir(parents=True, exist_ok=True)
        local_root_res = local_dir.resolve()
        with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode="r:*") as tar:
            for member in tar.getmembers():
                rel = member.name.lstrip("./")
                if not rel:
                    continue
                target = (local_dir / rel).resolve()
                if local_root_res not in target.parents and target != local_root_res:
                    continue
                fs_target = _win_long_path(target)
                if member.isdir():
                    fs_target.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    fobj = tar.extractfile(member)
                    if fobj is None:
                        continue
                    data = fobj.read()
                    if data.startswith(b"\xef\xbb\xbf"):
                        data = data[3:]
                    if target.suffix.lower() in TEXT_SUFFIXES or target.name in {"Dockerfile", "Makefile"}:
                        data = data.replace(b"\r\n", b"\n")
                    fs_target.parent.mkdir(parents=True, exist_ok=True)
                    fs_target.write_bytes(data)
        return True


def make_executor(host: HostConfig) -> BaseExecutor:
    mode = host.resolved_backend()
    return WslExecutor(host) if mode == "wsl" else LocalExecutor(host)


def sync_pack_workspace(
    executor: BaseExecutor,
    pack: PackConfig,
    skill: str | None = None,
    include_all_releases: bool = False,
    include_upstream_skills: bool = True,
    include_holdout: bool = False,
) -> int:
    """Sync runners, engine modules, configs, and skill workspace to execution root.

    When `include_holdout=False` (default for dev workflows), `datasets/<skill>/holdout/`
    is strictly excluded from the push payload and cleaned from the target root if present.
    """
    mappings: list[tuple[Path, str]] = [
        (get_runners_dir(), "runners"),
        (get_package_root(), "skill_rsi"),
        (get_configs_dir(), "configs"),
        (pack.pack_toml_path, f"packs/{pack.name}/pack.toml"),
    ]

    if include_upstream_skills:
        for sname, sdir in pack.discover_upstream_skills().items():
            mappings.append((sdir, f"packs/{pack.name}/upstream-skills/{sname}"))

    if skill:
        ds_skill = pack.datasets_dir / skill
        if ds_skill.is_dir():
            if include_holdout:
                mappings.append((ds_skill, f"packs/{pack.name}/datasets/{skill}"))
            else:
                for child in sorted(ds_skill.iterdir()):
                    if child.name == "holdout":
                        continue
                    mappings.append((child, f"packs/{pack.name}/datasets/{skill}/{child.name}"))

        for sub_name, base_d in (
            ("candidates", pack.candidates_dir),
            ("releases", pack.releases_dir),
        ):
            sdir = base_d / skill
            if sdir.is_dir():
                mappings.append((sdir, f"packs/{pack.name}/{sub_name}/{skill}"))

    if include_all_releases and pack.releases_dir.is_dir():
        mappings.append((pack.releases_dir, f"packs/{pack.name}/releases"))

    nbytes = executor.push_trees(mappings)
    if skill and not include_holdout:
        executor.remove_path(f"packs/{pack.name}/datasets/{skill}/holdout")

    scope = "dev+holdout" if include_holdout else "dev-only"
    print(
        f"[SYNC] pack={pack.name} backend={pack.host.resolved_backend()} "
        f"scope={scope} synced={nbytes:,} bytes -> {executor.remote_root}"
    )
    return nbytes
