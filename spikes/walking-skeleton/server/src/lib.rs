//! THROWAWAY SPIKE (S0/WP7-U2): the minimal MCP server of S0/WP7-R2 and R3. Std only, plus the spike's pool by path.
//!
//! The server frames and routes by structure only: framing, request ids, and the few fields it needs to route. It never reads,
//! compares, maps or writes a status value or a label: Lean's own emitter computes those, and they pass through as opaque text.

pub mod events;
pub mod json;
pub mod server;
pub mod transport;
