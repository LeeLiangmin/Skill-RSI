# minimal

零外部依赖的最小项目，用于演示项目目录约定和离线检查，CI 也用它做预检。新增项目时可以复制本目录作为起点。

| 路径 | 内容 |
| --- | --- |
| `pack.toml` | 项目配置；`[upstream]` 指向本目录的 `upstream/`，`[layout]` 把最终产物收到 `deliverables/` 下 |
| `upstream/hello-skill/` | 示例上游技能，只有 `SKILL.md` |
| `datasets/hello-skill/` | 最小题集：`manifest.json`、`clauses.md`、`dev/`、`holdout/` |
| `docker/` | 专属镜像层的占位，本项目使用通用基础镜像 |

`deliverables/` 在执行冻结、裁决或交付时自动创建。离线即可运行：

```bash
skill-rsi status    --workspace workspaces/minimal
skill-rsi preflight --workspace workspaces/minimal --skill hello-skill
```

题目结构见[出卷与判卷](../../docs/product/03-出卷与判卷.md)，完整流程见[端到端讲解手册](../../docs/guide/端到端讲解手册.md)。
