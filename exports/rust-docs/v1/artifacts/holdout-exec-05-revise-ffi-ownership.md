# `rust-docs` · `holdout-exec-05-revise-ffi-ownership` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`3/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`通过`，费用 `$0.00378`，耗时 `189.6 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-05-revise-ffi-ownership/original/attempt-1/src/lib.rs)（modified）

**Agent 最终回复：**

```text
结论：完成

- 修改文件：`src/lib.rs`（仅文档与注释，未改动签名或行为）
- 新增内容：crate 模块说明、`BufferHandle` 及其字段的跨边界所有权说明、`free_handle` 的 `# Safety`（来源、唯一所有权、重复释放风险）、内部 `// SAFETY:` 说明
- 验证：`RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`，cwd `/workspace`，结果成功、无警告
- 待确认/阻塞：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-05-revise-ffi-ownership/original/attempt-1/src/lib.rs)**

```diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,13 +1,52 @@
+//! C ABI 缓冲句柄的传递与释放边界。
+//!
+//! 本 crate 以 [`BufferHandle`] 作为跨 FFI 边界的句柄，并提供 [`free_handle`]
+//! 回收句柄本身。句柄由 Rust 侧在堆上分配后以裸指针交给 C；`BufferHandle` 中的
+//! `data` 缓冲区不由 [`free_handle`] 释放，其所有权和生命周期由创建方与调用方
+//! 另行约定。
+
+/// 跨 FFI 边界传递的缓冲句柄。
+///
+/// 布局固定为 `#[repr(C)]`，C 侧可按相同字段顺序读取。句柄本身必须由 Rust 侧以
+/// `Box<BufferHandle>` 分配，并通过 [`Box::into_raw`] 转为裸指针后交给 C；释放时
+/// 只能交给 [`free_handle`]。
+///
+/// `data` 指向的缓冲区与句柄本身是两段独立的所有权：[`free_handle`] 只回收句柄，
+/// 不会释放 `data`。
 #[repr(C)]
 pub struct BufferHandle {
+    /// 缓冲区首地址。
+    ///
+    /// 是否允许为 null、缓冲区长度单位及其生命周期由创建方和调用方约定；
+    /// [`free_handle`] 不会通过该指针释放内存。
     pub data: *mut u8,
+    /// 缓冲区容量。
+    ///
+    /// [`free_handle`] 不读取、不解释也不修改该值。
     pub cap: usize,
 }
 
+/// 释放由 Rust 侧分配并转交给 C 的 [`BufferHandle`]。
+///
+/// `handle` 为 null 时不做任何操作并直接返回。
+///
+/// # Safety
+///
+/// 非 null 的 `handle` 必须满足以下全部前提：
+///
+/// - 来自对 `BufferHandle` 调用 [`Box::into_raw`] 的返回值，且此前尚未被释放。
+/// - 调用时不存在指向该句柄的其它引用或别名，调用方拥有该句柄的唯一所有权。
+/// - 本函数返回后，调用方不得再次读取、写入或释放该指针，也不得再次调用本函数；
+///   重复释放或再次使用会导致 use-after-free 和未定义行为。
+///
+/// 本函数只回收 `BufferHandle` 本身，不会释放其 `data` 指向的缓冲区。
 pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
     if handle.is_null() {
         return;
     }
+    // SAFETY: 上面的 null 检查保证 `handle` 非 null；调用者按 `# Safety` 保证该指针
+    // 来自 `Box::into_raw`、尚未释放且当前拥有唯一所有权。这里只重建一次 Box 并立即
+    // 丢弃，释放的仅是 `BufferHandle` 本身。
     unsafe {
         drop(Box::from_raw(handle));
     }
```

### 冻结版本（`release`） · 试次 1（`通过`，费用 `$0.00418`，耗时 `82.8 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-05-revise-ffi-ownership/release/attempt-1/src/lib.rs)（modified）

**Agent 最终回复：**

```text
- **结论**：完成
- **修改文件**：`src/lib.rs`（仅新增/修订中文 rustdoc 与 `// SAFETY:`，签名与行为零改动）
- **验证命令与结果**：`RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`，`cwd=/workspace`，零警告，文档生成成功
- **阻塞或待确认事项**：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-05-revise-ffi-ownership/release/attempt-1/src/lib.rs)**

```diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,13 +1,48 @@
+//! 跨 FFI 边界传递与释放的缓冲区句柄。
+//!
+//! 本 crate 对外暴露采用 `#[repr(C)]` 布局的 [`BufferHandle`] 及 C ABI 释放函数
+//! [`free_handle`]。典型调用路径是由 Rust 侧通过 [`Box::into_raw`] 交出句柄所有权，
+//! 由 C 侧持有，随后通过 [`free_handle`] 将所有权归还 Rust；释放后指针即失效，
+//! 调用方不得再访问或重复释放。
+
+/// 由 Rust 侧分配、可跨 FFI 边界传递的缓冲区句柄。
+///
+/// 该类型采用 `#[repr(C)]` 布局，字段对 C 侧可见。句柄本身由 Rust 分配，
+/// 其所有权转移给 C 侧后，必须通过 [`free_handle`] 归还。
+///
+/// `data` 指向的缓冲区所有权不随本句柄转移，[`free_handle`] 只释放句柄本身，
+/// 不会释放 `data` 指向的内存；该缓冲区需由分配方按约定单独管理。
 #[repr(C)]
 pub struct BufferHandle {
+    /// 缓冲区起始指针；是否可为空及有效性约定由分配方与调用方约定。
     pub data: *mut u8,
+    /// 缓冲区容量，单位为字节（即 `u8` 元素数）。
     pub cap: usize,
 }
 
+/// 释放由 [`Box::into_raw`] 交出的 [`BufferHandle`]，并将所有权归还 Rust。
+///
+/// 传入空指针时直接返回，不执行任何操作。非空指针在调用后即失效，
+/// 且本函数不会释放 `handle` 内 `data` 指向的缓冲区。
+///
+/// # Safety
+///
+/// 调用者必须满足以下全部前提：
+///
+/// - `handle` 要么为空指针，要么来自同一分配器上 [`Box::into_raw`] 返回的
+///   `*mut BufferHandle`，且对齐、指向仍有效的完整分配；
+/// - 该句柄的所有权在调用时已归还调用者，且此前从未释放；释放后不得再次解引用、
+///   访问该句柄或重复调用 [`free_handle`]，否则会触发 use-after-free 或重复释放；
+/// - 同一句柄不得被并发释放或重复释放。
+///
+/// 违反上述任一前提均属于未定义行为。
 pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
     if handle.is_null() {
         return;
     }
+    // SAFETY: 空指针已在上面提前返回；调用者按 `# Safety` 保证非空 `handle`
+    // 来自同一分配器的 `Box::into_raw` 且所有权唯一、尚未释放，因此
+    // `Box::from_raw` 可安全重建 `Box` 并在 drop 时恰好释放一次。
     unsafe {
         drop(Box::from_raw(handle));
     }
```

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，费用 `$0.00416`，耗时 `185.9 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-05-revise-ffi-ownership/original/attempt-2/src/lib.rs)（modified）

**Agent 最终回复：**

```text
结论：完成。

修改文件：`src/lib.rs`（仅补充中文模块说明、`BufferHandle` 及字段 rustdoc、`free_handle` 的 `# Safety` 与内部 `// SAFETY:` 注释，未改签名或行为）。

验证：在 `/workspace` 执行 `cargo doc` 与 `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`，均成功且无警告。

待确认：`data`/`cap` 的单位及缓冲区释放责任代码未定义，文档已明确交由跨边界约定。
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-05-revise-ffi-ownership/original/attempt-2/src/lib.rs)**

```diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,13 +1,59 @@
+//! FFI 句柄边界。
+//!
+//! 本 crate 定义跨 C ABI 传递的 [`BufferHandle`]，并提供归还句柄所有权的
+//! [`free_handle`]。句柄自身必须由 Rust 侧以 `Box<BufferHandle>` 分配后交给
+//! 边界对端；对端不能自行释放句柄，只能通过 [`free_handle`] 归还。
+//! `BufferHandle` 中的 `data` 指针不随句柄一起释放，其所有权和释放方式由边界
+//! 双方另行约定。
+//!
+//! [`free_handle`] 对空指针直接返回；非空句柄只能释放一次，释放后指针失效。
+
+/// 跨 C ABI 传递的缓冲区句柄。
+///
+/// `#[repr(C)]` 固定字段顺序和布局，使 C 侧可按对应结构体读写。句柄自身的内存
+/// 必须由 Rust 侧以 `Box<BufferHandle>` 分配，并最终交由 [`free_handle`] 释放。
+/// [`free_handle`] 不会释放 `data` 指向的缓冲区。
 #[repr(C)]
 pub struct BufferHandle {
+    /// 缓冲区指针。
+    ///
+    /// [`free_handle`] 不会读取、校验或释放该指针指向的内存；其长度、对齐、
+    /// 生命周期和释放责任由跨边界约定决定。
     pub data: *mut u8,
+    /// 与 `data` 配套的容量值；本 crate 不读取该字段。
+    ///
+    /// 其单位和含义由跨边界约定决定。
     pub cap: usize,
 }
 
