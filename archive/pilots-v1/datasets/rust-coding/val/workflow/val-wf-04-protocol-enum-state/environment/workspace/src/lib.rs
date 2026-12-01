#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SessionFlags {
    pub is_handshaking: bool,
    pub is_established: bool,
    pub is_closed: bool,
    pub close_reason: Option<String>,
}

impl SessionFlags {
    pub fn label(&self) -> &'static str {
        if self.is_closed {
            "closed"
        } else if self.is_established {
            "established"
        } else {
            "handshaking"
        }
    }
}
