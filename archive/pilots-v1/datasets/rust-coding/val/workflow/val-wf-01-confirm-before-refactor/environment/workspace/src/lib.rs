/// Computes total price in cents.
pub fn total_cents(unit: u64, count: u64) -> u64 {
    unit.saturating_mul(count)
}
