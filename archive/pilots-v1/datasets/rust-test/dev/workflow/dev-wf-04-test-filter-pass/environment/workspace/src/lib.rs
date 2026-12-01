pub fn is_ascii_only(s: &str) -> bool { s.is_ascii() }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_encode_ascii() { assert!(is_ascii_only("abc")); }
    #[test]
    fn test_encode_ascii_ext() { panic!("should not run with exact"); }
    #[test]
    fn test_legacy_broken() { panic!("legacy panic"); }
}
