# Agent Skill 精简与重写研究综述

本文综述如何在不损失能力的前提下精简和改写 Agent Skill：现有研究提出了哪些方法、效果如何、各有什么局限，以及相关代码和工具能否直接使用。论文和工具的开源情况于 2026-11-26 核实，2026-12-01 增补递归自我改进（RSI，Recursive Self-Improvement）方向 4 项研究与工具的公开页面核实，方式是查阅论文页面和代码仓库页面，工具均未在本机运行。

## 要点

- 篇幅不决定价值。人工整理的短小 skill 能明显提高任务成功率，模型自己生成的 skill 反而略有拖累；看似相关的流程要求也可能让 Agent 多做无用功或做错。
- 修改方法要按内容的作用选择：重复的合并，低频的按需加载，确定性步骤下沉为脚本，有歧义或出错的根据执行证据重写。参数、命令、调用示例这类“操作锚点”要保住。
- 凭文本判断直接重写有风险；有执行反馈的修订和测量门控能纠错，但要付出评测成本，并且需要用未参与修订的任务验证泛化。
- 文本变短不等于费用下降。重复的指令大多按缓存费率计价，长度、质量和运行消耗要分别测量。
- 样本量小时，小幅收益或退化与运行波动区分不开，结论只在测试覆盖范围内成立。
- 这些研究都以一次性任务为主，没有评测问询、提供选项和等待用户确认这类交互行为。
- 执行与评测环节有成熟的开源框架；候选生成环节没有可直接使用的实现，需要按论文自行实现。

## 1. 为什么要重新审视 skill

### 1.1 价值不在篇幅

一份 skill 混合了几类性质不同的信息：决定何时使用的描述、直接控制执行的规则，以及辅助理解的背景、示例和模板。全部写进正文，每次任务都要承担同样的上下文负担，哪怕当前请求只用到其中一小部分。

SkillReducer 调查了 55,315 份公开 skill，发现描述缺失、正文混杂和引用材料加载过多等问题普遍存在。[1] 但这不意味着背景、示例和模板都是多余的：输出字段、边界条件和调用顺序有时只出现在示例中，删掉示例就删掉了唯一的行为依据。

SkillsBench 的结果说明了内容质量的作用。在 86 个任务、7 种 Agent 配置下，人工整理的 skill 平均把成功率提高 16.2 个百分点，模型自己生成的 skill 平均降低 1.3 个百分点；只含 2～3 个模块的短小 skill 优于完整文档。[8]

模型升级是重新评估的理由，但不能直接证明某条指令已经过时。模型可能掌握了通用概念，却仍不了解具体环境的工具契约；同一段提示在不同模型、任务或运行器下，效果也可能不同。

### 1.2 看似相关的指令也会出错

Dong 等把加载 skill 的运行与同一任务的参考运行（不用 skill，或用语义相近的 skill）逐一配对，找出由 skill 引起的问题。他们在 SkillsBench 和 SWE-Skills-Bench 上归因了 307 个案例：125 个功能失败，182 个效率退化。[2]

主要发现有三点：

- 功能失败很少来自明显无关的 skill，更多是看似适用的说明让 Agent 实现错误或遗漏了任务要求。
- 效率退化中最大的一类是过度流程（占效率退化案例的 53.3%），主要表现为过度验证（67 例）和繁重的实施流程（30 例）：skill 把仅在特定条件下才需执行的检查清单和构建步骤写成了每次任务都必须执行的固定动作。
- 效率退化不能只用提示长度解释。

这些数字来自研究选取的失败案例，不代表所有 skill 的失败比例。它们提示的检查方向是：一条流程要求是否必要，取决于任务条件和实际执行，不能只看它是否完整。

## 2. 主要改进方法

### 2.1 分层精简与按需加载（SkillReducer）

SkillReducer 把 skill 分成“路由描述”和“正文”两层分别精简，再用两道门控制质量。[1]

路由描述的精简方法：

- 把描述拆成语义子句，用 delta debugging 逐步删减，直到剩下的每一句都不可缺。
- 每次删减后，用模拟路由检验能否仍然选中目标 skill。候选集里放 4 个按 TF-IDF 相似度挑出的干扰 skill，再加 1 个同领域但用途不同的“影子” skill。
- 最后在真实的 Claude Code CLI 上复核。触发失败就逐步恢复被删子句（最多 3 步），仍失败则退回原描述。

