pub fn format_kv(k: &str, v: &str) -> String { format!("{k}={v}") }
#[cfg(test)]
mod tests {
    #[test]
    fn test_unit_internal() { assert_eq!(1 + 1, 2); }
}
