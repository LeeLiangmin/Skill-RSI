# Rust 依赖树检查报告

> 生成时间：2026-12-07T05:40:04+00:00

## 执行摘要

| 项目 | 值 |
| --- | --- |
| 结论 | 通过 |
| 检查状态 | completed |
| 检查范围 | workspace=False, package=proto-gw, target=host, features=default |
| 依赖节点 | 3 |
| 依赖边 | 2 |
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
| 实际命令数量 | 2 |

## 检查配置摘要

| 配置项 | 当前值 |
| --- | --- |
| workspace | False |
| package | proto-gw |
| target triple |  |
| feature mode | default |
| edges | normal |

## 依赖树摘要

| Package | Version | Source | Workspace |
| --- | --- | --- | --- |
| proto-buf | 0.4.0 | /workspace/vendor/proto-buf | True |
| proto-gw | 0.1.0 | /workspace/crates/proto-gw | True |
| proto-sdk | 0.1.0 | /workspace/crates/proto-sdk | True |

## 重复依赖版本

| Crate | Versions | 引入路径 | 建议动作 |
| --- | --- | --- | --- |
| none |  |  | 未观察到重复依赖版本 |

## Feature 启用路径

| Run | Feature 启用 | 说明 |
| --- | --- | --- |
| none |  | 未观察到feature启用路径 |

## 反向依赖来源

| Crate | 证据 |
| --- | --- |
| proto-buf | run=default; proto-buf v0.4.0 -> proto-sdk v0.1.0; proto-sdk v0.1.0 -> proto-gw v0.1.0 |

## 关键依赖路径

| Package | Path |
| --- | --- |
| proto-buf v0.4.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0 |
| proto-sdk v0.1.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 |

## Workspace 内部依赖

| From | To | Kind |
| --- | --- | --- |
| proto-gw (default) | proto-sdk | normal; alias=proto_sdk |
| proto-sdk (default) | proto-buf | normal; alias=proto_buf |

## Matrix 差异

| Run | Added nodes | Removed nodes | Added edges | Removed edges |
| --- | --- | --- | --- | --- |
| none | 0 | 0 | 0 | 0 |

## 依赖图

```mermaid
graph TD
    n_bd8f365c3c["proto-gw v0.1.0"] -->|main| n_2d19c28151["proto-sdk v0.1.0"]
    n_2d19c28151["proto-sdk v0.1.0"] -->|main| n_59804224ae["proto-buf v0.4.0"]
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