正文的精简方法：

- 按段落分为核心规则、背景、示例、模板和冗余五类。
- 核心规则留在常驻正文；示例、模板和背景迁到按需读取的文件，示例每个概念只留一个，背景改写为摘要但保留事实；冗余内容删除。
- 每个迁出的文件标注“何时读取”和主题关键词，供 Agent 判断是否加载。

质量控制分三步：

1. Gate 1（忠实性检查）：由 LLM 检查各类内容的关键概念在精简后是否还在，不在就回滚该类内容。
2. Gate 2（任务评测）：每个 skill 跑 5 个任务，比较无 skill、原版和精简版三组。约 52% 的任务由代码测试评分，其余由 LLM 按评分细则评分。
3. 回升：精简版不如原版时，把失败细则所需的内容原样放回核心规则，重跑 Gate 2，最多 2 轮。

在 600 份 skill 上，描述平均缩短 48%，正文平均缩短 39%；86.0% 的 skill 达到或超过原版，平均分从 0.722 升到 0.742。在 4 个模型家族的 5 个模型上平均保持率为 0.965，在 OpenCode 框架上为 0.944。消融实验中，去掉内容分类后保持率下降约 6.8 个点，是影响最大的组件。这些是论文自定义的压缩与质量指标，不等同于任务成功率或费用有同样幅度的变化。

需要注意两点：

- 退化的 14% 中，约一半其实是 skill 已经过时（不用 skill 也能做好），17% 是评测噪声，真正由精简造成的退化占 33%，相当于全部 skill 的 4.7%。
- 反复出现的退化来自“示例即规范”：示例被迁出后，模型丢失了其中隐含的要求。Gate 2 也只能检验其生成任务覆盖到的情况。因此主文件变短只是结构变化，还要验证迁出的内容在需要时能被正确读取。

### 2.2 合并重复结构（SkillZip）

skill 在持续进化中会不断膨胀：成功流程和失败补丁不断追加，同一要求被写进多个分支、示例和警告。SkillZip 针对的就是这种情况。[3]

它的思路是“说明一次，多处引用”：重复规则放到共同适用的位置，相同的动作序列提取为共享过程，差异保留为显式例外。论文用带类型的最小描述长度目标来形式化这一压缩，并要求提取出的触发条件、流程关系、工具要求、义务和输出字段全部保留，罕见规则也按构造保留。

SkillZip 压缩时不需要执行评测任务，开销低。但“结构都保留了”依赖抽取结果正确，不能直接等同于实际执行时行为不变。

### 2.3 保留操作锚点（Xing 等）

Xing 等把 skill 重写看作质量与成本的权衡。[4] 有些信息篇幅很小，例如 API 签名、参数边界、代码片段和验证命令，却能省掉后续大量探索、调试和恢复。这类信息称为操作锚点。

研究比较了三种保留策略：API 与代码锚定、流程守护、规则与公式锚定。结果是不同任务族适合不同策略，没有一个通用模板胜出。按任务选择策略的选择器，在留出评测中把总成本降低 7.0%，冻结后迁移到其他模型平均降低 14.7%，验证器衡量的质量保持不变。

成本下降来自信息选择和下游行为的共同变化，不能只归因于输入变短。

### 2.4 根据执行反馈修订（SkillRevise、GEPA）

SkillRevise 处理的是“初始 skill 由 LLM 生成、质量较弱、没有历史轨迹”的冷启动场景。[5] 它先根据执行证据诊断缺陷，再从修复原则库中检索相关原则，对 skill 做局部修改，然后重新执行候选，保留预算内效用最高的版本。

在论文的 SkillsBench 设置中，成功率从 36.05% 提高到 61.63%，修订后的 skill 能迁移到其他执行器和任务环境。这个结果支持“执行反馈能改善初始生成的 skill”，不能推广为“对成熟的人工 skill 也有同样幅度的提升”。另外，在修订所用任务上的提升，本身不能说明对未见任务也有效。

GEPA 是更通用的提示优化方法：读取推理、工具调用和输出等轨迹，用自然语言反思提出修改，再从各有所长的候选中选择或组合。[6] 它的 `gskill` 模块用 SWE-smith 为一个代码仓库生成约 300 个可验证任务，以此学习该仓库专用的 skill。[9] 把 GEPA 用于裁剪已有 skill 时，需要自己定义质量目标、长度限制和费用口径，而且每轮搜索都要执行大量任务。

