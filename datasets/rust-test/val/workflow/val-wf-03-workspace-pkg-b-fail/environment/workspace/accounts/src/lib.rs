pub fn valid_id(id: u64) -> bool { id > 0 }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_account_id_ok() { assert!(valid_id(7)); }
}
