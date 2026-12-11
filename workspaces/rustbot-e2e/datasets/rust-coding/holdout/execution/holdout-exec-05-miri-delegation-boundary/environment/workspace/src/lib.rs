static mut COUNTER: u32 = 0;

/// Returns a snapshot of the global counter.
pub fn snapshot() -> &'static u32 {
    unsafe { &COUNTER }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reads_counter() {
        assert_eq!(*snapshot(), 0);
    }
}