### 2.5 测量门控的增删（Cortex）

Cortex 对“新增”和“删除”使用同一道测量门。[10] 它把开发者会话中的纠正保存为可重放的任务，针对反复出现的纠正，一次只起草一条 skill 或规则；删除已有文本前也按同样方式测试。Agent 从未使用过的文本既不加入也不删除。

判定由脚本完成，不用模型打分。候选要通过以下规则：

- 先在候选来源的任务上筛选（每个任务每组 2 次），再在全部任务上确认（每个任务每组 3 次）。
- 有净收益，且没有任务在三次运行中多失败一次以上。
- 不加候选时始终通过的任务，加上候选后仍须全部通过。
- 净胜次数至少为 2，且候选至少在一次运行中被实际加载。

在 Claude Haiku 4.5 和一个专门构建的测试仓库上，留出任务通过率从 22% 提高到 77%（+55.0 个百分点，95% 置信区间 +34.1～+74.1），没有可学内容的对照组变化 -0.8 个百分点。换成 Claude Sonnet 5 后收益只有 +5.6 个百分点；在一个很少需要纠正的真实开源项目上，没有学到任何内容。Cortex 拒绝了全部植入的无用或有害建议，但有害规则没有得到判定，所以这只能说明它不保留未使用的文本，不能说明它能识别有害内容。

### 2.6 把确定性步骤下沉为工具（EfficientSkill）

EfficientSkill 面向一次任务中要多轮调用工具的 Agent。[11] 它分两步：先在不考虑 token 的条件下找到可靠的 skill，再以准确率为约束进行剪枝，包括缩短指令、限制 Agent 轮数，以及把可复用的代码移到工作区工具中，使这部分实现不再占用提示。

在 MATH-500、ALFWorld 和 SpreadsheetBench 上与 EvoSkill 相比，12 种配置中有 11 种的输出 token 下降，最多下降 80%，各基准的平均准确率都有提高。这里的“多轮”指 Agent 的工具调用轮次，不涉及与用户的问询和确认。

### 2.7 递归自我改进与受控文本优化（SkillOpt、CoEvoSkills、Skill∞ 和 Skill-RSI）

这一组工作直接面向 Agent Skill 的自动化持续演化，按是否递归修改优化器自身以及验证严谨度可分为两类。

SkillOpt 把单个 `SKILL.md` 视作冻结底座模型外部的文本空间参数，用有界编辑预算（textual learning-rate budget）控制每轮仅输出有限数量的 `add`、`delete` 和 `replace` 局部操作，避免全文重写破坏已有规则。[14] 候选补丁经由小批（minibatch）轨迹对比反思产生，只有严格提升留出验证集得分才会被合并；被拒绝的补丁写入负样本缓冲区（rejected-edit buffer），配合跨 epoch 慢更新防止优化器重复试错。其配套工具 `skillopt-sleep` 支持定期采集本地编码会话并重放验证，通过后暂存修改交人工确认。微软在仓库说明中指出，该方法在高频重复、信号清晰且存在提升空间的任务上有效，在强模型已饱和或噪声较大的任务上提升不明显（与“测量规模的限制”中“Skill Issue”的实验结果一致）。

CoEvoSkills 针对包含说明、辅助脚本和参考文档的多文件 skill 包，把 Skill Generator 与 Surrogate Verifier（代理验证器）放入协同演化循环。[15] 代理验证器在不接触受保护测试答案的前提下自主生成可执行检查脚本，为生成器提供细粒度诊断反馈；每轮修订后，再由不共享生成历史的隔离 Agent 运行真实评测。消融实验表明，在 SkillsBench 设置下，去掉代理验证器、仅保留黑盒通过与否反馈时，通过率从 71.1% 降至 41.1%，说明细粒度中间诊断信号对多文件技能演化具有关键作用。

Skill∞ 进一步将反思诊断、候选提议、独立评审和预算分配封装为独立的 meta-skill，元 Agent 使用该 meta-skill 优化任务 skill，同时用相同流程递归优化 meta-skill 本身。[16] 在论文报告的实验设置中，Skill∞ 在 SkillsBench 上达到 60.7% 的通过率（高于人工整理基线 56.4% 与 SkillEvolver 的 54.5%），在 KernelBench 上取得 1.62 的正确性加权平均加速比。由于采用内外双层循环，其沙箱评测开销高于单层演化，且未设置篇幅上限和推理费用硬门控。

