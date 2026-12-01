#[derive(Hash)]
pub struct ItemId(pub u32);
impl PartialEq for ItemId {
    fn eq(&self, other: &Self) -> bool { self.0 == other.0 }
}
impl Eq for ItemId {}
