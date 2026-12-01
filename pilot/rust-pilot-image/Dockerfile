# 多 skill 通用试点工具镜像：基于 pilot/rust-test-tools:0.3 补齐只读的全量 19 个 rustbot skill
# （engineer-pack 14 个 + expert-pack 5 个），支持 rust-diagnostics MCP 相对路径解析各 skill 报告脚本及 19-skill 真实触发竞争。
FROM pilot/rust-test-tools:0.3

USER root
COPY engineer-pack/ /opt/rustbot/engineer-pack/
COPY expert-pack/ /opt/rustbot/expert-pack/
RUN chown -R root:root /opt/rustbot/engineer-pack /opt/rustbot/expert-pack \
 && chmod -R a+rX,go-w /opt/rustbot/engineer-pack /opt/rustbot/expert-pack

USER pilot
WORKDIR /home/pilot
