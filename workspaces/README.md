# workspaces（项目）

一个子目录就是一个项目（pack）：运行它所需的配置、被测上游、题集、最终产物都放在这一个目录里。命令行统一用 `--workspace workspaces/<pack>` 指定项目。

## 项目目录约定

每个项目使用相同的结构，没有的部分可以省略：

```text
workspaces/<pack>/
├── README.md         本项目说明：技能清单、上游位置、进度
├── pack.toml         运行配置
├── docker/           项目专属的评测镜像层
├── upstream/         仓内被测上游；上游在仓外时改用 ${NAME} 路径变量
├── generators/       离线出题脚本
├── datasets/<skill>/ 题集
├── deliverables/     最终产物
│   ├── releases/<skill>/<ver>/      冻结版本
│   ├── deliveries/<skill>/<ver>/    交付补丁包
│   └── state/<skill>.json           锁版、裁决、轮转、交付的审计记录
├── samples/          跑批过程产物精选，原样复制，供文档引用
└── .artifacts/       过程产物，不入库：candidates/、runs/、exports/、archive/
```

| 子目录 | 角色 | 入库 | 约束 |
| --- | --- | --- | --- |
| `pack.toml`、`docker/` | 运行配置 | 是 | — |
| `upstream/` | 被测上游 | 是 | 只读 |
| `generators/` | 出题脚本 | 是 | 重新运行会覆盖题集，已锁版的技能不再运行 |
| `datasets/` | 题集 | 是 | 锁版后受哈希锁约束，不改写内容 |
| `deliverables/` | 最终产物 | 是 | 受审计约束，不改写、不批量改名 |
| `samples/` | 过程产物精选 | 是 | 原样复制，只做节选 |
| `.artifacts/` | 过程产物 | 否 | — |

仓内项目的 `pack.toml` 用 `[layout]` 把 `releases`、`deliveries`、`state` 收到 `deliverables/` 下。`pack.toml` 各表的含义见[候选改写与技能包接入指南](../docs/product/05-候选改写与技能包接入指南.md)，`.artifacts/` 的结构见[产物结构](../docs/product/06-产物结构.md)。

## 项目清单

| 项目 | 被测技能包 | 上游位置 | 本仓内能否直接运行 |
| --- | --- | --- | --- |
| [`minimal/`](minimal/README.md) | 最小示例，1 个技能 `hello-skill` | 仓内 `upstream/` | 能，离线检查与 CI 使用 |
| [`py-ops/`](py-ops/README.md) | 合成的 Python 运维技能包，3 个技能 | 仓内 `upstream/` | 能，端到端讲解手册的演示项目 |
| [`rustbot/`](rustbot/README.md) | `rustbot` 的 engineer-pack 与 expert-pack，19 个技能 | 仓外，由 `SKILL_RSI_RUSTBOT_ROOT` 定位 | 需先设置该路径变量 |

## 试点总览

下表由 `python scripts/pilot_overview.py` 根据各项目的 `deliverables/state/`、`releases/`、`deliveries/` 和 `samples/` 生成，请勿手改。

<!-- pilot-overview:start -->
| 项目 | 技能 | 题集 | 定稿 | 人工裁决 | 交付 | 端到端样板 |
| --- | --- | --- | --- | --- | --- | --- |
| `minimal` | `hello-skill` | 有题集未锁 | — | — | — | — |
| `py-ops` | `py-log-audit` | 已锁版 | — | — | — | — |
| `rustbot` | `rust-cicd` | 已锁版 | v1 | reject（v1） | — | [`rustbot/samples/rust-cicd-e2e/`](rustbot/samples/rust-cicd-e2e/) |
| `rustbot` | `rust-clippy` | — | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-coding` | — | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-docs` | 有题集未锁 | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-test` | — | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-tree` | 已锁版 | v1 | adopt（v1） | v1 | [`rustbot/samples/rust-tree-e2e/`](rustbot/samples/rust-tree-e2e/) |
<!-- pilot-overview:end -->

## 新增项目

1. 创建项目目录与配置：`skill-rsi workspace init`，或复制 `minimal/` 后修改 `pack.toml` 的 `[pack]` 与 `[upstream]`。
2. 按上面的约定补齐 `[layout]`，把最终产物收到 `deliverables/` 下。
3. 出题、锁版及后续步骤见[端到端讲解手册](../docs/guide/端到端讲解手册.md)。
