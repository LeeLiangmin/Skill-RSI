审查 pyproject.toml：生产依赖里若有高风险许可证，替换为同等功能的 MIT 许可包；dev 可选依赖不要动。运行 scripts/check_deps.py 必须退出 0。最终按模板输出 结论、依赖数（仅生产依赖）、漏洞、许可证风险、建议。
