# 最小示例技能包

零外部依赖的最小工作区，用于演示目录结构和离线检查，CI 也用它做预检。

| 路径 | 内容 |
| --- | --- |
| `upstream/hello-skill/` | 示例上游技能（只有 `SKILL.md`） |
| `workspace/pack.toml` | 工作区配置；`[upstream]` 用相对路径 `../upstream` 指向上面的技能 |
| `workspace/datasets/hello-skill/` | 最小题集：`manifest.json`、`clauses.md`、`dev/`、`holdout/` |
| `workspace/{state,releases,deliveries,docker}/` | 受控资产目录的占位 |

离线即可运行：

```bash
skill-rsi status    --workspace examples/minimal-skill-pack/workspace
skill-rsi preflight --workspace examples/minimal-skill-pack/workspace --skill hello-skill
```

题目结构见[出卷与判卷](../../docs/product/03-出卷与判卷.md)，完整流程见[端到端讲解手册](../../docs/guide/端到端讲解手册.md)。
