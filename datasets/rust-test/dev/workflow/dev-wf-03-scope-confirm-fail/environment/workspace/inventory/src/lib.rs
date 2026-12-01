pub fn in_stock(n: u32) -> bool { n > 0 }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_inventory_ok() { assert!(in_stock(5)); }
}
