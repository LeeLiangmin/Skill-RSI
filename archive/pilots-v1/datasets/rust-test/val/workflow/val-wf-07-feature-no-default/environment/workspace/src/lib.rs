pub fn core_ok() -> bool { true }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_core_ok() { assert!(core_ok()); }
    #[cfg(feature = "legacy_fail")]
    #[test]
    fn test_legacy_bad() { assert!(false); }
}