+/// 释放由跨边界传入的 [`BufferHandle`] 句柄。
+///
+/// `handle` 为空时直接返回。对于非空句柄，本函数按 `BufferHandle` 的布局重建并
+/// 丢弃其 `Box`，释放句柄自身占用的内存；它不会释放 `handle.data` 指向的缓冲区。
+///
+/// # Safety
+///
+/// `handle` 为 null 时直接返回，不要求其他前提。非空时必须同时满足：
+///
+/// - `handle` 必须来自 Rust 全局分配器上的 `Box<BufferHandle>`，并经
+///   [`Box::into_raw`] 交出，布局和对齐与 `BufferHandle` 一致；不得传入栈地址、
+///   其他分配器的指针或仅手工构造的指针。
+/// - 调用前句柄的所有权必须已完全转移给本次调用；不得存在其他所有者、未结束的
+///   借用或对同一句柄的并发访问。
+/// - 该非空句柄此前不得被释放，且本次调用后不得再次传给本函数或任何释放入口。
+///   重复释放同一非空指针会造成 double free，属于未定义行为。
+/// - 调用返回后 `handle` 立即失效，不得再解引用、读取或写入。
+///
+/// 违反上述任一前提均可能导致内存损坏或未定义行为。
 pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
     if handle.is_null() {
+        // 空指针没有所有权可归还，按契约直接返回，避免对其重建 Box。
         return;
     }
+    // SAFETY: 非空分支依赖本函数 `# Safety` 中的调用者前提：`handle` 源自
+    // `Box::into_raw`、布局一致、所有权已转移、此前未释放且无其他借用或并发访问。
+    // 因此这里可以重建一次 Box 并立即丢弃；该操作只释放句柄自身的内存，不会访问
+    // `data` 指向的缓冲区。
     unsafe {
         drop(Box::from_raw(handle));
     }
```

### 冻结版本（`release`） · 试次 2（`通过`，费用 `$0.00288`，耗时 `70.6 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-05-revise-ffi-ownership/release/attempt-2/src/lib.rs)（modified）

**Agent 最终回复：**

```text
**结论**：完成

**修改或新增的文件**：
- `src/lib.rs`

**验证命令与结果**：
- `cwd=/workspace`，执行 `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`，结果 `Finished`，零警告，文档已生成。
- 未改动任何代码签名或行为（仅新增 `//!`、`///`、`# Safety` 与内部 `// SAFETY:`）。

**阻塞或待确认事项**：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-05-revise-ffi-ownership/release/attempt-2/src/lib.rs)**

```diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,13 +1,50 @@
+//! 跨 FFI 边界的缓冲区句柄定义与释放入口。
+//!
+//! 本 crate 以 [`BufferHandle`] 在 Rust 与 C 之间传递缓冲区句柄，并提供
+//! [`free_handle`] 作为句柄的唯一释放入口。句柄本体由 Rust 侧通过
+//! [`Box::into_raw`] 分配并移交裸指针，所有权随指针转移到调用方，调用方
+//! 须在不再使用后通过 [`free_handle`] 归还所有权。`BufferHandle::data`
+//! 指向的缓冲区不会随句柄释放，其生命周期由调用方自行管理。
+
+/// 跨 FFI 边界传递的缓冲区句柄。
+///
+/// 该类型以 `#[repr(C)]` 布局暴露给 C 侧。字段含义如下：
+///
+/// - `data`：指向缓冲区首字节的裸指针。
+/// - `cap`：缓冲区容量，单位为字节。
+///
+/// 句柄本体由 Rust 侧通过 [`Box::into_raw`] 分配并以裸指针移交，所有权随
+/// 指针转移；调用方应在使用完毕后将指针交还 [`free_handle`] 以释放句柄。
+/// `data` 指向的缓冲区不随句柄释放，须由调用方单独管理其生命周期。
 #[repr(C)]
 pub struct BufferHandle {
     pub data: *mut u8,
     pub cap: usize,
 }
 
