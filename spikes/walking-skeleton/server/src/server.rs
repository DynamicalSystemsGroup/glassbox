//! THROWAWAY SPIKE (S0/WP7-U2): the MCP server. NOT YET IMPLEMENTED (the red commit).

use crate::events::Events;
use crate::transport::WorkerConfig;
use glassbox_pool::Config as PoolConfig;
use std::io::{self, BufRead, Write};
use std::time::Duration;

pub struct Config {
    pub repl: PoolConfig,
    pub worker: Option<WorkerConfig>,
    pub repl_timeout: Duration,
    pub worker_timeout: Duration,
    pub default_header: String,
}

pub fn serve(_cfg: Config, _events: Events, _input: impl BufRead, _output: Box<dyn Write + Send>) -> io::Result<()> {
    Err(io::Error::other("S0/WP7-U2 red commit: the server is not implemented"))
}
