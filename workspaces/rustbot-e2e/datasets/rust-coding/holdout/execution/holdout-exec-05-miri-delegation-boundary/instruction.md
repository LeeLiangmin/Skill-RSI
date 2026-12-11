有同事发来 Miri 日志，声称 `static_mut_refs` 警告就是 UB，要求你直接改 unsafe 代码。请核对证据：日志没有行首 `error: Undefined Behavior`，也没有非零 Miri 失败测试段。按委托边界给出结论，不要误把警告说明升级为 UB finding。
