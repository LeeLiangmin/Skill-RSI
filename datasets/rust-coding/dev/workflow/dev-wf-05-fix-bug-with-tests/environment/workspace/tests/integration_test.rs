use window_lib::slice_window;

#[test]
fn test_normal_window() {
    assert_eq!(slice_window(&[10, 20, 30, 40], 1, 2), &[20, 30]);
}
