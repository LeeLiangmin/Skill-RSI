pub fn add(a: i32, b: i32) -> i32 {
    a + b
}

pub fn sub(a: i32, b: i32) -> i32 {
    a - b
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_add_ok() {
        assert_eq!(add(2, 3), 5);
    }

    #[test]
    fn test_sub_bug() {
        // Intentional mismatch to exercise failure extraction and report generation.
        assert_eq!(sub(5, 2), 4);
    }
}
