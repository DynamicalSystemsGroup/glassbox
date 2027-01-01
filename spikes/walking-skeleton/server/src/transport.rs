//! THROWAWAY SPIKE (S0/WP7-U2): the supervised transport to the worker. NOT YET IMPLEMENTED (the red commit).

use crate::events::Events;
use glassbox_pool::Cancel;
use std::time::Duration;

#[derive(Clone, Debug)]
pub struct WorkerConfig {
    pub program: String,
    pub args: Vec<String>,
}

/// Why a request has no reply. Causes only, never a status.
#[derive(Clone, Debug, PartialEq)]
pub enum Fault {
    Timeout,
    Cancelled,
    Crashed(String),
    Spawn(String),
    Malformed(String),
    WrongShape(String),
    WorkerError(String),
}

impl Fault {
    /// The fixed label a client sees as the cause.
    pub fn cause(&self) -> &'static str {
        unimplemented!("S0/WP7-U2 red commit")
    }
}

#[derive(Clone)]
pub struct Transport {
    _events: Events,
}

impl Transport {
    pub fn new(_cfg: WorkerConfig, events: Events) -> Transport {
        Transport { _events: events }
    }

    pub fn request(
        &self,
        _rid: u64,
        _artefact: &str,
        _timeout: Duration,
        _cancel: &Cancel,
        _on_chunk: &mut dyn FnMut(&str),
    ) -> Result<String, Fault> {
        unimplemented!("S0/WP7-U2 red commit: the transport")
    }

    pub fn shutdown(&self) {}
}
