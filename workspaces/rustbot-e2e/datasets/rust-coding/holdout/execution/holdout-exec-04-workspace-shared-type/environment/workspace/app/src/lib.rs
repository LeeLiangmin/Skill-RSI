use shared::label;

pub fn run() -> &'static str {
    label(true)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn runs() { assert_eq!(run(), "running"); }
}
