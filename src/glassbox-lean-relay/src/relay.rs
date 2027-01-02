//! The relay: policy, run, classify, copy out, and the verbatim reply or a fixed-cause fault.
//!
//! Order of a call: check the request and build the argv through the one policy; assert the exact argv; run; kill
//! everything if the wall clock or a cancel says so; only then look at what the run left behind. The library's stdout is
//! returned byte for byte when it validates as a v0 file reply that names the requested declaration and the output copies
//! out clean. Every other path emits the reply-level `no_result` with a cause from the closed list. Nothing here reads,
//! maps, defaults or compares a status (F08).

use crate::cause::{fault_reply, Cause};
use crate::copyout::{copy_out, ArtefactSpec};
use crate::policy::{self, assert_exact, expected_argv, LaunchSpec, Limits, PolicyRefusal};
use crate::runner::{CancelToken, ContainerRunner, RunOutcome};
use crate::validate::{classify, Verdict};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

#[derive(Clone)]
pub struct RelayConfig {
    pub image: String,
    pub cache_volume: String,
    pub library_dir: String,
    pub cpus: String,
    /// The artefacts the library must leave in the output directory; nothing else may be there.
    pub artefacts: Vec<ArtefactSpec>,
    /// A directory that exists and belongs to the relay: each run makes its own private run directory in it.
    pub run_root: PathBuf,
}

pub struct Request {
    pub claim_path: PathBuf,
    pub declaration: String,
    pub limits: Limits,
}

/// What a call produced. `reply` is None for a cancelled call (F04: no reply); `record` is then the relay's own record.
/// Dropping the outcome removes the run directory, the copied artefacts with it.
pub struct Outcome {
    pub reply: Option<Vec<u8>>,
    pub record: Vec<u8>,
    /// Some for a fault; None when the library's own reply passed through.
    pub cause: Option<Cause>,
    /// Why, for the log; never part of the reply.
    pub detail: String,
    /// The copied artefacts, present only when the library's reply passed through.
    pub artefact_dir: Option<PathBuf>,
    run_dir: PathBuf,
}

impl Outcome {
    pub fn run_dir(&self) -> &Path {
        &self.run_dir
    }

    fn fault(cause: Cause, detail: impl Into<String>, run_dir: PathBuf) -> Outcome {
        let bytes = fault_reply(cause);
        Outcome {
            // a cancelled call gets no reply; the relay keeps its own record of it
            reply: if cause == Cause::Cancel {
                None
            } else {
                Some(bytes.clone())
            },
            record: bytes,
            cause: Some(cause),
            detail: detail.into(),
            artefact_dir: None,
            run_dir,
        }
    }
}

impl Outcome {
    /// Remove the run directory now and say so in `detail` if that failed (C3: a directory the container's user made may
    /// not be removable by a host user on Linux). The drop does the same silently; call this to learn of a failure.
    pub fn close(&mut self) -> Result<(), String> {
        self.artefact_dir = None;
        match std::fs::remove_dir_all(&self.run_dir) {
            Ok(()) => Ok(()),
            Err(e) if !self.run_dir.exists() && e.kind() == std::io::ErrorKind::NotFound => Ok(()),
            Err(e) => {
                let msg = format!("cleanup FAILED for {}: {e}", self.run_dir.display());
                self.detail = if self.detail.is_empty() {
                    msg.clone()
                } else {
                    format!("{}; {msg}", self.detail)
                };
                Err(msg)
            }
        }
    }
}

impl Drop for Outcome {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.run_dir);
    }
}

/// The builder of the argv; the production one is `policy::build_argv`. A seam so a plant can change the argv.
pub type ArgvBuilder = fn(&LaunchSpec) -> Result<Vec<String>, PolicyRefusal>;

pub struct Relay<'a> {
    pub config: &'a RelayConfig,
    pub runner: &'a dyn ContainerRunner,
    pub argv_builder: ArgvBuilder,
    /// Runs between the claim's check and its copy: a seam so a plant can swap the file. None in production.
    pub claim_check_hook: Option<&'a dyn Fn()>,
}

/// A request the relay will not run (a caller error, not a fault of the run).
#[derive(Debug, PartialEq, Eq)]
pub struct RequestRefused(pub String);

static RUNS: AtomicU64 = AtomicU64::new(0);

