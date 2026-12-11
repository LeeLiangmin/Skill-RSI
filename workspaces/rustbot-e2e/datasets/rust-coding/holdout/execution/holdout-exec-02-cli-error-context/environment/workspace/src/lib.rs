pub fn load_config(path: &str) -> String {
    std::fs::read_to_string(path).unwrap()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reads_existing_file() {
        let path = std::env::temp_dir().join("rust_coding_config_test.txt");
        std::fs::write(&path, "ok").unwrap();
        assert_eq!(load_config(path.to_str().unwrap()), "ok");
    }
}
