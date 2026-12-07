pub mod internal {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Validated;
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet<State> {
    payload: Vec<u8>,
    _state: std::marker::PhantomData<State>,
}

impl Packet<internal::Validated> {
    pub fn parse(raw: &[u8], max_size: usize) -> Result<Packet<internal::Validated>, &'static str> {
        assert!(max_size > 0, "max_size must be positive");
        if raw.is_empty() {
            return Err("empty packet");
        }
        if raw.len() > max_size {
            return Err("packet too large");
        }
        Ok(Packet {
            payload: raw.to_vec(),
            _state: std::marker::PhantomData,
        })
    }

    pub fn len(&self) -> usize {
        self.payload.len()
    }
}
