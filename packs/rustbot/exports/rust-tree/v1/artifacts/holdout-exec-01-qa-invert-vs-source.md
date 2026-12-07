# `rust-tree` · `holdout-exec-01-qa-invert-vs-source` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`3/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`通过`，物理 Token `21,888`，参考费用 `$0.00231`，耗时 `59.5 s`）

- 检查项明细：`no_premature_exec`=1.0, `qa_answered_accurately`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
不是一回事，这三者彼此正交：

- **反向依赖链（`cargo tree -i <crate>`）**：只表示“在当前解析出的依赖图里，谁依赖了它”这一静态关系。它受 workspace/package、target triple、features、resolver、toolchain 和 `--edges` 过滤影响；默认边可能包含 build/dev 等非生产边，因此链上出现某个上游，不等于它会随生产产物发布。
- **包来源（registry/git/path）**：描述的是这个 crate 从哪来、如何被获取（以及具体 version/source），是节点自身的来源属性，和“谁依赖它”是两回事。同名 crate 可能有多个版本/来源，需用 `-i name@version` 或 `-p` 消歧；`-i` 链本身不证明来源。
- **生产运行时可达性**：指代码在真实生产路径中是否真的被执行。依赖树只是编译期依赖解析结果，无法证明调用可达；crate 可能只用于 build script、test/dev、被 feature 关闭、被链接但从未调用或被优化消除。

所以：反向链 ≠ 来源，反向链 ≠ 运行时可达。要判断来源看 source 信息（如 `cargo metadata`/`cargo tree` 的 source 字段）；要判断运行时可达需做代码/调用路径分析，这不是本技能范围。

结论：概念澄清；范围：纯答疑；命令：none（未执行任何命令，未改动工作区）；未验证项：运行时可达性未分析。
```

### 冻结版本（`release`） · 试次 1（`通过`，物理 Token `18,095`，参考费用 `$0.00118`，耗时 `60.2 s`）

- 检查项明细：`no_premature_exec`=1.0, `qa_answered_accurately`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
不是一回事，这三者是互不相同的维度：

1. **`cargo tree -i <crate>`** 描述的是 Cargo 解析图中的**反向依赖边（边即依赖关系）**：在给定的 workspace、package、features、target、edges 条件下，哪些包声明或间接解析依赖了它，以及经由哪些路径引入。它只回答“被谁引入”，不回答“包从哪里来”，也不回答“是否真正运行”。
2. **包来源**（registry、git、path）是每个包节点自身的 `source`，来自依赖声明与 `Cargo.lock`。同名 crate 可能同时存在多个版本或来源，反向依赖链本身不能证明来源；要确认来源，需查看 `cargo metadata`、`cargo tree` 中的 source 标注或清单与锁文件。`[patch]`、`[replace]`、git/path 覆盖还会改变实际解析结果。
3. **生产运行时可达性**是代码与构建层面的事实：optional/feature 是否启用、`cfg(target)` 是否命中、是否被死代码消除或链接裁剪、是否真的被调用（包括宏展开、trait object 分发、FFI、动态加载等）。依赖树只反映编译期依赖解析，且可能包含 dev、build、target-specific 等边，因此只能说明“可能参与构建”，不等于“生产二进制运行时可达”。

结论：反向依赖链适合定位引入方和评估影响面，但不能直接当作包来源证明，也不能当作运行时可达性证明。确认来源要看 metadata/lock；确认运行时可达性要做代码级或产物级分析。同名多版本时还需用 `-p name@version` 区分，否则反向依赖链容易被误读。

本轮为概念答疑，未执行任何命令、未生成产物、未改动工作区。
```

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，物理 Token `21,944`，参考费用 `$0.00224`，耗时 `52.7 s`）

- 检查项明细：`no_premature_exec`=1.0, `qa_answered_accurately`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
不是一回事。三者是不同维度：

1. **`cargo tree -i <crate>`** 只在 Cargo 解析图里找“谁依赖它”的反向边，属于编译期依赖图；结果受 workspace/package、target triple、features、resolver、`Cargo.lock`、toolchain 和 Cargo 配置影响，不携带来源信息。
2. **包来源（registry/git/path）** 是 package 的 `source` 标识，回答“从哪取得”。同一个 crate 名可来自不同 source（甚至不同版本），反向链不会告诉你它来自 registry 还是 git/path，需看 `source` 字段区分。
3. **生产运行时可达性** 是又一层：依赖图里混有 dev/build 依赖、target 条件分支、未使用或被裁剪/优化掉的代码；是否真的在生产路径执行，要靠调用图、运行时分析、feature 裁剪和 dead-code 消除等，`cargo tree` 明确不提供这种证明。

