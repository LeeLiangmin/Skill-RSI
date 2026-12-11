pub fn add_one(a: i32) -> i32 {
    a + 1
}

pub fn clamp_score(v: i32) -> i32 {
    v.clamp(0, 100)
}

pub fn label(ok: bool) -> &'static str {
    if ok { "ok" } else { "fail" }
}
