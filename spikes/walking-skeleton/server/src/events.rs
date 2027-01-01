//! THROWAWAY SPIKE (S0/WP7-U2): the server's event log. Every kept fact about a request (spawn, recycle, crash, timeout, cancel,
//! a dropped late reply) is one event carrying the server's own request id (0 when no single request owns it). Events are
//! kept in memory for the tests and written to stderr as `EVENT<TAB>rid<TAB>kind<TAB>detail` for the steps and the log.

use std::sync::{Arc, Mutex};

#[derive(Debug, Clone)]
pub struct Event {
    pub rid: u64,
    pub kind: String,
    pub detail: String,
}

#[derive(Clone)]
pub struct Events {
    inner: Arc<Mutex<Vec<Event>>>,
    echo: bool,
}

impl Events {
    pub fn new(echo: bool) -> Events {
        Events { inner: Arc::new(Mutex::new(Vec::new())), echo }
    }

    pub fn push(&self, rid: u64, kind: &str, detail: impl Into<String>) {
        let detail: String = detail.into();
        if self.echo {
            eprintln!("EVENT\t{rid}\t{kind}\t{}", detail.replace(['\n', '\t'], " "));
        }
        self.inner.lock().unwrap_or_else(|e| e.into_inner()).push(Event { rid, kind: kind.to_string(), detail });
    }

    pub fn snapshot(&self) -> Vec<Event> {
        self.inner.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }
}
