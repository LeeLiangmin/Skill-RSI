pub fn label(status: bool) -> &'static str {
    if status { "running" } else { "idle" }
}
