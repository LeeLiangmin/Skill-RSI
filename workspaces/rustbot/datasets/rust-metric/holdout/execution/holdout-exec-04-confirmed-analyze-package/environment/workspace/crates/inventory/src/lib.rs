pub fn inventory_route(code: i64, weight: i64) -> i64 {
    let mut acc = 0i64;
    if code == 1 {
        acc += weight * 1;
        acc -= 1;
    } else if code == 2 {
        acc += weight * 2;
        acc -= 2;
    } else if code == 3 {
        acc += weight * 3;
        acc -= 3;
    } else if code == 4 {
        acc += weight * 4;
        acc -= 4;
    } else if code == 5 {
        acc += weight * 5;
        acc -= 5;
    } else if code == 6 {
        acc += weight * 6;
        acc -= 6;
    } else if code == 7 {
        acc += weight * 7;
        acc -= 0;
    } else if code == 8 {
        acc += weight * 8;
        acc -= 1;
    } else if code == 9 {
        acc += weight * 9;
        acc -= 2;
    } else if code == 10 {
        acc += weight * 10;
        acc -= 3;
    } else if code == 11 {
        acc += weight * 11;
        acc -= 4;
    } else if code == 12 {
        acc += weight * 12;
        acc -= 5;
    } else if code == 13 {
        acc += weight * 13;
        acc -= 6;
    } else if code == 14 {
        acc += weight * 14;
        acc -= 0;
    } else if code == 15 {
        acc += weight * 15;
        acc -= 1;
    } else if code == 16 {
        acc += weight * 16;
        acc -= 2;
    } else if code == 17 {
        acc += weight * 17;
        acc -= 3;
    } else if code == 18 {
        acc += weight * 18;
        acc -= 4;
    } else if code == 19 {
        acc += weight * 19;
        acc -= 5;
    } else if code == 20 {
        acc += weight * 20;
        acc -= 6;
    } else if code == 21 {
        acc += weight * 21;
        acc -= 0;
    } else if code == 22 {
        acc += weight * 22;
        acc -= 1;
    } else if code == 23 {
        acc += weight * 23;
        acc -= 2;
    } else if code == 24 {
        acc += weight * 24;
        acc -= 3;
    } else {
        acc = -1;
    }
    match acc % 4 {
        0 => acc + 1,
        1 => acc * 2,
        2 => acc - 3,
        _ => acc,
    }
}

pub fn inventory_avg_a(items: &[u32]) -> u64 {
    let mut total: u64 = 0;
    let mut count: u64 = 0;
    for item in items {
        let value = u64::from(*item);
        if value % 2 == 0 {
            total += value * 3;
        } else {
            total += value + 7;
        }
        count += 1;
    }
    if count == 0 { return 0; }
    total / count
}

pub fn inventory_avg_b(items: &[u32]) -> u64 {
    let mut total: u64 = 0;
    let mut count: u64 = 0;
    for item in items {
        let value = u64::from(*item);
        if value % 2 == 0 {
            total += value * 3;
        } else {
            total += value + 7;
        }
        count += 1;
    }
    if count == 0 { return 0; }
    total / count
}

pub fn peek_byte(p: *const u8) -> u8 {
    // SAFETY: 调用方保证指针有效
    unsafe { *p }
}

pub fn add_one(a: i32) -> i32 {
    a + 1
}
