use std::io::Write;

/// Writes audit header into any writer.
pub fn write_header(out: &mut dyn Write, label: &str) {
    let _ = writeln!(out, "HEADER:{label}");
}
