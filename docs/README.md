# 文档索引

## 目录

| 目录 | 内容 | 维护 |
| --- | --- | --- |
| `product/` | 产品文档：术语与目录、需求、规格、出卷与判卷、架构、接入指南、产物结构，按编号 00–06 排列 | 维护 |
| `guide/` | 讲解手册、端到端实例与对照，含两个可离线打开的 HTML 页面 | 维护 |
| `research/` | 调研 | 维护 |
| `slides/` | 汇报幻灯片 | 按需 |
| `archive/` | 历史资料 | 不再维护 |

## 阅读顺序

1. [端到端讲解手册](guide/端到端讲解手册.md)：流程总览，是唯一完整的步骤说明，包括每一步的命令、由人还是系统完成、写出什么，以及两道人工门禁。
2. [出卷与判卷](product/03-出卷与判卷.md)：题集结构、三种出题方式、preflight 与三探针验题、锁版和判卷链路。
3. [产物结构](product/06-产物结构.md)：产物命名规则、每步产物清单，以及运行目录、诊断、准入、审阅包、状态与交付文件的字段。
4. 用真实跑批对照：
   - [端到端实例：rust-tree](guide/端到端实例-rust-tree.md)：一个技能从出题到交付的完整实例，逐题说明题目考什么、怎么判、原版与定稿各得几分。
   - [端到端对照：rust-cicd](guide/端到端对照-rust-cicd.md)：dev 达标、留出集退回的案例。
   - [端到端流程图解](guide/端到端流程图解.html)：交互式泳道图。
   - [端到端实例页：rust-tree](guide/端到端实例-rust-tree.html)：逐步摘录真实文件原文的单页，由 `python scripts/build_e2e_page.py` 生成。
5. 规范与设计：
   - [术语与目录规范](product/00-术语与目录规范.md)：用语、目录树、项目目录约定。
   - [需求](product/01-需求.md)：G-1～G-6。
   - [规格](product/02-规格.md)：S-1～S-10，含准入条件与插件契约。
   - [架构设计](product/04-架构设计.md)：五层架构与阶段状态机。
6. [候选改写与技能包接入指南](product/05-候选改写与技能包接入指南.md)：接入新技能包、改写方法与 5 路分流、策略插件。
7. 调研：
   - [Agent Skill 精简与重写研究综述](research/skill-improvement-research.md)
   - [Skill 裁剪验证方法](research/skill-pruning-validation.md)
8. 历史资料见 [archive/](archive/README.md)，汇报幻灯片见 [slides/](slides/)。
