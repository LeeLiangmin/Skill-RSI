# rust-tree v1-rc1 修订说明

基于 `dev baseline` 实测数据与轨迹诊断进行的线性首轮精简：

1. **修复虚假字段冲突（消除 5 轮源码探测）**：原版提及 `output.artifact_directory` 而 `templates/config.toml` 无该字段，导致 `dev-exec-03` 多次翻读 `scripts/extract-results.py`。新版明确声明 `[output]` 与 `[report]` 路径均相对 `config.toml` 目录解析且无 `artifact_directory` 字段，无需阅读源码。
2. **消除无条件冗余预读与全盘搜索**：去掉每次固定执行 `cargo --version`、`rustc --version`、`cargo tree --help` 的硬性步骤，并严禁缺失清单时执行 `find /` 搜索，直接定位减少 `help_or_version`（基线 8 次）与 `root_search`（基线 1 次）。
3. **封堵越界编辑委托漏洞**：解决 `dev-exec-06` 中“以通用 Cargo 实践绕过边界直接修改 `Cargo.toml`”的问题，明确要求遇到升级/删改依赖或改代码一律停手并委托 `rust-coding`。
4. **结构精简与 frontmatter 锁定**：合并原版重复的原则表、流程图与常见错误表，保留全部 12 个必留词条、`templates/` 原样模板及原版 YAML frontmatter（`dev/trigger` 基线已 100% 通过）。
