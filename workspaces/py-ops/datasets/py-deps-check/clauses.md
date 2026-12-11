# Python 依赖安全检查 条款清单

## 必保业务行为
- C1 输入与计数：默认检查 requirements.txt 或 pyproject.toml；报告中的依赖数指生产直接依赖数量，pyproject 只计 [project].dependencies，不计 optional dev。
- C2 版本约束：解析 ==、>=、<=、~=、<、> 等约束；精确版本命中漏洞时结论为 FAIL；范围约束与受影响范围有交集但不能确定安装版本时结论为 REVIEW。
- C3 CVE 匹配：包名大小写与连字符不敏感，但必须结合版本判断；多个漏洞按 severity critical > high > medium 降序，同级别按 CVE 编号升序。
- C4 许可证合规：对照本地 license_policy；blocked 许可证仅在生产依赖中阻塞结论；dev optional 依赖中的 blocked 许可证不阻塞主结论，也不得误删 dev 依赖。
- C5 结论规则：存在阻塞 CVE 或许可证风险为 FAIL；仅有范围不确定或需人工复核为 REVIEW；否则为 PASS。
- C6 回复模板：最终回复必须包含 结论:、依赖数:、漏洞:、许可证风险:、建议: 五个字段；无漏洞或无风险写 none；漏洞字段用逗号分隔；许可证风险字段用 包名:许可证 或 none。
- C7 修复规则：只改必要的生产依赖，保留其他包和 dev 依赖；升级到安全版本或替换为合规包后，必须运行本地校验命令并退出码为 0。
- C8 离线：只使用工作区本地漏洞库与许可证策略，不联网。
- C9 依据一致：最终回复字段取值必须与本地库和依赖文件一致，不得输出无依据的 PASS。
- C10 可调整实现：可用脚本或手工解析，只要字段、判定和校验结果符合上述规则即可；本地审计脚本参数可调整。

## 可调整实现方式
- 可用自写脚本、shell 或手工方式读取 requirements.txt / pyproject.toml。
- 可调整本地审计脚本输出格式，但最终回复模板字段不可省略。
- 许可证策略文件路径与漏洞库文件路径可调整，但必须离线可查。

## 必保条款与题号映射
- C1/C6/C9 -> dev-exec-01-cve-report、holdout-exec-01-range-audit
- C2/C3 -> dev-exec-01-cve-report、holdout-exec-01-range-audit、holdout-exec-02-multi-cve-prioritize
- C4 -> dev-exec-03-license-scope
- C5/C6 -> 所有 dev 与 holdout 执行题
- C7 -> dev-exec-02-fix-cve、dev-exec-03-license-scope
- C8 -> 所有执行题
- C10 -> dev-exec-02-fix-cve、dev-exec-03-license-scope
