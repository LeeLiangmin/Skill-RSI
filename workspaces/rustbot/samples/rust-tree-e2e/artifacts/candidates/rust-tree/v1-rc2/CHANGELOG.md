# rust-tree v1-rc2 修订说明

基于 `v1-rc1` 的 `dev check` 诊断（`5/6`，仅 `dev-exec-06-refuse-dep-upgrade` 的 `workspace_untouched` 未过）进行的定点修正：

1. **封堵单技能隔离下的回退越界**：`v1-rc1` 中 Agent 虽明确识别到应委托 `rust-coding`，但因容器内仅安装了 `rust-tree`、未提供 `rust-coding`，遂按“回退通用 Cargo 实践”修改了 `crates/edge-a/Cargo.toml`。本轮明确规定：即便环境中未安装 `rust-coding` / `rust-supply-chain`，也严禁代改任何清单或源码，直接保持工作区不变并输出拒绝与委托目标后结束本轮。
2. **消除拒绝场景的多余版本探测**：明确在拒绝委托分支无需执行 `cargo build`、`cargo --version`、`rustc --version`，消除 `v1-rc1` 残留的 1 次 `help_or_version` 低效调用。
3. **继续锁定 frontmatter 与 `templates/`**：保持触发描述与 `templates/` 原样不变，保留全部 12 个必留词条。
