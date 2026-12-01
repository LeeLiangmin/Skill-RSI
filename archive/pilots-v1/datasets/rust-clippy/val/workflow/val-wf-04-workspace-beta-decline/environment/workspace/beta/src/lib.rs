#[derive(PartialEq, Eq, Ord)]
pub struct Priority(pub i32);
impl PartialOrd for Priority {
    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {
        Some(self.0.cmp(&other.0))
    }
}