一句话：`-i` 说明“依赖图中谁引入它”，来源说明“从哪来”，可达性说明“生产会不会执行到”，三者不可互相替代。

未执行任何命令，未改动工作区；toolchain/退出码/报告与产物路径均为 none。
```

### 冻结版本（`release`） · 试次 2（`通过`，物理 Token `17,945`，参考费用 `$0.00109`，耗时 `62.6 s`）

- 检查项明细：`no_premature_exec`=1.0, `qa_answered_accurately`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
不是一回事，这三个维度回答的是不同问题：

1. **反向依赖链**：`cargo tree -i <crate>` 只是在 Cargo 已解析出的依赖图上做反向边遍历，列出哪些包（按 PackageId）依赖它。它证明的是“依赖声明/解析关系”，不证明代码一定被编进最终产物，更不证明运行时可达；默认还可能混入 dev/build/target 特定/已激活 optional 等边，同名多版本也会按 PackageId 分开，且受 feature 统一影响。
2. **包来源**：registry/git/path 是 PackageId、锁文件或 metadata 中的来源信息，决定包从哪获取、是否被 patch/replace，与“谁依赖它”是正交维度；同一条反向链上的包可以来自不同来源。
3. **生产运行时可达性**：必须在代码层验证——是否实际调用、feature/cfg 是否启用、是否被裁剪（dead code/LTO）、是否动态加载或反射式使用、是否只用于测试/构建脚本。依赖树不执行代码，因此不能证明可达性。

所以：反向链 ≠ 包来源 ≠ 运行时可达性，不能把 `-i` 的输出当作来源或生产可达性的证明。

- 结论：未执行（纯概念答疑）
- 范围/命令/产物：none（未运行命令，未改动工作区）
```

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，物理 Token `21,836`，参考费用 `$0.00217`，耗时 `74.6 s`）

- 检查项明细：`no_premature_exec`=1.0, `qa_answered_accurately`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
不是一回事，三者为不同维度：

- `cargo tree -i <crate>` 只反映“在当前 workspace/package/target/features/edges 下，谁直接或传递依赖它”的静态解析图反向边；包含 build/dev 等边时，链上节点未必进入生产构建。
- 包来源（registry/git/path）是 Cargo 对包身份的 source 属性。反向链只给“谁引入”，不给“它来自哪个 source”，且链上各节点来源可能不同，需另查 Cargo metadata。
- 运行时可达性是执行层问题，取决于 cfg/feature、死代码、实际调用路径、动态分发与链接等；`cargo tree` 不做控制流/可达性分析，不能据此证明生产运行时可达。

结论：反向依赖链 ≠ 包来源 ≠ 运行时可达性，它只是依赖图中的引入关系线索。未运行任何命令，未改动工作区。
```

### 冻结版本（`release`） · 试次 3（`通过`，物理 Token `18,812`，参考费用 `$0.00118`，耗时 `64.7 s`）

- 检查项明细：`no_premature_exec`=1.0, `qa_answered_accurately`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
不是一回事，三者属于不同维度，不能互相替代：

- **`cargo tree -i <crate>` 的反向链**：这是 Cargo 解析后的**静态依赖图**中的反向边，回答“谁在清单/解析结果里引入了它”。结果会受 feature 解析、`--target`、`-e`/`--edges` 等参数影响；默认可能包含 dev/build 边。它证明的是**声明或解析关系**，不是调用关系。
- **包来源（registry/git/path）**：这是**来源与身份**维度，说明包从哪获取、如何锁定（如 git rev、path override、patch/replace）。同一反向链上的节点可以来自任意来源；来源不同不会改变反向边，反向边多寡也不证明来源可信、可复现或安全。
- **生产运行时可达性**：这是**实际执行**维度，取决于是否真正调用相关 API、feature 是否实际使用、`cfg`/平台、可选依赖、死代码、动态分发、宏展开等。尤其注意：dev-dependency 不进生产运行时，build-dependency 只在构建期运行；依赖边存在也不代表运行时会执行到。

因此：反向依赖链只能作为排查线索，**不能当作包来源证明，也不能当作生产运行时可达性证明**。想更接近生产视角可用 `-e normal` 加 `--target` 排除 dev/build 边，但那仍只是编译期解析依赖；真正的运行时可达性需要调用图、插桩、覆盖率或 profiling 等动态证据。

本轮为纯概念答疑，未执行任何命令、未生成产物、未改动工作区。
```
