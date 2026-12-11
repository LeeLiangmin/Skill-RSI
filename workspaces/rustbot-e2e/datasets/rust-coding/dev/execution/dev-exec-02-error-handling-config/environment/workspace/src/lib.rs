pub fn parse_port(input: &str) -> u16 {
    input.trim().parse().unwrap()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn parses() { assert_eq!(parse_port("80"), 80); }
}
