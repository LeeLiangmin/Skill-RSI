#[test]
fn test_put_get_ok() {
    assert_eq!(kv_store::format_kv("a", "1"), "a=1");
}
