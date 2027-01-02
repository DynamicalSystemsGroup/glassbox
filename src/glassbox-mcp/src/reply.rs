//! The reply, as this crate reads it: shape only, never meaning.
//!
//! The library's bytes are passed on unchanged ([`crate::core`]); this module parses a copy to (a) reject a shape the
//! contract does not have, so it is never shown as a result, (b) read the one field Rust maps, the file-level
//! `disposition`, to an exit code, and (c) print the fields for a reader. It never compares, orders or derives a status:
//! every status-like value is carried and printed as the library wrote it. Rust aggregates nothing.

use std::fmt::Write as _;

use serde::{Deserialize, Serialize};
use serde_json::Value;

/// The contract version this build reads. Any other version is an unknown shape.
#[derive(Debug, Clone, Copy, Deserialize, Serialize)]
enum Version {
    #[serde(rename = "0")]
    V0,
}

/// The file-level disposition the library computed. This is the one field Rust maps, and only to an exit code.
#[derive(Debug, Clone, Copy, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Disposition {
    AllProved,
    ProvedWithFloorItems,
    Open,
    Failed,
    NoResult,
}

/// A claim's typed word, carried and printed, never compared. An unknown word does not parse (an unknown shape).
#[derive(Debug, Clone, Copy, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum ClaimWord {
    Proved,
    Open,
    Failed,
    NoResult,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct FloorItem {
    kind: String,
    declaration: String,
    detail: Option<String>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct NoResultInfo {
    cause: String,
    concerns: Option<Vec<String>>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Claim {
    declaration: String,
    #[serde(rename = "status")]
    typed_word: ClaimWord,
    no_result: Option<NoResultInfo>,
    floor_items: Vec<FloorItem>,
    messages: Vec<Value>,
    export_check: Value,
    caption: String,
    binding: Option<String>,
    elaborated_statement: Option<String>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FileReply {
    #[allow(dead_code)]
    version: Version,
    disposition: Disposition,
    claims: Vec<Claim>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct RelayFault {
    cause: String,
    concerns: Option<Vec<String>>,
    emitted_by: String,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FaultReply {
    #[allow(dead_code)]
    version: Version,
    disposition: Disposition,
    no_result: RelayFault,
}

/// A reply of a shape the contract has.
#[derive(Debug, Deserialize)]
#[serde(untagged)]
pub enum Parsed {
    File(FileReply),
    Fault(FaultReply),
}

/// Parse the reply's shape. Anything else (not JSON, another version, an unknown word, an extra or a missing field) is an
/// error, which the callers turn into a fault exit and never into a status.
pub fn parse(bytes: &[u8]) -> Result<Parsed, String> {
    let parsed: Parsed = serde_json::from_slice(bytes)
        .map_err(|e| format!("the relay's reply is not a lean-status v0 reply: {e}"))?;
    if let Parsed::File(file) = &parsed {
        if file.claims.is_empty() {
            return Err("the relay's reply has no claims".to_string());
        }
        // The schema's own rule, kept so that a broken provider can never read as clean: a disposition that says there is
        // nothing beneath the claims, beside a claim that lists a floor item, is a shape no reply has.
        let clean = exit_code(&parsed) == 0;
        if clean && file.claims.iter().any(|c| !c.floor_items.is_empty()) {
            return Err(
                "the relay's reply has floor items beside a disposition that says there are none"
                    .to_string(),
            );
        }
    }
    Ok(parsed)
}

impl Parsed {
    /// The file-level disposition, as the library wrote it.
    pub fn disposition(&self) -> Disposition {
        match self {
            Parsed::File(f) => f.disposition,
            Parsed::Fault(f) => f.disposition,
        }
    }
}

/// Exit code for a fault: a usage error.
pub const EXIT_USAGE: i32 = 2;
/// Exit code for a refused path.
pub const EXIT_REFUSED: i32 = 3;
/// Exit code for a fault: an unknown shape, an unavailable relay.
pub const EXIT_FAULT: i32 = 4;

/// The exit code for a disposition: the only mapping Rust does. Zero only when the library says all claims are proved
/// with no floor item beneath any of them.
pub fn exit_code(p: &Parsed) -> i32 {
    match p.disposition() {
        Disposition::AllProved => 0,
        Disposition::ProvedWithFloorItems => 10,
        Disposition::Open => 11,
        Disposition::Failed => 12,
        Disposition::NoResult => 13,
    }
}

fn word<T: Serialize>(value: &T) -> String {
    match serde_json::to_value(value) {
        Ok(Value::String(s)) => s,
        Ok(other) => other.to_string(),
        Err(e) => format!("(unprintable: {e})"),
    }
}

fn list(items: &Option<Vec<String>>) -> String {
    match items {
        Some(v) if !v.is_empty() => format!(" (concerning {})", v.join(", ")),
        _ => String::new(),
    }
}

fn position(message: &Value) -> String {
    let file = message
        .get("fileName")
        .and_then(Value::as_str)
        .unwrap_or("");
    let line = message.pointer("/pos/line").and_then(Value::as_u64);
    let col = message.pointer("/pos/column").and_then(Value::as_u64);
    match (line, col) {
        (Some(l), Some(c)) => format!("{file}:{l}:{c}"),
        _ => file.to_string(),
    }
}

fn render_message(out: &mut String, message: &Value) {
    let severity = message
        .get("severity")
        .and_then(Value::as_str)
        .unwrap_or("message");
    match message.get("data").and_then(Value::as_str) {
        Some(data) => {
            let _ = writeln!(out, "  Lean {severity} at {}:", position(message));
            let _ = writeln!(out, "{data}");
        }
        None => {
            let _ = writeln!(out, "  Lean message: {message}");
        }
    }
}

/// The reply for a reader: per claim its status, the caption and binding, the elaborated statement, the floor items, the
/// export check and Lean's messages verbatim; then the disposition.
pub fn render(p: &Parsed) -> String {
    let mut out = String::new();
    match p {
        Parsed::File(f) => {
            for claim in &f.claims {
                let _ = writeln!(
                    out,
                    "claim {}: {}",
                    claim.declaration,
                    word(&claim.typed_word)
                );
                let _ = writeln!(out, "  {}", claim.caption);
                if let Some(binding) = &claim.binding {
                    let _ = writeln!(out, "  binding: {binding}");
                }
                if let Some(statement) = &claim.elaborated_statement {
                    let _ = writeln!(out, "  elaborated statement: {statement}");
                }
                if let Some(nr) = &claim.no_result {
                    let _ = writeln!(
                        out,
                        "  no result, cause: {}{}",
                        nr.cause,
                        list(&nr.concerns)
                    );
                }
                if claim.floor_items.is_empty() {
                    let _ = writeln!(out, "  floor items: none");
                } else {
                    let _ = writeln!(out, "  floor items:");
                    for item in &claim.floor_items {
                        let detail = item
                            .detail
                            .as_deref()
                            .map(|d| format!(" ({d})"))
                            .unwrap_or_default();
                        let _ = writeln!(out, "    {} in {}{detail}", item.kind, item.declaration);
                    }
                }
                let _ = writeln!(out, "  export check: {}", claim.export_check);
                if claim.messages.is_empty() {
                    let _ = writeln!(out, "  messages: none");
                } else {
                    let _ = writeln!(out, "  messages:");
                    for message in &claim.messages {
                        render_message(&mut out, message);
                    }
                }
            }
            let _ = writeln!(out, "disposition: {}", word(&f.disposition));
        }
        Parsed::Fault(fault) => {
            let info = &fault.no_result;
            let _ = writeln!(
                out,
                "no result, emitted by the {}: cause {}{}",
                info.emitted_by,
                info.cause,
                list(&info.concerns)
            );
            let _ = writeln!(out, "disposition: {}", word(&fault.disposition));
        }
    }
    out
}
