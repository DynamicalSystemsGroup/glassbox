//! THROWAWAY SPIKE (S0/WP7-U3): the keyed REPL pool. Stub for the red commit: every call fails as not implemented.

use std::path::PathBuf;
use std::sync::atomic::AtomicBool;
use std::sync::Arc;
use std::time::Duration;

#[derive(Clone, Debug)]
pub struct Config {
    pub program: String,
    pub args: Vec<String>,
    pub cwd: Option<PathBuf>,
    pub max_uses: u32,
    pub startup_timeout: Duration,
}

impl Config {
    pub fn lean_repl(cwd: impl Into<PathBuf>, max_uses: u32) -> Config {
        Config {
            program: "lake".into(),
            args: vec!["env".into(), "/opt/repl/.lake/build/bin/repl".into()],
            cwd: Some(cwd.into()),
            max_uses,
            startup_timeout: Duration::from_secs(300),
        }
    }
}

#[derive(Debug)]
pub enum PoolError {
    NotImplemented,
    Timeout,
    Cancelled,
    Crashed(String),
    Spawn(String),
}

#[derive(Clone, Default)]
pub struct Cancel(pub Arc<AtomicBool>);

impl Cancel {
    pub fn new() -> Cancel {
        Cancel::default()
    }
    pub fn cancel(&self) {}
}

#[derive(Debug)]
pub struct Reply {
    pub id: u64,
    pub text: String,
}

#[derive(Debug, Clone)]
pub struct Event {
    pub call: u64,
    pub kind: &'static str,
    pub detail: String,
}

pub struct Pool {
    events: Vec<Event>,
}

impl Pool {
    pub fn new(_cfg: Config) -> Pool {
        Pool { events: Vec::new() }
    }
    pub fn call(&mut self, _key: &str, _cmd: &str, _timeout: Duration) -> Result<Reply, PoolError> {
        Err(PoolError::NotImplemented)
    }
    pub fn call_with(
        &mut self,
        _key: &str,
        _cmd: &str,
        _timeout: Duration,
        _cancel: &Cancel,
        _on_line: &mut dyn FnMut(&str),
    ) -> Result<Reply, PoolError> {
        Err(PoolError::NotImplemented)
    }
    pub fn pid(&self, _key: &str) -> Option<u32> {
        None
    }
    pub fn uses(&self, _key: &str) -> Option<u32> {
        None
    }
    pub fn events(&self) -> &[Event] {
        &self.events
    }
    pub fn last_respawn(&self) -> Option<Duration> {
        None
    }
    pub fn shutdown(&mut self) {}
}