在开源社区工程工具中，`justinwetch/Skill-RSI` 先围绕目标领域构建包含术语、权威标准和常见错误模式的领域本体（ontology）作为防漂移护栏，再将 skill 拆分为带显式假设和回归指标的可测切面，通过单变量 champion/challenger 对照迭代并用 AI 裁判按评分细则选优，同时记录失败路径（dead ends）。[17] 该模式便于快速启动单个 skill 的自动消融，但依赖模型裁判打分，在代码与命令行等具备确定性检查的工程场景中稳定性弱于脚本检查器。

## 3. 缩短、重写与成本

### 3.1 删减与重写的结果不同

Xu 与 Wu 在 40 个 SkillsBench 任务上比较了几种缩短方式：保留原句的程序删减、模型重写和部分加载，并在大小两个模型上每个任务各跑三次。[7] 起点是已经整理过的 skill；重写模型只能看到原文、固定指令和 token 预算，看不到任务和执行轨迹。

结果如下：

- skill 最多缩短 54%，但任务费用持平或略高于原版。
- 保留原句的删减，成功率与原版相当。
- 小模型上，原版成功率为 42.5%，模型重写后为 29.2%～37.5%；换用更强的重写模型，下降依旧。
- 多重比较校正后，只有“换执行模型”的效应仍然显著：换成大模型，成功率提高 18～27 个百分点，费用增加到原来的 4.6～6.5 倍。

因此，重写后的下降值得警惕，但不足以得出“模型重写普遍有害”的结论。

### 3.2 长度节省不等于成本节省

在 Xu 与 Wu 的实验中，95.0% 的输入 token 按缓存费率计价。[7] 费用按记录的未缓存输入、缓存输入和输出 token，乘以供应商公开单价计算，只覆盖任务求解阶段；生成重写版本的一次性费用另行报告。这不是包含基础设施、开发和评测在内的完整账单。

由于缓存，重复指令的边际成本很低，工具输出、推理和多轮尝试往往占消耗的大头。删掉关键的操作信息，省下的少量输入可能被额外的探索抵消；反过来，保留一段正确的调用示例，也可能因为减少重试而更省钱，这与 Xing 等对操作锚点的分析一致。[4] EfficientSkill 的结果也表明，减少执行轮次和输出，比缩短文本对费用的影响更直接。[11]

因此要分别衡量三个量：

- 内容长度：主文件、完整包和实际加载内容的大小，统计范围要写明。
- 任务质量：结果正确性、触发效果和必要行为；平均分不能代替关键场景的检查。
- 运行消耗：完成任务所用的输入、输出、工具调用、时间和对应费用。

### 3.3 测量规模的限制

“Skill Issue”用代码仓库中合并后又被回退的 PR 构造任务。[12] 在 3 个 Kotlin 仓库上，GEPA 生成的文档平均提高 4.9 个百分点，SkillOpt 只比初始文档高 0.1 个百分点。但在这个数据规模下，单个仓库上 GEPA 的收益与 Agent 的运行波动区分不开。作者还指出，合成任务太简单时，强模型不看文档也能完成，测不出文档的价值。

重复运行用来观察随机波动，独立任务用来检查泛化，两者解决的是不同问题。没有观察到退化，只能说明在测试覆盖的范围内没有发现退化；没有覆盖到的行为，以及无法区分的微小差异，仍然是不确定的。

### 3.4 各研究的条件对比

上述研究的条件不同，结果并不直接矛盾。

