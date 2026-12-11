pub fn format_keys(prefix: &str, ids: &[u64]) -> String {
    ids.iter().map(|id| format!("{prefix}:{id}")).collect::<Vec<_>>().join(",")
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn formats() { assert_eq!(format_keys("row", &[1, 2]), "row:1,row:2"); }
}
