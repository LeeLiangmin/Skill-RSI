# Diagnosis-Guided Revision (`v1-rc4`)

- 技能：`rust-cicd` (`prune`)
- 诊断结论：三处退化：确认触发词未锁定为“开始门禁”；未要求以 doctor/tools check 证据判断工具缺失；未要求修复时臆造 diff 及报告字段。另有答疑重复读取 help、--version 的低效探测。
- 改动摘要：锁定“开始门禁”为唯一确认词并补全计划退出码语义；补充工具缺失须有证据、未要求修复不得臆造字段与补丁；收敛 help 探测。
- 修改文件：SKILL.md（模式：patch）
- 字符数：`15579` → `15776`（原版 `19447`）
