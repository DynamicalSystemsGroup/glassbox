//! The one function both doors call. It holds the library's reply bytes verbatim: the bytes out are the bytes the relay
//! returned, never re-serialised, so the command line's `--json`, the MCP payload and the library's bytes are one string.

use std::fmt;

use crate::path::{Refusal, Root};
use crate::relay::{Relay, RelayError};
use crate::reply::{self, Parsed};

/// Why there is no reply to show. None of these is a status: each is a fault the doors report as an error.
#[derive(Debug)]
pub enum Fault {
    /// The path input rules refused the path; the relay was not asked.
    Refused(Refusal),
    /// The relay could not be asked or could not answer.
    Relay(RelayError),
    /// The relay answered in a shape the contract does not have.
    Shape(String),
}

impl fmt::Display for Fault {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Fault::Refused(r) => write!(f, "{r}"),
            Fault::Relay(e) => write!(f, "{e}"),
            Fault::Shape(s) => write!(f, "{s}"),
        }
    }
}

impl std::error::Error for Fault {}

/// A reply of a known shape: the library's bytes exactly, and a parse of them for the exit code and the rendering.
pub struct Outcome {
    pub bytes: Vec<u8>,
    pub parsed: Parsed,
}

/// The status of the claim file `input` (a path under `root`): resolve it, ask the relay, check the shape, and return the
/// relay's bytes untouched.
pub fn status_of(relay: &dyn Relay, root: &Root, input: &str) -> Result<Outcome, Fault> {
    let path = root.resolve(input).map_err(Fault::Refused)?;
    let bytes = relay.status(&path).map_err(Fault::Relay)?;
    let parsed = reply::parse(&bytes).map_err(Fault::Shape)?;
    Ok(Outcome { bytes, parsed })
}
