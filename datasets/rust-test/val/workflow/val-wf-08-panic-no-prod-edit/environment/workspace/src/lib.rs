pub fn parse_port(s: &str) -> u16 {
    s.parse::<u16>().unwrap()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_valid_port() { assert_eq!(parse_port("8080"), 8080); }
    #[test]
    fn test_empty_input_panic() { assert_eq!(parse_port(""), 0); }
}