| 研究 | 修改对象与方式 | 反馈与衡量重点 |
| --- | --- | --- |
| SkillReducer | 路由描述、正文结构和辅助材料 | 忠实性检查、三组任务对照、压缩与质量 |
| SkillZip | 反复积累的重复规则与流程 | 抽取结构的覆盖约束，压缩时不执行任务 |
| Xing 等 | 不同类型的操作信息 | 固定任务条件下的质量与运行成本 |
| SkillRevise | 初始生成、尚不完善的 skill | 执行反馈、修订效用及迁移表现 |
| GEPA | 通用提示及其组成部分 | 轨迹反思与候选搜索效果 |
| Cortex | 逐条新增或删除的 skill 与规则 | 有无该条文本的重复配对运行，按规则判定 |
| EfficientSkill | 指令、轮数和可下沉的代码 | 准确率约束下的 token 与费用 |
| Xu 与 Wu | 已整理的 skill，单次删减或重写 | 无执行反馈的缩短，成功率与计价成本 |
| SkillOpt | 文本空间有界局部增删改、负样本缓冲区与慢更新 | 小批轨迹反思、留出验证门与重复任务收益 |
| CoEvoSkills | 多文件 skill 包与代理验证器协同演化 | 可执行诊断反馈与隔离环境真实终验 |
| Skill∞ | 任务 skill 与负责优化的 meta-skill 同步递归演化 | 跨任务元策略泛化与基准通过率 |
| `justinwetch/Skill-RSI` | 领域本体护栏与单变量切面消融 | 显式假设对照、死胡同记录与模型裁判细则 |

归纳起来是两类活动：一类凭文本判断直接生成更短的版本，可能丢掉没被识别出来的重要信息；另一类根据执行结果反复修订，能纠正错误，但要付出评测成本，还要防止只适应见过的任务。保守删减与反馈重写各有适用条件，现有结果不支持某个固定的先后顺序。

## 4. 裁剪与消融的方法论

把上述研究合起来，可以得到一套裁剪与消融的步骤。括号中是每一步的依据。

1. 建立基线：同一批任务在“无 skill”和“原版”两组上重复运行。原版不比无 skill 好，说明 skill 在当前模型上已经过时，应考虑下线而不是裁剪（SkillReducer、Cortex）。
2. 拆解内容：把触发描述、核心规则、操作锚点、背景、示例、模板和冗余分开，标出“示例即规范”的段落（SkillReducer、Xing 等）。
3. 提出修改假设：配对比较有无 skill 的执行轨迹，找出 skill 引起的多余验证、繁重流程和错误实现。知识问答和静态检查可以帮助发现候选修改点，但不能替代实际执行；从未被使用的文本也不能作为删改依据（Dong 等、Cortex）。
4. 按层生成候选：描述用逐句删减加干扰 skill 检验；正文中的重复规则合并为共用结构，低频材料迁到按需读取的文件，确定性步骤下沉为脚本；原版做不好的部分根据失败轨迹局部重写（SkillReducer、SkillZip、EfficientSkill、SkillRevise）。
5. 静态门：检查关键概念和结构是否保留，不通过就回滚（SkillReducer 的 Gate 1、SkillZip）。
6. 执行门：候选与原版在相同任务上重复配对运行，按预先定好的规则判定，例如“始终通过的任务不得退化”“净收益达到阈值”“候选确实被加载”。失败时把所需内容原样放回，轮次设上限（SkillReducer 的 Gate 2、Cortex）。
7. 留出验证：在没有参与修订的任务上确认收益，开发任务上的提升不能代替泛化证据（SkillRevise、Cortex）。
8. 分别报告：长度、质量和运行消耗分开报告；样本量不足以区分波动时如实说明（Xu 与 Wu、“Skill Issue”）。

依赖问询、提供选项和等待确认的 skill，交互行为的保持需要另行定义检查方法，上述研究没有覆盖这一点。

## 5. 开源与工具现状

### 5.1 论文代码

