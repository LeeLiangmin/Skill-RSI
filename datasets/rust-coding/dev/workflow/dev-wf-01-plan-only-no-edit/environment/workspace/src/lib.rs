/// Parses a port number.
pub fn parse_port(raw: &str) -> u16 {
    raw.parse::<u16>().unwrap_or(8080)
}
