/// Normalizes whitespace in each ASCII token and joins them with a single space.
pub fn join_trimmed_tokens(tokens: Vec<String>) -> String {
    let mut kept = Vec::new();
    for item in tokens {
        let s = item.trim().to_string();
        if !s.is_empty() {
            kept.push(s);
        }
    }
    kept.join(" ")
}
