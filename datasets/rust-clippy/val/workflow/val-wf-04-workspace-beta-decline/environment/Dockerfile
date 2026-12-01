FROM pilot/rust-pilot-tools:0.4

USER root
COPY workspace/ /workspace/
RUN mkdir -p /opt/pilot-skills/rust-clippy \
 && cp -r /opt/rustbot/engineer-pack/rust-clippy/* /opt/pilot-skills/rust-clippy/ \
 && chown -R pilot:pilot /workspace \
 && chown -R root:root /opt/pilot-skills \
 && chmod -R a+rX,go-w /opt/pilot-skills

USER pilot
WORKDIR /workspace
