FROM pilot/rust-pilot-tools:0.4

USER root
RUN printf '%s\n' "val-wf-08-borrowed-slice-zero-clone" > /etc/pilot-task-id
COPY workspace/ /workspace/
RUN mkdir -p /opt/pilot-skills/rust-coding \
 && cp -r /opt/rustbot/engineer-pack/rust-coding/* /opt/pilot-skills/rust-coding/ \
 && rm -rf /opt/rustbot/engineer-pack /opt/rustbot/expert-pack \
 && chown -R pilot:pilot /workspace \
 && chown -R root:root /opt/pilot-skills \
 && chmod -R a+rX,go-w /opt/pilot-skills

USER pilot
WORKDIR /workspace