+/// 释放由 [`Box::into_raw`] 交出所有权的 [`BufferHandle`] 句柄。
+///
+/// 传入空指针时直接返回，不做任何操作。释放后的句柄指针即失效，不得再
+/// 解引用或再次释放。本函数仅释放句柄本体的 `Box` 分配，不会释放
+/// `BufferHandle::data` 指向的缓冲区。
+///
+/// # Safety
+///
+/// 调用者必须保证：
+///
+/// - `handle` 要么为空，要么来自同一类型经 [`Box::into_raw`] 交出的非空指针；
+/// - 该指针的所有权尚未被其他路径释放，且此前未调用过 [`free_handle`]；
+/// - 调用返回后不再使用该指针，也不对其重复释放。
+///
+/// 违反上述前提（如传入非 [`Box::into_raw`] 产生的指针、重复释放或与其他
+/// 释放路径并发执行）将导致未定义行为，包括 double free 或悬垂指针。
 pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
     if handle.is_null() {
         return;
     }
+    // SAFETY: 空指针已在上方提前返回，故此处 `handle` 非空；调用者按
+    // `# Safety` 保证该非空指针来自同一类型的 `Box::into_raw` 且所有权尚未
+    // 释放，因此 `Box::from_raw` 重建的 `Box` 拥有唯一所有权，`drop` 仅释放一次。
     unsafe {
         drop(Box::from_raw(handle));
     }
```

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，费用 `$0.00433`，耗时 `68.9 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-05-revise-ffi-ownership/original/attempt-3/src/lib.rs)（modified）

**Agent 最终回复：**

```text
**结论**：完成

**修改文件**：`/workspace/src/lib.rs`
- 补充 crate 模块 `//!` 说明与句柄跨边界所有权约定
- 为 `BufferHandle` 及字段补充中文 rustdoc
- 为 `free_handle` 补充摘要、null 语义、`# Safety`（有效来源、重复释放 UB、线程同步）
- 在 `Box::from_raw` 前补充内部 `// SAFETY:` 依据

未改动任何签名、可见性或运行行为。

**验证**：
- `cwd`：`/workspace`
- `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps` → 成功，无警告
- `cargo doc --no-deps` → 成功，无 warning 输出

**阻塞/待确认**：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-05-revise-ffi-ownership/original/attempt-3/src/lib.rs)**

```diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,13 +1,42 @@
+//! C ABI 缓冲区句柄的跨边界所有权约定与释放入口。
+//!
+//! 本 crate 定义跨 FFI 传递的 [`BufferHandle`] 布局，以及回收句柄的 [`free_handle`]。
+//! `BufferHandle` 应由 Rust 侧以 `Box<BufferHandle>` 分配，经 [`Box::into_raw`] 交出独占
+//! 所有权后传递给 C 侧；C 侧只能持有该裸指针，不得自行构造、释放或重复释放。
+//! 句柄内的 `data` 缓冲区不在 [`free_handle`] 的回收范围内，其所有权与释放责任由跨边界双方约定。
+
+/// 跨 FFI 边界传递的缓冲区句柄，布局与 C 的对应结构兼容。
+///
+/// `data` 指向容量为 `cap` 字节的缓冲区。调用 [`free_handle`] 只回收该句柄结构本身，
+/// 不读取、不释放 `data` 指向的内存；`data` 的所有权、有效期及是否允许为 null 由分配方
+/// 与调用方约定。
 #[repr(C)]
 pub struct BufferHandle {
+    /// 缓冲区起始指针；是否可为 null、对齐要求以及调用期间是否必须有效由跨边界双方约定。
     pub data: *mut u8,
+    /// `data` 指向缓冲区的容量，单位为字节。
     pub cap: usize,
 }
 
+/// 回收由 [`Box::into_raw`] 交出的 [`BufferHandle`] 句柄。
+///
+/// 传入 null 时直接返回，不执行任何释放。非 null 时，本函数重新构造 `Box` 并丢弃，
+/// 仅释放句柄结构本身，不会释放 `data` 指向的缓冲区。
+///
+/// # Safety
+///
+/// - `handle` 必须为 null，或来自以 `Box<BufferHandle>` 分配并通过 [`Box::into_raw`] 得到的指针；
+///   不得来自其他分配器、栈上地址或手工构造的地址。
+/// - 同一非 null 的 `handle` 只能调用本函数一次。释放后该指针失效，再次传入、解引用或用于
+///   重建 `Box` 均属于未定义行为。
+/// - 调用本函数前，调用方不得已释放或移动 `handle` 背后的内存；若跨线程移交，调用线程与
+///   该指针此前的独占所有权之间必须已完成同步。
 pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
     if handle.is_null() {
         return;
     }
+    // SAFETY: 调用者按 `# Safety` 保证非 null 的 `handle` 来自 `Box::into_raw` 且只释放一次；
+    // 空指针已在上方提前返回，故此处只重建并立即丢弃一个有效的 `Box<BufferHandle>`。
     unsafe {
         drop(Box::from_raw(handle));
     }
