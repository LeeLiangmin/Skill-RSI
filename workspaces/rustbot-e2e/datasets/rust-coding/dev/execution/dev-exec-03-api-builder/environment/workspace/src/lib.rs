pub fn create_server(host: String, port: u16, workers: usize, timeout_secs: u64, tls: bool) -> String {
    let transport = if tls { "tls" } else { "plain" };
    format!("{host}:{port} workers={workers} timeout={timeout_secs} transport={transport}")
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn creates() { assert!(create_server("h".to_string(), 1, 2, 3, true).contains("tls")); }
}
