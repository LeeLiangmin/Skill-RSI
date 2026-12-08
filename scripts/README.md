# scripts（仓库维护脚本）

仓库层面的维护脚本，不随包分发。均在仓库根目录运行。

| 脚本 | 作用 |
| --- | --- |
| `pilot_overview.py` | 重写 `workspaces/README.md` 中的试点总览表；加 `--check` 只校验，CI 使用 |
| `build_e2e_page.py` | 从 `workspaces/rustbot/` 的样板、题集与最终产物生成 `docs/guide/端到端实例-rust-tree.html` |
| `harness.py` | 旧入口的兼容转发，等同于 `skill-rsi` |
