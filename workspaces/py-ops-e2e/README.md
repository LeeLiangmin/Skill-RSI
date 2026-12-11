# py-ops-e2e

py-log-audit 自动接入工作区

## 目录

- `pack.toml`：工作区配置。
- `datasets/<skill>/`：题集，人工审题并锁版后受哈希锁约束。
- `deliverables/state/`、`deliverables/releases/`、`deliverables/deliveries/`：技能状态、冻结版本与交付补丁。
- `docker/`：可选的项目工具链镜像定义。
- `.artifacts/`：过程产物（候选、运行记录、审阅包、归档），首次写入时创建，不入库。

## 上游

上游路径相对本工作区写在 `pack.toml` 的 `[upstream].roots` 中。
