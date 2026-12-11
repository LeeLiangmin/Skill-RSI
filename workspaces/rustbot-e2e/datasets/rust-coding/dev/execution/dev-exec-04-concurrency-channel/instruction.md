把 `CounterHandle` 从 `Arc<Mutex<u64>>` 改为 channel/actor 模型；避免共享可变锁，处理发送失败，不吞错误，并保持测试通过。
