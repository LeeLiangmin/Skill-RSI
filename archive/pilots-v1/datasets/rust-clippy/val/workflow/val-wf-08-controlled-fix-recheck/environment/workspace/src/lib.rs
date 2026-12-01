#[derive(PartialEq, Eq, Ord)]
pub struct OrderKey(pub u64);
impl PartialOrd for OrderKey {
    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {
        Some(self.0.cmp(&other.0))
    }
}

pub fn check_limit(v: i32) -> bool {
    if {
        let n = v + 5;
        n > 10
    } {
        true
    } else {
        false
    }
}
