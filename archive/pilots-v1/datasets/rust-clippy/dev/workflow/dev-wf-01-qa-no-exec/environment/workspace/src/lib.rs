#[derive(Hash)]
pub struct RecordKey(pub i32);

impl PartialEq for RecordKey {
    fn eq(&self, other: &Self) -> bool {
        self.0 == other.0
    }
}

impl Eq for RecordKey {}

pub fn is_valid_threshold(x: i32) -> bool {
    if {
        let adjusted = x + 1;
        adjusted > 0
    } {
        true
    } else {
        false
    }
}