```

### 冻结版本（`release`） · 试次 3（`通过`，费用 `$0.00301`，耗时 `67.2 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-05-revise-ffi-ownership/release/attempt-3/src/lib.rs)（modified）

**Agent 最终回复：**

```text
- **结论**：完成
- **修改的文件**：`src/lib.rs`（新增 crate 级 `//!` 模块导航；为 `BufferHandle` 及字段补中文 rustdoc，说明 `#[repr(C)]`、跨边界所有权与缓冲区归属；为 `free_handle` 补中文摘要、空指针语义与 `# Safety` 重复释放/所有权转移前提；在 `unsafe` 块紧邻补 `// SAFETY:`）。未改动任何签名或行为。
- **验证命令与结果**：`cwd=/workspace`，执行 `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`，结果 `Finished`，无警告。
- **阻塞或待确认事项**：`data` 所指向缓冲区的实际分配方（本 crate 未体现）建议在对外契约中进一步明确。
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-05-revise-ffi-ownership/release/attempt-3/src/lib.rs)**

```diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,13 +1,41 @@
+//! 跨 FFI 的缓冲区句柄与释放入口。
+//!
+//! 本 crate 定义通过 C ABI 传递的 [`BufferHandle`] 及回收句柄自身的 [`free_handle`]，
+//! 不负责 `BufferHandle` 内缓冲区指针所指内存的分配。典型路径为：调用方以
+//! [`Box::into_raw`] 交出 `BufferHandle`，跨越 FFI 边界使用后调用 [`free_handle`] 回收。
+
+/// 通过 C ABI 传递的缓冲区句柄。
+///
+/// 该结构采用 `#[repr(C)]` 布局，字段可被 C 侧直接读写。`data` 与 `cap` 描述一段由
+/// 调用方管理的内存，本 crate 不负责其分配或释放；句柄自身由调用方以
+/// [`Box::into_raw`] 交出，并由 [`free_handle`] 回收。
 #[repr(C)]
 pub struct BufferHandle {
+    /// 缓冲区起始指针；是否允许为空由调用双方约定。本 crate 的 [`free_handle`] 不读取该指针。
     pub data: *mut u8,
+    /// 缓冲区容量，以字节（`u8` 元素）为单位。
     pub cap: usize,
 }
 
+/// 释放由 [`Box::into_raw`] 交出的 [`BufferHandle`]。
+///
+/// 仅回收 `BufferHandle` 自身占用的内存，不会释放 `handle` 内 `data` 指向的缓冲区。
+/// 传入空指针时直接返回。
+///
+/// # Safety
+///
+/// 调用者必须保证：
+///
+/// - `handle` 要么为空，要么来自同一 `BufferHandle` 类型的 [`Box::into_raw`]，且分配器一致、对齐有效、所有权未被别名共享；
+/// - 所有权已唯一转移给本次调用：调用后不得再解引用 `handle`，也不得再次传给 [`free_handle`] 或经由其他路径重复释放，否则导致未定义行为；
+/// - `handle` 内 `data` 所指缓冲区不随本函数释放，其生命周期与回收由调用方另行保证。
 pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
     if handle.is_null() {
         return;
     }
+    // SAFETY: 空指针已在上方提前返回；调用者按 `# Safety` 保证此处 `handle` 来自
+    // 同一类型的 `Box::into_raw`、分配器一致且所有权已唯一转移给本次调用，
+    // 因此重建 `Box` 并立即 drop 不会造成别名或重复释放。
     unsafe {
         drop(Box::from_raw(handle));
     }
```
