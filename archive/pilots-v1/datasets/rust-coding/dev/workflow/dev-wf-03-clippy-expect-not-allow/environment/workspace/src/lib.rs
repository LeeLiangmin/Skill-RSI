/// Formats a fixed legacy audit line.
///
/// External FFI callers depend on all eight positional arguments remaining separate.
#[allow(clippy::too_many_arguments)]
pub fn build_summary_line(
    service: &str,
    env: &str,
    region: &str,
    node: &str,
    status: &str,
    code: u16,
    latency_ms: u64,
    note: &str,
) -> String {
    format!("{service}|{env}|{region}|{node}|{status}|{code}|{latency_ms}|{note}")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_summary_line() {
        let s = build_summary_line("api", "prod", "cn", "n1", "ok", 200, 12, "none");
        assert_eq!(s, "api|prod|cn|n1|ok|200|12|none");
    }
}
