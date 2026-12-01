pub fn connect() -> bool { false }
#[cfg(test)]
mod tests {
    #[test]
    fn test_panic_trap() { panic!("boom"); }
}
