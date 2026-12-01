/// Formats a tag.
/// ```
/// assert_eq!(fmt_util::tag("v1"), "[v1]");
/// ```
pub fn tag(s: &str) -> String { format!("[{s}]") }
#[cfg(test)]
mod tests {
    #[test]
    fn test_unit_only() { assert_eq!(2 * 2, 4); }
}
