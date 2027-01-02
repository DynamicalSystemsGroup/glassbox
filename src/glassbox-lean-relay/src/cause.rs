//! The closed list of `no_result` causes the relay can emit, and the reply-level fault reply (contract lean-status v0).

/// A cause from the contract's closed list that the relay itself can emit. `not_a_claim` is the library's alone.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Cause {
    SpawnFailure,
    Timeout,
    Cancel,
    Crash,
    MalformedOutput,
    UnknownStatusWord,
    ArtefactMissingOrMismatched,
    DeclarationAbsent,
    ResourceLimit,
}

impl Cause {
    pub const ALL: [Cause; 9] = [
        Cause::SpawnFailure,
        Cause::Timeout,
        Cause::Cancel,
        Cause::Crash,
        Cause::MalformedOutput,
        Cause::UnknownStatusWord,
        Cause::ArtefactMissingOrMismatched,
        Cause::DeclarationAbsent,
        Cause::ResourceLimit,
    ];

    /// The cause's word in the contract.
    pub fn word(self) -> &'static str {
        match self {
            Cause::SpawnFailure => "spawn_failure",
            Cause::Timeout => "timeout",
            Cause::Cancel => "cancel",
            Cause::Crash => "crash",
            Cause::MalformedOutput => "malformed_output",
            Cause::UnknownStatusWord => "unknown_status_word",
            Cause::ArtefactMissingOrMismatched => "artefact_missing_or_mismatched",
            Cause::DeclarationAbsent => "declaration_absent",
            Cause::ResourceLimit => "resource_limit",
        }
    }

    /// What the reply-level form says the fault concerns. The provider's fixtures carry it only for a wall-clock timeout
    /// (the run that never reached a verdict); every other cause carries none.
    fn concerns(self) -> Option<&'static str> {
        match self {
            Cause::Timeout => Some("\"concerns\":[\"status\"],"),
            _ => None,
        }
    }
}

/// The relay's reply-level `no_result`, in the contract's canonical form (compact, keys sorted, one trailing LF). Built
/// from a fixed template and the cause's word: the relay has no other way to say anything about a claim.
pub fn fault_reply(cause: Cause) -> Vec<u8> {
    format!(
        "{{\"disposition\":\"no_result\",\"no_result\":{{\"cause\":\"{}\",{}\"emitted_by\":\"relay\"}},\"version\":\"0\"}}\n",
        cause.word(),
        cause.concerns().unwrap_or("")
    )
    .into_bytes()
}
