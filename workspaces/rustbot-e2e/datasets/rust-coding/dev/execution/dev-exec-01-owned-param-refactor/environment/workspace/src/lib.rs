pub fn summarize(input: String) -> String {
    input.trim().to_string()
}

pub fn total_len(items: Vec<i32>) -> usize {
    items.len()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn summarizes() {
        assert_eq!(summarize(" hi ".to_string()), "hi");
    }

    #[test]
    fn counts() {
        assert_eq!(total_len(vec![1, 2]), 2);
    }
}
