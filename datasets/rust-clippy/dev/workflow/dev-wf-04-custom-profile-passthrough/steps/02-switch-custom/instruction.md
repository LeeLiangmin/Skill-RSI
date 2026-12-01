把 `config.toml` 的 `[lints].profile` 改为 `custom`，并在 `lints.toml` 的 `[profiles.custom]` 中只配置 `clippy::needless_return` 和 `clippy::collapsible_if`（同步填好 `report_lints`），改完后先不要开始检查，等我确认。
