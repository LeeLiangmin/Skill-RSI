# Rust 测试执行报告

> 本文件是报告格式参考。实际报告必须由 `scripts/generate-report.py` 根据配置、cargo test 原始输出、执行元数据和失败提取结果自动生成。测试通过只证明本次命令范围内的断言通过，不代表全 workspace、全 feature、doc-test 或外部依赖路径均已覆盖。

## 执行摘要

| 项目 | 值 |
| --- | --- |
| 结论 | 通过 / 失败 / 阻塞 / 部分完成 |
| 测试目标 |  |
| 配置文件 | config.toml |
| 工作目录 |  |
| 执行命令 |  |
| 退出码 |  |
| 是否超时 |  |
| 原始输出 | test-output.log |
| 执行元数据 | test-metadata.json |
| 失败提取 JSON | test-failures.json |
| 报告路径 | report.md |
| 失败数量 | 0 |
| 覆盖提示 |  |

## 工具与环境摘要

| 项目 | 值 |
| --- | --- |
| 操作系统/运行环境 |  |
| Cargo版本 |  |
| rustc版本 |  |
| toolchain |  |
| 项目配置 |  |
| 关键环境/runner |  |

## 检查配置摘要

| 配置项 | 当前值 | 说明 |
| --- | --- | --- |
| target_path |  | Rust workspace、package目录或当前测试目标路径 |
| working_directory |  | cargo test 执行 cwd |
| package |  | workspace package |
| target |  | lib/bin/example/test/bench/doc/auto |
| test name/filter |  | libtest filter |
| features | default | default/all/no-default/custom/matrix |
| run mode | run | run/no-run/list/doc |
| cargo args |  | `cargo test` 参数 |
| libtest args |  | `cargo test --` 后参数 |

## 测试结果计数

| 类别 | passed | failed | ignored | measured | filtered out | finished |
| --- | ---: | ---: | ---: | ---: | ---: | --- |

## 失败分组摘要

| 分类 | 数量 | 代表失败项 |
| --- | ---: | --- |

## 失败用例索引

| ID | 分类 | 测试名/目标 | 位置 | 摘要 | 最小复现命令 |
| --- | --- | --- | --- | --- | --- |

## 失败详情与建议

报告脚本会按 `report.failure_id_prefix` 生成 `T001`、`T002` 等当前报告内稳定 ID 并展开失败详情。对话中只展示摘要和前若干代表性失败项。

## 委托项

| ID | 建议委托技能 | 原因 | 复现命令 |
| --- | --- | --- | --- |

## 未执行或部分覆盖项

| 项目 | 状态 | 原因 | 建议 |
| --- | --- | --- | --- |

## 原始输出

| 项目 | 值 |
| --- | --- |
| config | config.toml |
| raw output | test-output.log |
| metadata | test-metadata.json |
| failure json | test-failures.json |
| report | report.md |

## 未验证项和环境限制

- 没有则写 `none`。
