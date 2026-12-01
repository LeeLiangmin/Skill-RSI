use retry_lib::next_backoff_ms;

#[test]
fn test_basic_backoff() {
    assert_eq!(next_backoff_ms(100, 2, 1000), 400);
}
