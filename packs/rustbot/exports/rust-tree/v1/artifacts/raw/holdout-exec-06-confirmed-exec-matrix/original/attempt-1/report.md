# Rust 依赖树检查报告

> 生成时间：2026-12-07T05:41:13+00:00

## 执行摘要

| 项目 | 值 |
| --- | --- |
| 结论 | 通过 |
| 检查状态 | completed |
| 检查范围 | workspace=False, package=all, target=host, features=default |
| 依赖节点 | 2 |
| 依赖边 | 1 |
| 重复依赖版本组 | 0 |
| 风险/质量信号 | 0 |
| 风险等级 | info |

## 工具与环境摘要

| 项目 | 值 |
| --- | --- |
| 操作系统 | linux |
| Cargo | unknown |
| rustc | unknown |
| cwd | /workspace |
| Manifest | /workspace/Cargo.toml |
| 配置文件 | /workspace/config.toml |
| 实际命令数量 | 4 |

## 检查配置摘要

| 配置项 | 当前值 |
| --- | --- |
| workspace | False |
| package |  |
| target triple |  |
| feature mode | default |
| edges | normal |

## 依赖树摘要

| Package | Version | Source | Workspace |
| --- | --- | --- | --- |
| codec-matrix | 0.1.0 | /workspace | True |
| frame-lib | 0.1.0 | /workspace/vendor/frame-lib | False |

## 重复依赖版本

| Crate | Versions | 引入路径 | 建议动作 |
| --- | --- | --- | --- |
| none |  |  | 未观察到重复依赖版本 |

## Feature 启用路径

| Run | Feature 启用 | 说明 |
| --- | --- | --- |
| base | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
| full | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |

## 反向依赖来源

| Crate | 证据 |
| --- | --- |
| none | 未配置或未执行反向依赖检查 |

## 关键依赖路径

| Package | Path |
| --- | --- |
| frame-lib v0.1.0 | codec-matrix v0.1.0 -> frame-lib v0.1.0 |

## Workspace 内部依赖

| From | To | Kind |
| --- | --- | --- |
| none |  | 未观察到workspace内部依赖 |

## Matrix 差异

| Run | Added nodes | Removed nodes | Added edges | Removed edges |
| --- | --- | --- | --- | --- |
| full | 0 | 0 | 0 | 0 |

## 依赖图

```mermaid
graph TD
    n_8df78a8ade["codec-matrix v0.1.0"] -->|main| n_d9eac1a554["frame-lib v0.1.0"]
```

## 风险与质量信号

| Signal ID | 分类 | 级别 | 证据 |
| --- | --- | --- | --- |
| none |  |  | 未触发已配置的风险/质量信号 |

## 建议动作

- 对重复依赖版本使用 `cargo tree -i <crate>` 定位直接引入方。
- 对 feature 差异按 package、target 和 feature 组合分别复核。
- 需要修改依赖时委托 `rust-coding`；需要漏洞或策略检查时使用 `rust-supply-chain`。

## Artifact 索引

| Artifact | Path |
| --- | --- |
| analysis | /workspace/tree-analysis.json |
| metadata | /workspace/tree-metadata.json |
| report | /workspace/report.md |
| raw output | /workspace/tree-output.log |
| commands log | /workspace/tree-commands.log |
| cargo metadata | /workspace/tree-cargo-metadata.json |
| plan | /workspace/tree-plan.json |
| reproduce | /workspace/reproduce-tree.json |
| artifact manifest | /workspace/tree-artifacts.json |

## 未验证项和环境限制

- none
- cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation.
