//! The seam to the library's relay (S2's `glassbox-lean-relay`, unit U2).
//!
//! This crate consumes the relay only through this trait. It hands the relay a claim file path and gets back the
//! reply bytes, which it passes on unchanged. Tests put the provider's fake (the fixtures of `lean-status`) behind it.

use std::fmt;
use std::path::Path;

/// Why the relay could not return reply bytes at all. The relay reports its own faults as a reply-level fault reply
/// (bytes); this is for a relay that cannot be reached or wired. It is never read as a status.
#[derive(Debug)]
pub struct RelayError(pub String);

impl fmt::Display for RelayError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "relay unavailable: {}", self.0)
    }
}

impl std::error::Error for RelayError {}

/// The relay as this crate sees it: a claim file in, the library's reply bytes out.
pub trait Relay: Send + Sync {
    /// `claim_path` is an absolute path to a regular file that the path rules already accepted. It never starts
    /// with `-`. The bytes returned are the library's reply, exactly.
    fn status(&self, claim_path: &Path) -> Result<Vec<u8>, RelayError>;
}

/// The relay that stands where U2's relay is not yet wired: every call is a fault, never a status.
pub struct UnwiredRelay;

impl Relay for UnwiredRelay {
    fn status(&self, _claim_path: &Path) -> Result<Vec<u8>, RelayError> {
        Err(RelayError(
            "no relay is wired into this build (S0/WP26-U2's glassbox-lean-relay is not linked yet)".to_string(),
        ))
    }
}
