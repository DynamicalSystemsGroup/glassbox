//! The MCP door: one tool, `status`, over stdio. It calls the same function as the command line
//! ([`crate::core::status_of`]) and returns the library's reply bytes as the one text content, unchanged.

use std::sync::Arc;

use rmcp::{
    handler::server::{router::tool::ToolRouter, wrapper::Parameters},
    model::{CallToolResult, ContentBlock},
    schemars, tool, tool_handler, tool_router, ErrorData, ServerHandler,
};
use serde::Deserialize;

use crate::core::status_of;
use crate::path::Root;
use crate::relay::Relay;

/// The tool's name.
pub const TOOL_NAME: &str = "status";

/// The binding caption (T4, F14), the same words the reply carries on every claim.
pub const CAPTION: &str = "the status is of the file's declaration as written";

/// What the tool says about itself to a client. It carries the caption.
pub const TOOL_DESCRIPTION: &str = concat!(
    "Lean's verdict on each claim in a Lean file: per claim the typed status, the floor items the claim rests on, ",
    "Lean's own messages, and the elaborated statement beside each claim that has one. The result is ",
    "the library's reply as JSON, passed through unchanged. Every claim carries the caption: the status is of the ",
    "file's declaration as written. The path is relative to the allowed root; a symlink, a path outside the root and a ",
    "path starting with a dash are not allowed."
);

/// The tool's one input.
#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[schemars(crate = "rmcp::schemars")]
pub struct StatusParams {
    /// Path of the Lean file, relative to the allowed root.
    pub path: String,
}

/// The MCP server: the relay behind the tool and the root the path rules resolve against.
#[derive(Clone)]
pub struct StatusServer {
    relay: Arc<dyn Relay>,
    root: Arc<Root>,
    tool_router: ToolRouter<Self>,
}

impl StatusServer {
    /// A server over `relay`, resolving every path against `root`.
    pub fn new(relay: Arc<dyn Relay>, root: Root) -> Self {
        StatusServer {
            relay,
            root: Arc::new(root),
            tool_router: Self::tool_router(),
        }
    }
}

#[tool_router]
impl StatusServer {
    #[tool(name = "status", description = TOOL_DESCRIPTION)]
    async fn status(
        &self,
        Parameters(params): Parameters<StatusParams>,
    ) -> Result<CallToolResult, ErrorData> {
        let relay = Arc::clone(&self.relay);
        let root = Arc::clone(&self.root);
        let outcome =
            tokio::task::spawn_blocking(move || status_of(relay.as_ref(), &root, &params.path))
                .await;
        let text = match outcome {
            Ok(Ok(outcome)) => String::from_utf8(outcome.bytes).map_err(|e| e.to_string()),
            Ok(Err(fault)) => Err(fault.to_string()),
            Err(join) => Err(format!("the call did not finish: {join}")),
        };
        Ok(match text {
            Ok(reply) => CallToolResult::success(vec![ContentBlock::text(reply)]),
            Err(message) => CallToolResult::error(vec![ContentBlock::text(message)]),
        })
    }
}

#[tool_handler(router = self.tool_router)]
impl ServerHandler for StatusServer {}