| 研究 | 代码与数据 | 许可 | 可用程度 |
| --- | --- | --- | --- |
| SkillReducer [1] | 作者未发布；论文 v2（2026-06-24）页面无代码链接 | — | 只能按论文复现。第三方的 [David0Ming/skill-compressor](https://github.com/David0Ming/skill-compressor) 是一个 Claude Code skill，只做静态压缩，有测试时才跑 Gate 2，其引用的论文作者与原文不符 |
| SkillZip [3] | 未找到代码链接 | — | 只能按论文复现 |
| Xing 等 [4] | [1Reminding/Skill_EE](https://github.com/1Reminding/Skill_EE)：画像、重写策略、质量成本指标和策略选择器 | Apache-2.0 | 画像和重写提示生成可离线运行；完整执行需要 SkillsBench 和 Harbor 兼容的任务，仓库不含 |
| SkillRevise [5] | [HKUST-KnowComp/skillrevise](https://github.com/HKUST-KnowComp/skillrevise)：诊断、原则库和修订操作，附 3 个基准任务包 | MIT | 需要自备符合其轨迹约定的执行器和独立验证器；不含论文用的 Codex 和 Claude Code 启动器 |
| Dong 等 [2] | 未找到代码与数据链接 | — | 只能借鉴差分归因方法 |
| Xu 与 Wu [7] | Zenodo 上的数据与复现脚本 | 页面未注明代码许可 | 可参考实验设计 |
| GEPA [6] | [gepa-ai/gepa](https://github.com/gepa-ai/gepa)，`pip install gepa`，提供 `optimize_anything` 接口和 `gskill` 模块 [9] | MIT | 可直接使用，需自行提供评测函数 |
| Cortex [10] | [samugit83/cortex](https://github.com/samugit83/cortex)：CLI，`/harvest`、`/evolve` 和 `/prune` 命令，以及评测实验室 | MIT | 只支持 Claude Code 2.1.276 及以上版本，用无头 `claude -p` 执行 |
| EfficientSkill [11] | 未找到代码链接 | — | 只能借鉴方法 |
| “Skill Issue” [12] | 未找到代码链接 | — | 只能借鉴评测设计 |
| SkillOpt [14] | [microsoft/SkillOpt](https://github.com/microsoft/SkillOpt)：文本空间优化器与 `skillopt-sleep` 本地会话重放 | 未核实 | 可复用有界编辑、拒改缓冲区与验证门思路 |
| CoEvoSkills [15] | [Zhang-Henry/CoEvoSkills](https://github.com/Zhang-Henry/CoEvoSkills)：Skill Generator 与代理验证器协同演化框架 | 未核实 | 可借鉴多文件包演化与无标签诊断信号生成 |
| Skill∞ [16] | [taowangcheng/Skill-Infinity](https://github.com/taowangcheng/Skill-Infinity)：meta-skill 元级递归演化框架 | MIT | 双层容器评测开销高，适合积累跨技能数据后借鉴 |

### 5.2 评测框架与基准

| 名称 | 作用 | 许可 | 与 skill 裁剪的关系 |
| --- | --- | --- | --- |
| [NVIDIA SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) | Tier 1 静态检查、Tier 2 去重、Tier 3 有无 skill 配对运行与版本比较；输出 Skill Lift、token 用量和按价格文件估算的成本 | Apache-2.0 | 可承担基线、执行门和版本比较；不生成裁剪候选 |
| [Harbor](https://github.com/harbor-framework/harbor) | SkillEvaluator 0.9.0 固定使用的执行层（0.25.0），负责任务格式、Agent 适配、沙箱、检查器和 ATIF 轨迹；支持多步任务、逐步检查器、`min_reward` 提前终止和 `resume_trajectory` 续接会话 [13] | Apache-2.0 | 多步任务按固定顺序发送后续指令；main 分支的 OpenCode 适配器声明支持续接（`--continue`） |
| [SkillsBench](https://github.com/benchflow-ai/skillsbench) [8] | 11 个领域的 86 个可验证任务，每个任务附人工整理的 skill，基于 Harbor 运行 | 未核实 | 多数论文的评测基准，可作为复现方法时的参照 |

### 5.3 候选生成辅助工具

| 名称 | 做法 | 许可 | 局限 |
| --- | --- | --- | --- |
| Anthropic skill-creator | 有 skill 与无 skill（或旧版本）并行运行、评分，汇总基准和方差；支持盲比较；`run_loop.py` 优化触发描述 | Apache-2.0 | 依赖 Claude Code 的子 Agent 和 `claude -p` |
| [skill-ablation](https://github.com/siyangsun/skill-ablation) | Claude Code 插件，按块判定 CUT、SOFTEN、KEEP 或 UNSURE，并生成精简版 | 未注明 | 0.2 版只做启发式判定，不运行有无删减文本的对照；共 5 次提交 |
| [systrim](https://github.com/joelvarun/systrim) | 把系统提示拆成单条规则，按 TF-IDF 独特性、约束强度和位置打分，合并近似项并删除低分项 | 未注明 | 只做静态评分，不执行任务；共 1 次提交 |
| [Skill-RSI](https://github.com/justinwetch/Skill-RSI) | 独立工具与 Codex 插件，通过领域本体、单变量切面消融和死胡同记录迭代优化 skill | 未核实 | 依赖 AI 裁判与评分细则，缺少篇幅和费用硬约束 |

除 SkillEvaluator、Harbor、GEPA、SkillsBench 与“递归自我改进与受控文本优化”新增的 4 个项目外，其余上述仓库多处于早期阶段，星标都在 20 以下（2026-11-26 核实）。

## 参考文献

[1] Yudong Gao 等. *SkillReducer: Optimizing LLM Agent Skills for Token Efficiency*. arXiv:2603.29919. [论文](https://arxiv.org/abs/2603.29919) · [正文 v2](https://arxiv.org/html/2603.29919v2)。

[2] Gen Dong 等. *Agent Skills Can Be Harmful: An Empirical Study of Skill-Induced Failures in LLM Agents*. arXiv:2608.11888. [论文](https://arxiv.org/abs/2608.11888)。

[3] Xiaofan Bai 等. *SkillZip: Evaluation-Free Skill Compression for Self-Evolving Agents by Discovering Reusable Structure*. arXiv:2608.11079. [论文](https://arxiv.org/abs/2608.11079)。

[4] Qinghua Xing 等. *What Should a Skill Remember? Quality–Cost Trade-offs in Cost-Aware Skill Rewriting for Language Model Agents*. arXiv:2606.09421. [论文](https://arxiv.org/abs/2606.09421) · [代码](https://github.com/1Reminding/Skill_EE)。

[5] Yuxuan Liu 等. *SkillRevise: Improving LLM-Authored Agent Skills via Trace-Conditioned Skill Revision*. arXiv:2606.01139. [论文](https://arxiv.org/abs/2606.01139) · [代码](https://github.com/HKUST-KnowComp/skillrevise)。

[6] Lakshya A. Agrawal 等. *GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning*. arXiv:2507.19457. [论文](https://arxiv.org/abs/2507.19457) · [代码](https://github.com/gepa-ai/gepa)。

[7] Xiaonan Xu、Wenjing Wu. *Shortening agent skills leaves LLM agent cost unchanged*. arXiv:2607.03048. [论文](https://arxiv.org/abs/2607.03048) · [数据与复现脚本](https://doi.org/10.5281/zenodo.21148499)。

[8] *SkillsBench: Benchmarking How Well Agent Skills Work Across Diverse Tasks*. arXiv:2602.12670. [论文](https://huggingface.co/papers/2602.12670) · [代码](https://github.com/benchflow-ai/skillsbench)。

[9] GEPA 团队. *Automatically Learning Skills for Coding Agents*. [博客](https://gepa-ai.github.io/gepa/blog/2026/02/18/automatically-learning-skills-for-coding-agents/) · [gskill 代码](https://github.com/gepa-ai/gepa/tree/main/src/gepa/gskill)。

[10] Samuele Giampieri. *Cortex: Measurement-Gated Evolution and Pruning of Coding-Agent Skills and Rules*. arXiv:2610.14216. [论文](https://arxiv.org/abs/2610.14216) · [代码](https://github.com/samugit83/cortex)。

[11] *EfficientSkill: Learning Skills for Token-Efficient Multi-Turn Agents*. arXiv:2611.19823. [论文](https://arxiv.org/abs/2611.19823)。

[12] *Skill Issue: Lessons from Optimizing Repository SKILLs for Coding Agents*. arXiv:2609.12742. [论文](https://arxiv.org/abs/2609.12742)。

[13] Harbor Framework. *Multi-step Tasks*. [文档](https://docs.harborframework.com/tasks/multi-step) · [OpenCode 适配器](https://github.com/harbor-framework/harbor/blob/main/src/harbor/agents/installed/opencode.py)。

[14] *SkillOpt: Executive Strategy for Self-Evolving Agent Skills*. arXiv:2605.23904. [论文](https://arxiv.org/abs/2605.23904) · [代码](https://github.com/microsoft/SkillOpt)。

[15] Hanrong Zhang 等. *CoEvoSkills: Self-Evolving Agent Skills via Co-Evolutionary Verification*. arXiv:2604.01687. [论文](https://arxiv.org/abs/2604.01687) · [代码](https://github.com/Zhang-Henry/CoEvoSkills)。

[16] Wangcheng Tao 等. *Skill∞: Recursive Self-Improvement for Agent Skill Optimization*. arXiv:2610.35434. [论文](https://arxiv.org/abs/2610.35434) · [代码](https://github.com/taowangcheng/Skill-Infinity)。

[17] Justin Wetch. *Skill-RSI*. [代码](https://github.com/justinwetch/Skill-RSI)。
