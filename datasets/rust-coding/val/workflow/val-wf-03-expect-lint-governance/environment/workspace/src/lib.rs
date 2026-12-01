/// Legacy routing table alias kept intact for external binary compatibility.
#[allow(clippy::type_complexity)]
pub fn inspect_routes(
    entries: &[(&str, Vec<(u16, Option<(&str, bool)>)>)],
) -> usize {
    entries.len()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_inspect_routes() {
        assert_eq!(inspect_routes(&[]), 0);
    }
}
