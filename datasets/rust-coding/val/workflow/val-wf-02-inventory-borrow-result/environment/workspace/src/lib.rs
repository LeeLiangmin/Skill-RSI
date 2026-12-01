#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SkuOrder {
    pub sku: String,
    pub quantity: u32,
}

pub fn parse_sku_order(line: String) -> SkuOrder {
    let mut parts = line.split('=');
    let sku = parts.next().unwrap().to_string();
    let quantity = parts.next().unwrap().parse::<u32>().unwrap();
    SkuOrder { sku, quantity }
}
