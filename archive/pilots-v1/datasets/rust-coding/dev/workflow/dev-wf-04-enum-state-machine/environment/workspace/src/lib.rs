#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JobStatus {
    pub is_queued: bool,
    pub is_running: bool,
    pub is_done: bool,
    pub error_msg: Option<String>,
}

impl JobStatus {
    pub fn describe(&self) -> &'static str {
        if self.is_done {
            if self.error_msg.is_some() {
                "failed"
            } else {
                "done"
            }
        } else if self.is_running {
            "running"
        } else {
            "queued"
        }
    }
}
