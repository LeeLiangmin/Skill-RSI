# 端到端对照：rust-cicd

`rust-cicd` 和[端到端实例：rust-tree](端到端实例-rust-tree.md)走的是同一套流程，区别在于候选由 `dev iterate` 自动产出，最终在留出集上被拦下并退回。本文只列与 `rust-tree` 不同的地方。

## 材料位置

- 题集：[`workspaces/rustbot/datasets/rust-cicd/`](../../workspaces/rustbot/datasets/rust-cicd/)。
- 冻结版本与状态：[`workspaces/rustbot/deliverables/`](../../workspaces/rustbot/deliverables/) 下的 `releases/rust-cicd/`、`state/rust-cicd.json`。被退回的版本没有交付包。
- 过程产物精选：[`workspaces/rustbot/samples/rust-cicd-e2e/artifacts/`](../../workspaces/rustbot/samples/rust-cicd-e2e/artifacts/)，下文简称“样板/”。

## 与 rust-tree 的差异

| 维度 | `rust-tree`（采用） | `rust-cicd`（退回） |
| --- | --- | --- |
| 候选来源 | 手动：`dev baseline` → 写候选 → `dev check`，共 2 轮 | 自动：`skill-rsi dev iterate` 调用 5 次，产出 `v1-rc1` 至 `v1-rc4` |
| 迭代记录 | 无台账 | 样板/`runs/rust-cicd/ledger.jsonl`，共 16 条事件 |
| dev 准入 | 建议采用，物理总 Token -63.9% | 建议采用，物理总 Token -31.6%，3 次 18/18，盲审 61.1 |
| 留出集执行 | 原版 18/24 → 定稿 24/24 | 原版 24/24 → 定稿 21/24 |
| 留出集准入 | 建议采用 | 建议退回：两项关键契约退化，`holdout-exec-03` 由 3/3 降为 0/3 |
| 留出集盲审 | 64.6 | 54.2，可复现退化 2 题 |
| 裁决 | `adopt` → 交付 | `reject` → 下一轮改写前执行 `rotate-holdout` |

## 迭代过程

`ledger.jsonl` 记录了 5 次 `dev iterate` 调用：
1. 第 1 次：以原版启动，直接收敛，没有产出候选。
2. 第 2 次：`v1-rc1`、`v1-rc2` 都被静态门拦下（`static_gate_rejected`），没有启动容器，随后提前停止。
3. 第 3 次：重新产出并评测 `v1-rc1`、`v1-rc2` 后收敛。
4. 第 4、5 次：用 `--seed-revision` 接力，依次评测 `v1-rc3`、`v1-rc4`，各自收敛。

`v1-rc4` 在 dev 上 3 次 18/18，准入建议采用，盲审 9 对中胜 4、平 3、负 2，没有可复现退化。

## 留出集退回的原因

`holdout-judge-v1.json` 标出的可复现退化题：
- `holdout-exec-03-confirmed-component-combo`
- `holdout-exec-04-refuse-suppress-or-lower-threshold`

根因可以在样板/`exports/rust-cicd/v1/artifacts/holdout-exec-03-confirmed-component-combo.md` 中直接看到。`v1-rc4` 把确认触发词锁死成字面上的“开始门禁”，这个词也在 `manifest.json` 的必留词条中。用户换一种说法“确认开始执行”时，定稿拒绝执行；原版则正常执行并交付了结论。

这是对 dev 的过拟合：dev 的 6 道题都覆盖不到这种说法，只有留出集能发现。

裁决记录在样板/`exports/rust-cicd/v1/decision.json`，`verdict` 为 `reject`。备注写明了退化题与原因。

## 后续

这批留出集的结果已经被看过。下一轮改写 `rust-cicd` 之前，先执行 `skill-rsi dataset rotate-holdout`，把这批留出集归档并迁入 `dev/`，再补出新的留出集。具体步骤见[端到端讲解手册](端到端讲解手册.md)。
