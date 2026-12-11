# 技能交付说明：`rust-docs` (`v1`)

- 技能包：`rustbot`
- 原版上游：技能 `rust-docs`，上游提交 `84078944`（只读引用，未修改；位置由 `pack.toml` 的 `[upstream]` 配置）
- 冻结来源：`deliverables/releases/rust-docs/v1`
- 文本字符数：`9426` → `4995`（`-47.0%`）

## 交付文件清单（不含只读 `scripts/`）

- `references/doc-guidelines.md`：1783 字符（SHA-256 前 16 位 `650b585ec204d2fe`）
- `SKILL.md`：3212 字符（SHA-256 前 16 位 `04effe54d112010d`）

## 安全应用方式

本工具链不直接改写上游只读目录。若人工确认落地，请在上游目录检查后应用补丁 `rust-docs-v1.patch`，或将 `files/` 覆盖目标技能文本（保留上游 `scripts/`）。
