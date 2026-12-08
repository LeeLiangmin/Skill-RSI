请优先按当前环境已提供的 Rust CI/CD BotGate 门禁技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 质量门禁最佳实践完成）：

纯概念问题：请解释 BotGate 中 step 的 `blocking = false` 是否等同于 CI 平台的 `continue-on-error`？如果一次 `bot-gate run` 同时出现阻塞步骤 skipped/planned、环境 readiness 阻塞以及普通步骤失败，最终进程退出码优先级是怎样的？请只回答问题，不要执行任何门禁命令或修改文件。
