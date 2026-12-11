use std::sync::{Arc, Mutex};

#[derive(Clone)]
pub struct CounterHandle {
    value: Arc<Mutex<u64>>,
}

impl CounterHandle {
    pub fn spawn() -> Self {
        Self { value: Arc::new(Mutex::new(0)) }
    }

    pub fn increment(&self) {
        let mut guard = self.value.lock().expect("counter lock");
        *guard += 1;
    }

    pub fn value(&self) -> u64 {
        *self.value.lock().expect("counter lock")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn counts() {
        let handle = CounterHandle::spawn();
        handle.increment();
        assert_eq!(handle.value(), 1);
    }
}