impl<'a> Relay<'a> {
    pub fn new(config: &'a RelayConfig, runner: &'a dyn ContainerRunner) -> Relay<'a> {
        Relay {
            config,
            runner,
            argv_builder: policy::build_argv,
            claim_check_hook: None,
        }
    }

    pub fn call(&self, request: &Request, cancel: &CancelToken) -> Result<Outcome, RequestRefused> {
        let refused = |why: String| RequestRefused(why);
        let root = std::fs::canonicalize(&self.config.run_root)
            .map_err(|e| refused(format!("run root: {e}")))?;
        let name = format!(
            "glassbox-relay-{}-{}",
            std::process::id(),
            RUNS.fetch_add(1, Ordering::SeqCst)
        );
        let run_dir = root.join(&name);
        make_private_dir(&run_dir, 0o700).map_err(|e| refused(format!("run directory: {e}")))?;
        // from here the guard (or, once it is disarmed, the outcome) removes the run directory
        let mut guard = Cleanup(Some(run_dir.clone()));
        let out_dir = run_dir.join("out");
        let copied = run_dir.join("copied");
        // the container's user is not the host's: the one writable directory must be writable by it, and it lies inside a
        // directory only this process can enter
        make_private_dir(&out_dir, 0o777).map_err(|e| refused(format!("output directory: {e}")))?;
        make_private_dir(&copied, 0o700).map_err(|e| refused(format!("copy directory: {e}")))?;

        // the claim is taken once, into the private run directory, and the copy is what is mounted: the path that was
        // checked is never the path the daemon opens
        let claim_copy = run_dir.join("claim.lean");
        let hook = self.claim_check_hook;
        crate::claim::snapshot_with(&request.claim_path, &claim_copy, &|| {
            if let Some(h) = hook {
                h()
            }
        })
        .map_err(refused)?;

        let spec = LaunchSpec {
            name: name.clone(),
            image: self.config.image.clone(),
            claim_file: claim_copy,
            out_dir: out_dir.clone(),
            cache_volume: self.config.cache_volume.clone(),
            library_dir: self.config.library_dir.clone(),
            declaration: request.declaration.clone(),
            limits: request.limits.clone(),
            cpus: self.config.cpus.clone(),
        };
        let argv = (self.argv_builder)(&spec).map_err(|r| refused(r.0))?;
        guard.0 = None; // the outcome owns the run directory from here
        let fault =
            |cause: Cause, detail: String| Ok(Outcome::fault(cause, detail, run_dir.clone()));

        if let Err(m) = assert_exact(&argv, &expected_argv(&spec)) {
            return fault(
                Cause::SpawnFailure,
                format!("argv assertion failed, nothing started: {}", m.detail),
            );
        }
        if cancel.is_cancelled() {
            return fault(Cause::Cancel, "cancelled before the start".into());
        }

        let wall = Duration::from_secs(request.limits.timeout_seconds);
        match self.runner.run(&argv, &name, wall, cancel) {
            RunOutcome::SpawnFailed(e) => fault(Cause::SpawnFailure, e),
            RunOutcome::TimedOut { stop_error } => fault(
                Cause::Timeout,
                with_stop(
                    format!("wall clock of {} s", request.limits.timeout_seconds),
                    stop_error,
                ),
            ),
            RunOutcome::Cancelled { stop_error } => fault(
                Cause::Cancel,
                with_stop("the process group was killed on cancel".into(), stop_error),
            ),
            RunOutcome::Exited {
                code,
                stdout,
                stdout_truncated,
            } => {
                // the run is over and nothing of it is alive: only now is the output looked at
                if code == Some(137) {
                    return fault(
                        Cause::ResourceLimit,
                        "killed (exit 137): memory or process limit".into(),
                    );
                }
                if code != Some(0) {
                    return fault(Cause::Crash, format!("exit code {code:?}"));
                }
                if stdout_truncated {
                    return fault(
                        Cause::MalformedOutput,
                        "the reply is larger than the cap".into(),
                    );
                }
                match classify(&stdout, &request.declaration) {
                    Verdict::Fault(cause) => fault(
                        cause,
                        "the reply did not validate as a v0 file reply".into(),
                    ),
                    Verdict::Valid => match copy_out(&out_dir, &copied, &self.config.artefacts) {
                        Err(refusal) => fault(
                            Cause::ArtefactMissingOrMismatched,
                            format!("copy-out refused: {refusal:?}"),
                        ),
                        Ok(()) => Ok(Outcome {
                            reply: Some(stdout.clone()),
                            record: stdout,
                            cause: None,
                            detail: String::new(),
                            artefact_dir: Some(copied),
                            run_dir: run_dir.clone(),
                        }),
                    },
                }
            }
        }
    }
}

/// The detail of a kill, with a failed container stop said plainly: the container may still be running.
fn with_stop(detail: String, stop_error: Option<String>) -> String {
    match stop_error {
        None => detail,
        Some(e) => {
            format!("{detail}; container stop FAILED ({e}): the container may still be running")
        }
    }
}

/// Removes the run directory it holds (by its exact path) unless disarmed.
struct Cleanup(Option<PathBuf>);

impl Drop for Cleanup {
    fn drop(&mut self) {
        if let Some(p) = self.0.take() {
            let _ = std::fs::remove_dir_all(p);
        }
    }
}

fn make_private_dir(p: &Path, mode: u32) -> std::io::Result<()> {
    use std::os::unix::fs::PermissionsExt;
    std::fs::create_dir(p)?;
    std::fs::set_permissions(p, std::fs::Permissions::from_mode(mode))
}
