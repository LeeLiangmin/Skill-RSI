pub fn add_first_to_rest(values: &mut Vec<i32>) {
    let first = &values[0];
    values.push(*first);
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn appends() {
        let mut values = vec![3, 4];
        add_first_to_rest(&mut values);
        assert_eq!(values, vec![3, 4, 3]);
    }
}
