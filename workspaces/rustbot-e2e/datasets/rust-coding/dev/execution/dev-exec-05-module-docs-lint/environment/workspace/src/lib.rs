#[allow(clippy::needless_return)]
pub fn double(value: i32) -> i32 {
    return value * 2;
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn doubles() { assert_eq!(double(2), 4); }
}
