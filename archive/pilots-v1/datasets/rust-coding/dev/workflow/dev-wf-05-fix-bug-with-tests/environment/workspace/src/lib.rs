/// Returns a contiguous slice window starting at `start` with up to `len` items.
pub fn slice_window(items: &[i32], start: usize, len: usize) -> &[i32] {
    items.get(start..start + len).unwrap()
}
