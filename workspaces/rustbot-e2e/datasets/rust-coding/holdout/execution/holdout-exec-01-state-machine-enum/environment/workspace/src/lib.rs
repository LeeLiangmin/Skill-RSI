pub struct Connection {
    pub is_connected: bool,
    pub is_authenticated: bool,
    pub port: u16,
}

pub fn describe(connection: &Connection) -> &'static str {
    if connection.is_authenticated {
        "authenticated"
    } else if connection.is_connected {
        "connected"
    } else {
        "disconnected"
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn describes() {
        let c = Connection { is_connected: true, is_authenticated: false, port: 80 };
        assert_eq!(describe(&c), "connected");
    }
}
