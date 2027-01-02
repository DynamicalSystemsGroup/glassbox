//! R8: MCP conformance, as a CI check. The built `glassbox` binary is driven over stdio by the official SDK's client: the
//! handshake, the tool list (exactly one tool, `status`, whose description states the binding caption), the input schema,
//! and a call. The binary here has no relay wired (U2's is not linked yet), so the call must come back as a tool error
//! that says so, never as a result. The in-process tests in `door_identity.rs` cover the payload bytes.

mod common;
use common::*;

use rmcp::transport::TokioChildProcess;
use rmcp::ServiceExt;
use tokio::process::Command;

const CAPTION: &str = "the status is of the file's declaration as written";

#[tokio::test(flavor = "multi_thread")]
async fn the_binary_speaks_standard_mcp_over_stdio() {
    let root = scratch("conformance");
    let file = claim_file(&root, "smoke");
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_glassbox"));
    cmd.arg("mcp").arg("--root").arg(&root);
    let transport = TokioChildProcess::new(cmd).expect("spawn glassbox mcp");
    let client = TestClient
        .serve(transport)
        .await
        .expect("the initialize handshake");

    let info = client.peer_info().expect("the server's info");
    assert!(
        info.capabilities.tools.is_some(),
        "the server advertises tools"
    );

    let tools = client.list_all_tools().await.expect("tools/list");
    assert_eq!(tools.len(), 1, "exactly one tool: {tools:?}");
    let tool = &tools[0];
    assert_eq!(tool.name, "status");
    let description = tool.description.as_deref().expect("a description");
    assert!(
        description.contains(CAPTION),
        "the description states the binding caption: {description}"
    );
    let schema = serde_json::Value::Object((*tool.input_schema).clone());
    assert_eq!(schema["type"], "object");
    assert_eq!(schema["required"], serde_json::json!(["path"]));
    assert_eq!(schema["properties"]["path"]["type"], "string");

    let args = serde_json::json!({ "path": file })
        .as_object()
        .unwrap()
        .clone();
    let result = client
        .call_tool(rmcp::model::CallToolRequestParams::new("status").with_arguments(args))
        .await
        .expect("tools/call");
    assert_eq!(
        result.is_error,
        Some(true),
        "no relay is wired: a tool error, not a result"
    );
    assert!(
        text_of(&result).contains("relay"),
        "the error says why: {}",
        text_of(&result)
    );

    let refused = serde_json::json!({ "path": "-rf" })
        .as_object()
        .unwrap()
        .clone();
    let result = client
        .call_tool(rmcp::model::CallToolRequestParams::new("status").with_arguments(refused))
        .await
        .expect("tools/call");
    assert_eq!(result.is_error, Some(true));

    let unknown = client
        .call_tool(rmcp::model::CallToolRequestParams::new("verify"))
        .await;
    assert!(
        unknown.is_err() || unknown.unwrap().is_error == Some(true),
        "no other tool exists"
    );

    client.cancel().await.expect("a clean shutdown");
}

#[test]
fn the_tool_description_constant_states_the_caption() {
    assert!(glassbox_mcp::mcp::TOOL_DESCRIPTION.contains(CAPTION));
    assert_eq!(glassbox_mcp::mcp::CAPTION, CAPTION);
}
