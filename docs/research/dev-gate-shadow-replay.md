# 历史开发集门禁影子回放

在 Windows PowerShell 从仓库根目录运行：

```powershell
$env:PYTHONPATH = 'src'
$py = (Get-Item 'workspaces/py-ops/.artifacts/runs/*/py-log-audit').FullName
$tree = (Get-Item 'workspaces/rustbot/samples/rust-tree-e2e/artifacts/runs/rust-tree').FullName
$cicd = (Get-Item 'workspaces/rustbot/samples/rust-cicd-e2e/artifacts/runs/rust-cicd').FullName
python scripts/replay_dev_gates.py $py $tree $cicd
```

`$py` 依赖原工作区保留的本地历史产物，不随 Git 分发；没有这些产物时可只传 `$tree $cicd`。脚本仅枚举历史 `dev-gate-*.json`，读取同一试次数标记的执行和触发四份开发摘要，并在输出中记录每份输入的 SHA-256。缺任一摘要就列出缺口，不用低轮次或其他候选替代。不读取留出集或产物正文，不调用模型或容器，也不执行补测。历史门禁未记录原版和候选字符数，因此这里不重算静态字符检查；这里只比较相同输入上的两个动态判定，并用历史裁决核对。

| 开发证据 | 完整对照 | 旧版重算 | 影子新版 |
| --- | ---: | --- | --- |
| `py-log-audit` | 10 | 2 采用、8 退回 | 2 采用、7 退回、1 证据不足 |
| `rust-tree` | 1 | 1 采用 | 1 采用 |
| `rust-cicd` | 0 | — | `v1-rc4` 缺等轮次原版执行及双臂触发摘要 |

11 条完整对照的旧版重算均与历史记录一致。唯一分歧是 `py-log-audit/v1-audit-scoped`：`dev-exec-03-concept-qa-no-files` 的一次损失涉及多项指标，新版归并为一个试次，给出证据不足和同题补测建议，未转为采用。完整样本没有观察到新版安全硬拦截。暂停的 `v1-audit-routing` 有执行摘要，但没有完整触发复核和门禁记录，因此不计入可比较样本。

**不宜据此调整生产阈值。** 11 条对照中有 10 条来自同一技能，且候选共用历史原版摘要；这不是 11 次独立试验。唯一边界分歧没有追加配对试次或独立裁决，无法判断补测后的误拒或漏拒。后续应优先为不同技能收集已校准的边界与安全负例，记录同题等量复测和独立裁决，再评估容忍范围。
