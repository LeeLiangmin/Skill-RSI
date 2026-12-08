"""holdout / dev 哈希锁跨平台一致性，以及仓内实验工作区既有哈希锁的完整性校验。"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from skill_rsi.workflow.state import compute_dir_tree_sha256


class HashLockPortabilityTest(unittest.TestCase):
    def test_order_is_case_insensitive_and_os_independent(self) -> None:
        """大写开头文件与小写文件混排时，结果须与“按小写排序”的固定顺序一致。"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "logs").mkdir()
            (root / "logs" / "README.md").write_text("readme\n", encoding="utf-8")
            (root / "logs" / "other.jsonl").write_text("{}\n", encoding="utf-8")



            h = hashlib.sha256()
            h.update(b"D:logs\n")
            h.update(b"F:logs/other.jsonl:{}\n\0")
            h.update(b"F:logs/README.md:readme\n\0")
            self.assertEqual(compute_dir_tree_sha256(root), h.hexdigest())

    def test_crlf_normalized(self) -> None:
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            Path(a, "x.md").write_bytes(b"line1\r\nline2\r\n")
            Path(b, "x.md").write_bytes(b"line1\nline2\n")
            self.assertEqual(compute_dir_tree_sha256(Path(a)), compute_dir_tree_sha256(Path(b)))

    def test_in_repo_locks_still_match(self) -> None:
        """仓内各工作区已锁版技能的 dev / holdout 内容须与 state 中记录的哈希一致（按 [layout] 定位）。"""
        from skill_rsi.runtime.config import load_pack_config

        tomls = sorted((REPO_ROOT / "workspaces").glob("*/pack.toml"))
        if not tomls:
            self.skipTest("仓内无工作区")
        checked = 0
        for toml in tomls:
            pack = load_pack_config(str(toml.parent))
            for st in sorted(pack.state_dir.glob("*.json")):
                data = json.loads(st.read_text(encoding="utf-8"))
                lock = data.get("dataset_lock") or {}
                ds = pack.datasets_dir / str(data.get("skill"))
                for split in ("holdout", "dev"):
                    want = lock.get(f"{split}_sha256")
                    if not want:
                        continue
                    with self.subTest(state=st.relative_to(REPO_ROOT).as_posix(), split=split):
                        self.assertEqual(compute_dir_tree_sha256(ds / split), want)
                        checked += 1
        self.assertGreater(checked, 0)

if __name__ == "__main__":
    unittest.main()
