# AGENTS.md

## 项目

为 rustbot 的 `engineer-pack` 和 `expert-pack` 建立 skill 评测与改进流程。目录与范围见 `README.md`。

## 已确定的意图

- 新版本的能力不低于原版，最好超过原版。
- 改进手段不限于删减，允许重写。
- 新版本不得比原版长。
- 流程自动生成候选并评测，由人工决定是否采用。

## 约定

- `SkillEvaluator/` 和 `rustbot/` 是上游克隆，不在其中修改文件。需要产出新版 skill 时，写到本仓库的独立目录。
- 文档使用简体中文，遵循 `tech-doc-style`。每项信息只在一处说明，其他文档按主题名称引用。
- 讨论与执行分开。用户做出决定后，立即写入对应文档。
- 版本、命令行、耗时等事实先实测再写，无法核实的标明未测。
- 工作区根目录是 git 仓库，但不推送，除非用户要求。删除用户的文件前先列清单并等待确认。

## 环境

- 操作系统：Windows 11。SkillEvaluator 的 local 沙箱不支持原生 Windows，统一使用专用 WSL 2 发行版 `RustPilot` 内的 Docker 引擎运行（不动原有 Ubuntu 发行版）。
- `RustPilot` 已实测就绪（2026-11-27）：Docker `29.1.3`、Docker Compose `2.40.3`、`/srv/pilot/venv` 已安装 `SkillEvaluator 0.9.0` 与 `Harbor 0.25.0`、工具镜像 `pilot/rust-test-tools:0.3`（预装 `opencode 1.19.5`）已构建核验；宿主机配置了 `uid=1000` 的 `pilot` 用户（`docker` 组）以对齐容器内 `USER pilot` 权限。
- DeepSeek API 凭据约定存放在 `RustPilot` 内部 `/root/.pilot-secrets/deepseek.env`（权限 `600`，不入库、不进镜像、不输出密钥值）。本机 Windows 已安装 `claude` 和 `opencode`，未安装 `codex`。
