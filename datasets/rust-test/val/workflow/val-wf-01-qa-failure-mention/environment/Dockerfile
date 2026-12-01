FROM pilot/rust-test-tools:0.3

USER root
COPY workspace/ /workspace/
RUN mkdir -p /opt/pilot-skills/rust-test \
 && cp -r /opt/rustbot/engineer-pack/rust-test/* /opt/pilot-skills/rust-test/ \
 && chown -R pilot:pilot /workspace \
 && chown -R root:root /opt/pilot-skills \
 && chmod -R a+rX,go-w /opt/pilot-skills

USER pilot
WORKDIR /workspace
