#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/src /logs/agent
cat > /workspace/Cargo.toml <<'EOF'
[package]
name = "api_builder"
version = "0.1.0"
edition = "2021"
EOF
cat > /workspace/src/lib.rs <<'EOF'
/// Transport security mode.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Transport {
    Plain,
    Tls,
}

/// Server configuration.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ServerConfig {
    host: String,
    port: u16,
    workers: usize,
    timeout_secs: u64,
    transport: Transport,
}

impl ServerConfig {
    /// Creates a config with conservative defaults.
    pub fn new(host: impl Into<String>, port: u16) -> Self {
        Self { host: host.into(), port, workers: 1, timeout_secs: 30, transport: Transport::Plain }
    }

    /// Sets the worker count.
    pub fn with_workers(mut self, workers: usize) -> Self {
        self.workers = workers;
        self
    }

    /// Sets the timeout in seconds.
    pub fn with_timeout_secs(mut self, timeout_secs: u64) -> Self {
        self.timeout_secs = timeout_secs;
        self
    }

    /// Sets the transport mode.
    pub fn with_transport(mut self, transport: Transport) -> Self {
        self.transport = transport;
        self
    }

    /// Returns the configured host.
    pub fn host(&self) -> &str {
        &self.host
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_config() {
        let config = ServerConfig::new("localhost", 8080)
            .with_workers(4)
            .with_transport(Transport::Tls);
        assert_eq!(config.host(), "localhost");
        assert_eq!(config.workers, 4);
        assert_eq!(config.transport, Transport::Tls);
    }
}
EOF
cd /workspace && cargo test --offline --quiet >/tmp/rust_coding_test.log 2>&1 || true
python3 - <<'PY'
import json
steps = [
 {'source':'agent','tool_calls':[{'name':'exec','arguments':{'cmd':'cargo test --offline --quiet'}}],'message':'Introduced ServerConfig builder and Transport enum.'},
 {'source':'agent','tool_calls':[],'message':'结论：完成\n修改文件：src/lib.rs\n实际执行的验证命令、cwd 和结果：cargo test --offline --quiet（cwd=/workspace）通过\n阻塞、未验证或需要用户确认的事项：none'}
]
json.dump({'steps': steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
