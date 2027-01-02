//! Shared test support. The fixtures are the provider's fake (`docs/design/contracts/lean-status-fake/`), read by its index;
//! nothing here is a second source of replies.
#![allow(dead_code)]

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};

use glassbox_mcp::relay::{Relay, RelayError};

pub fn fixtures_dir() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../../docs/design/contracts/lean-status-fake")
}

/// The fake's fixtures by name, each the exact bytes the library would emit.
pub fn fixtures() -> BTreeMap<String, Vec<u8>> {
    let index: serde_json::Value =
        serde_json::from_slice(&std::fs::read(fixtures_dir().join("index.json")).unwrap()).unwrap();
    let mut out = BTreeMap::new();
    for entry in index["fixtures"].as_array().unwrap() {
        let name = entry["name"].as_str().unwrap().to_string();
        let file = entry["file"].as_str().unwrap();
        out.insert(name, std::fs::read(fixtures_dir().join(file)).unwrap());
    }
    assert!(
        out.len() >= 20,
        "the fake's index should list every plant and cause"
    );
    out
}

/// The exit code each disposition maps to, written out here independently of the crate. The disposition is the
/// fixture's own field, read by the test.
pub fn expected_exit(reply: &[u8]) -> i32 {
    let v: serde_json::Value = serde_json::from_slice(reply).unwrap();
    match v["disposition"].as_str().unwrap() {
        "all_proved" => 0,
        "proved_with_floor_items" => 10,
        "open" => 11,
        "failed" => 12,
        "no_result" => 13,
        other => panic!("fixture with unknown disposition {other}"),
    }
}

/// A fresh empty directory under the test scratch area, named `u3-...`, never reused.
pub fn scratch(label: &str) -> PathBuf {
    static N: AtomicUsize = AtomicUsize::new(0);
    let n = N.fetch_add(1, Ordering::SeqCst);
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR"))
        .join(format!("u3-{label}-{}-{n}", std::process::id()));
    std::fs::create_dir_all(dir.parent().unwrap()).unwrap();
    std::fs::create_dir(&dir).unwrap();
    dir.canonicalize().unwrap()
}

/// The provider's fake behind the relay seam: a claim file named `<fixture>.lean` gets that fixture's bytes. It
/// records every path it was asked about, so a test can show a refused path never reached it.
pub struct FixtureRelay {
    by_name: BTreeMap<String, Vec<u8>>,
    pub seen: Mutex<Vec<PathBuf>>,
}

impl FixtureRelay {
    pub fn new() -> Self {
        FixtureRelay {
            by_name: fixtures(),
            seen: Mutex::new(Vec::new()),
        }
    }
}

impl Relay for FixtureRelay {
    fn status(&self, claim_path: &Path) -> Result<Vec<u8>, RelayError> {
        self.seen.lock().unwrap().push(claim_path.to_path_buf());
        let stem = claim_path
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("");
        self.by_name
            .get(stem)
            .cloned()
            .ok_or_else(|| RelayError(format!("no fixture named {stem}")))
    }
}

/// A relay that returns fixed bytes: for the shapes the fake does not carry (garbage, a wrong version, an unknown word).
pub struct RawRelay(pub Result<Vec<u8>, String>);

impl Relay for RawRelay {
    fn status(&self, _claim_path: &Path) -> Result<Vec<u8>, RelayError> {
        self.0.clone().map_err(RelayError)
    }
}

pub fn shared(relay: FixtureRelay) -> Arc<FixtureRelay> {
    Arc::new(relay)
}

/// Write `<name>.lean` under `root` and return the bare file name.
pub fn claim_file(root: &Path, name: &str) -> String {
    let file = format!("{name}.lean");
    std::fs::write(root.join(&file), "-- a claim\n").unwrap();
    file
}

/// Assert two byte strings are equal, and say what they were as text if not.
#[track_caller]
pub fn same_bytes(left: &[u8], right: &[u8], what: &str) {
    assert!(
        left == right,
        "{what}\n  left:  {:?}\n  right: {:?}",
        String::from_utf8_lossy(left),
        String::from_utf8_lossy(right)
    );
}

#[derive(Clone, Default)]
pub struct TestClient;

impl rmcp::ClientHandler for TestClient {
    fn get_info(&self) -> rmcp::model::ClientConfig {
        rmcp::model::ClientConfig::default()
    }
}

/// Call the MCP tool `status` with `path`, in process over a duplex pipe, and return the result.
pub async fn mcp_call(
    relay: Arc<dyn Relay>,
    root: &Path,
    path: &str,
) -> rmcp::model::CallToolResult {
    use rmcp::ServiceExt;
    let (server_io, client_io) = tokio::io::duplex(1 << 20);
    let server =
        glassbox_mcp::mcp::StatusServer::new(relay, glassbox_mcp::path::Root::new(root).unwrap());
    let handle = tokio::spawn(async move {
        let running = server.serve(server_io).await.unwrap();
        let _ = running.waiting().await;
    });
    let client = TestClient.serve(client_io).await.unwrap();
    let args = serde_json::json!({ "path": path })
        .as_object()
        .unwrap()
        .clone();
    let result = client
        .call_tool(rmcp::model::CallToolRequestParams::new("status").with_arguments(args))
        .await
        .unwrap();
    let _ = client.cancel().await;
    handle.abort();
    result
}

/// The one text content of a tool result.
pub fn text_of(result: &rmcp::model::CallToolResult) -> String {
    assert_eq!(result.content.len(), 1, "one content block");
    result.content[0]
        .as_text()
        .expect("text content")
        .text
        .clone()
}

/// Run the command line in process: (exit code, stdout bytes, stderr text).
pub fn run_cli(args: &[&str], relay: &dyn Relay, cwd: &Path) -> (i32, Vec<u8>, String) {
    let args: Vec<String> = args.iter().map(|a| a.to_string()).collect();
    let (mut out, mut err) = (Vec::new(), Vec::new());
    let code = glassbox_mcp::cli::run(&args, relay, cwd, &mut out, &mut err);
    (code, out, String::from_utf8_lossy(&err).into_owned())
}
