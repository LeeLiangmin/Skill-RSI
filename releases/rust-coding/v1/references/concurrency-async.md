# 并发与异步

按 `../SKILL.md` 按需加载。覆盖 Tokio、channel、锁与 `.await` 边界、`Send + Sync`、取消与清理。

## 核心模式

- **运行时与共享状态策略**：默认 Tokio（非嵌入式等特殊场景不混用运行时）。优先把状态变更集中到单个任务并用 channel 发命令；确需多任务共享读写时，读多写少用 `Arc<tokio::sync::RwLock<T>>`，均衡用 `Arc<tokio::sync::Mutex<T>>`。
- **channel 选型**：多发单收 `mpsc`；单发单收一次性 `oneshot`；多订阅广播 `broadcast`；最新值观察 `watch`。
- **确保 `Send + Sync`**：跨 `.await` 持有的共享值必须满足 `Send`（用 `Arc` 而非 `Rc`）。
- **严禁持有 `MutexGuard` 跨 `.await`**：会阻塞执行器甚至死锁；在最小作用域内 `let snapshot = { state.lock().await.clone() };` 立即释放后再 `.await`。
- **异步文件 IO 与 CPU 密集任务**：异步上下文禁止 `std::fs` 阻塞调用，改用 `tokio::fs`；CPU 密集计算必须用 `tokio::task::spawn_blocking(...)`。
- **取消、栈压力与确定性 Teardown**：层级关闭用 `tokio_util::sync::CancellationToken` + `tokio::select!`，不依赖 `Drop` 做异步清理；大 callee future 的 thin wrapper 用 `Box::pin(...)` 减栈压；子进程设 `.kill_on_drop(true)` 并在 `Drop` 中短暂等待关闭 stdin 后兜底 kill，按 `clear listeners -> drain tasks -> drop resources` 顺序清理。
- **调度组合**：并行等待用 `tokio::join!`/`try_join!`，竞速超时 `select!`，动态任务组用 `tokio::task::JoinSet`。
