//! glassbox's binary and MCP tool over the lean-status reply. Rust here passes the library's bytes through and
//! maps one field (the file-level disposition) to an exit code; it holds no meaning (B11).

pub mod cli;
pub mod core;
pub mod mcp;
pub mod path;
pub mod relay;
pub mod reply;
