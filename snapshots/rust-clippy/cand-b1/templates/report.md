# Rust Clippy 检查报告

> 本文件是报告格式参考。实际报告必须由 `scripts/generate-report.py` 根据配置、lint profile 和 Clippy JSONL 原始输出自动生成。默认 lint 集合只维护在 `lints.toml` 中。

## 执行摘要

| 项目 | 值 |
| --- | --- |
| 待检查目标 |  |
| 配置文件 |  |
| 执行命令 |  |
| 退出码 |  |
| 执行耗时 |  |
| 工具版本或 helper 来源 |  |
| 原始输出 | raw.jsonl |
| 非 JSON 原始输出行数 | 0 |
| 非 JSON 原始输出示例数量 | 0 |
| 问题数量 | 0 |
| lint 类别数量 | 0 |
| 编译/环境错误数量 | 0 |
| 检查限制 | Clippy 是静态 lint 工具；结果受 target、feature、cfg、依赖和 toolchain 影响。 |
| 默认修复决策 | 按 lint 类别选择；未指定时默认 是 |
| 结论 |  |

## 工具与环境摘要

| 项目 | 值 |
| --- | --- |
| 操作系统/运行环境 |  |
| 当前工作目录 |  |
| Toolchain |  |
| Cargo 版本 |  |
| rustc 版本 |  |
| Clippy 版本或组件状态 |  |
| 项目 Clippy 配置 |  |
| TOML 解析方式 |  |

## 检查配置摘要

| 配置项 | 当前值 | 说明 |
| --- | --- | --- |
| 运行模式 | cargo-clippy | 项目默认运行 cargo clippy；单文件需确认上下文 |
| target 设置 | all-targets | lib/bin/example/test/bench/custom |
| feature 设置 | default | default/all/no-default/custom |
| lint profile | minimal | 来自 `lints.toml` |
| lint 参数 |  | 追加到 cargo clippy 命令 |
| 自动修复 | false | 默认由 Agent 按 lint 类别修复 |

## 编译/环境错误摘要

该区记录非 Clippy lint 的 rustc 编译错误或环境错误线索。若存在这些错误，Clippy lint 结果可能不完整。

| 编号 | 位置 | 错误码 | 错误内容 |
| --- | --- | --- | --- |

## lint 类别摘要

实际生成报告时，按照当前配置启用的 lint 生成类别；每种 lint 为一类。用户选择“是否需要修复”时，按类别选择，而不是按每条 warning 或 error 选择；默认值为“是”。

| lint 类别 | 问题数量 | 级别（error/warning） | 问题说明 | 是否需要修复 |
| --- | --- | --- | --- | --- |

## <lint> 问题列表

这里列出 <lint> 这类问题在项目中的所有出现位置与每处的具体情况。生成报告时，`config.toml` 中配置的每个 lint 都必须生成一个详情段；如果该类 lint 没有发现问题，则只写“没有该类问题”。位置使用“文件路径:行号”格式；Clippy 修复意见只填写 Clippy 诊断中明确给出的建议，没有建议时留空，禁止 Agent 自行生成修复意见。

| 位置 | 具体错误内容 | Clippy修复意见 |
| --- | --- | --- |
|  | 没有该类问题 |  |

## 原始输出

| 项目 | 值 |
| --- | --- |
| 原始输出路径 | raw.jsonl |
| 非 JSON 原始输出行数 | 0 |
| 非 JSON 原始输出示例数量 | 0 |
| 说明 | 如日志较长，对话中只展示摘要、error 级别问题和完整报告路径。 |

## 非 JSON 原始输出示例

| 序号 | 内容 |
| --- | --- |
