//! The S2 relay (S0/WP26-U2): runs the status library in a container that one policy function builds, copies the output
//! out with refusals, and either returns the library's reply bytes untouched or emits the reply-level `no_result` with a
//! fixed cause. It holds no meaning: it never reads, maps, defaults or compares a status word (F08).

pub mod cause;
pub mod claim;
pub mod copyout;
pub mod policy;
pub mod relay;
pub mod runner;
pub mod scan;
pub mod validate;
