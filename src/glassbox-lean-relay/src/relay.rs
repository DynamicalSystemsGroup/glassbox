//! The relay: policy, two containers, handoff check, classify, and the verbatim reply or a fixed-cause fault.
//!
//! Order of a call (the ACE's two-stage ruling):
//! 1. take a private copy of the claim and build BOTH argv lists through the one policy, asserting each against its
//!    expected list before anything starts;
//! 2. stage 1, the `elaborate` container: the claim copy read-only and one writable mount. The claim's code runs here. Its
//!    stdout and exit code are ignored except to bound time (a timeout, a cancel, a resource kill);
//! 3. the handoff check: the directory stage 1 wrote is walked and refused unless every entry is an expected, single-link,
//!    bounded regular file. Stage 2 never starts otherwise;
//! 4. stage 2, a fresh `judge` container that shares nothing with stage 1 but that directory, mounted read-only, with no
//!    writable bind mount. Its stdout is the library's reply: returned byte for byte when it validates as a v0 file reply
//!    that names the requested declaration; otherwise the reply-level `no_result` with a cause from the closed list.
//!
//! A timeout or a cancel stops the container of the stage it happened in, and stage 1's too when it happens in stage 2.
//! Nothing here reads, maps, defaults or compares a status (F08).

use crate::cause::{fault_reply, Cause};
use crate::copyout::{check_tree, ArtefactSpec};
use crate::policy::{
    self, assert_exact, expected_argv, ImageKind, LaunchSpec, Limits, PolicyRefusal, Stage,
};
use crate::runner::{CancelToken, ContainerRunner, RunOutcome};
use crate::validate::{classify, Verdict};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

#[derive(Clone)]
pub struct RelayConfig {
    /// Registry form `name@sha256:<64 lowercase hex>`. Exactly one of `image_digest` and `image_id` is set.
    pub image_digest: Option<String>,
    /// Local image ID `sha256:<64 lowercase hex>`, for an image built on this host (the dev form and CI's form).
    pub image_id: Option<String>,
    pub cache_volume: String,
    pub library_dir: String,
    /// The compiled library executable inside the image, run directly.
    pub executable: String,
    /// The value of `LEAN_PATH` inside both containers.
    pub lean_path: String,
    pub cpus: String,
    /// What stage 1 may leave in the handoff directory; nothing else may be there. The relay returns no artefact.
    pub handoff: Vec<ArtefactSpec>,
    /// A directory that exists and belongs to the relay: each run makes its own private run directory in it.
    pub run_root: PathBuf,
}

pub struct Request {
    pub claim_path: PathBuf,
    /// A declaration name, or `*` for every top-level theorem (the reply must then hold at least one claim).
    pub declaration: String,
    pub limits: Limits,
}

/// What a call produced. `reply` is None for a cancelled call (F04: no reply); `record` is then the relay's own record.
/// Dropping the outcome removes the run directory.
pub struct Outcome {
    pub reply: Option<Vec<u8>>,
    pub record: Vec<u8>,
    /// Some for a fault; None when the library's own reply passed through.
    pub cause: Option<Cause>,
    /// Why, for the log; never part of the reply.
    pub detail: String,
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
            run_dir,
        }
    }

    /// Remove the run directory now and say so in `detail` if that failed (C3: a directory the container's user made may
    /// not be removable by a host user on Linux). The drop does the same silently; call this to learn of a failure.
    pub fn close(&mut self) -> Result<(), String> {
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
        let image = match (&self.config.image_digest, &self.config.image_id) {
            (Some(d), None) => (d.clone(), ImageKind::Digest),
            (None, Some(i)) => (i.clone(), ImageKind::Id),
            (Some(_), Some(_)) => {
                return Err(refused("both image_digest and image_id are set".into()))
            }
            (None, None) => return Err(refused("neither image_digest nor image_id is set".into())),
        };
        let root = std::fs::canonicalize(&self.config.run_root)
            .map_err(|e| refused(format!("run root: {e}")))?;
        let name = format!(
            "glassbox-relay-{}-{}",
            std::process::id(),
            RUNS.fetch_add(1, Ordering::SeqCst)
        );
        let run_dir = root.join(&name);
        // created with its final mode in one call: there is no moment when it is wider than 0700
        {
            use std::os::unix::fs::DirBuilderExt;
            std::fs::DirBuilder::new()
                .mode(0o700)
                .create(&run_dir)
                .map_err(|e| refused(format!("run directory: {e}")))?;
        }
        // from here the guard (or, once it is disarmed, the outcome) removes the run directory
        let mut guard = Cleanup(Some(run_dir.clone()));
        let out_dir = run_dir.join("out");
        // the container's user is not the host's: the one writable directory must be writable by it, and it lies inside a
        // directory only this process can enter
        make_private_dir(&out_dir, 0o777).map_err(|e| refused(format!("output directory: {e}")))?;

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

        let (name1, name2) = (format!("{name}-1"), format!("{name}-2"));
        let spec = |stage: Stage, name: &String| LaunchSpec {
            name: name.clone(),
            image: image.0.clone(),
            image_kind: image.1,
            claim_file: claim_copy.clone(),
            out_dir: out_dir.clone(),
            stage,
            cache_volume: self.config.cache_volume.clone(),
            library_dir: self.config.library_dir.clone(),
            executable: self.config.executable.clone(),
            lean_path: self.config.lean_path.clone(),
            declaration: request.declaration.clone(),
            limits: request.limits.clone(),
            cpus: self.config.cpus.clone(),
        };
        let (spec1, spec2) = (spec(Stage::Elaborate, &name1), spec(Stage::Judge, &name2));
        let argv1 = (self.argv_builder)(&spec1).map_err(|r| refused(r.0))?;
        let argv2 = (self.argv_builder)(&spec2).map_err(|r| refused(r.0))?;
        guard.0 = None; // the outcome owns the run directory from here
        let fault =
            |cause: Cause, detail: String| Ok(Outcome::fault(cause, detail, run_dir.clone()));

        // the tripwire, for both stages, before either starts
        for (which, argv, spec) in [("elaborate", &argv1, &spec1), ("judge", &argv2, &spec2)] {
            if let Err(m) = assert_exact(argv, &expected_argv(spec)) {
                return fault(
                    Cause::SpawnFailure,
                    format!(
                        "argv assertion failed for the {which} container, nothing started: {}",
                        m.detail
                    ),
                );
            }
        }
        if cancel.is_cancelled() {
            return fault(Cause::Cancel, "cancelled before the start".into());
        }

        let wall = Duration::from_secs(request.limits.timeout_seconds);
        let secs = request.limits.timeout_seconds;

        // ---- stage 1: the claim's code runs here; only time and resources are read from it ----
        match self.runner.run(&argv1, &name1, wall, cancel) {
            RunOutcome::SpawnFailed(e) => {
                return fault(Cause::SpawnFailure, format!("elaborate: {e}"));
            }
            RunOutcome::TimedOut { stop_error } => {
                return fault(
                    Cause::Timeout,
                    with_stop(format!("elaborate: wall clock of {secs} s"), stop_error),
                );
            }
            RunOutcome::Cancelled { stop_error } => {
                return fault(
                    Cause::Cancel,
                    with_stop(
                        "elaborate: the process group was killed on cancel".into(),
                        stop_error,
                    ),
                );
            }
            RunOutcome::Exited { code, .. } => {
                if code == Some(137) {
                    return fault(
                        Cause::ResourceLimit,
                        "elaborate: killed (exit 137): memory or process limit".into(),
                    );
                }
                // any other exit code and all of stdout are ignored: the claim's code wrote them
            }
        }

        // ---- the handoff check, before stage 2 exists ----
        if let Err(refusal) = check_tree(&out_dir, &self.config.handoff) {
            return fault(
                Cause::ArtefactMissingOrMismatched,
                format!("handoff refused, the judge container was not started: {refusal:?}"),
            );
        }
        if cancel.is_cancelled() {
            return fault(
                Cause::Cancel,
                "cancelled before the judge container started".into(),
            );
        }

        // ---- stage 2: a fresh container; its stdout is the library's reply ----
        match self.runner.run(&argv2, &name2, wall, cancel) {
            RunOutcome::SpawnFailed(e) => fault(Cause::SpawnFailure, format!("judge: {e}")),
            RunOutcome::TimedOut { stop_error } => {
                let also = self.stop_first(&name1);
                fault(
                    Cause::Timeout,
                    with_stop(format!("judge: wall clock of {secs} s"), stop_error) + &also,
                )
            }
            RunOutcome::Cancelled { stop_error } => {
                let also = self.stop_first(&name1);
                fault(
                    Cause::Cancel,
                    with_stop(
                        "judge: the process group was killed on cancel".into(),
                        stop_error,
                    ) + &also,
                )
            }
            RunOutcome::Exited {
                code,
                stdout,
                stdout_truncated,
            } => {
                // the run is over and nothing of it is alive: only now is the output looked at
                if code == Some(137) {
                    return fault(
                        Cause::ResourceLimit,
                        "judge: killed (exit 137): memory or process limit".into(),
                    );
                }
                if code != Some(0) {
                    return fault(Cause::Crash, format!("judge: exit code {code:?}"));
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
                    Verdict::Valid => Ok(Outcome {
                        reply: Some(stdout.clone()),
                        record: stdout,
                        cause: None,
                        detail: String::new(),
                        run_dir: run_dir.clone(),
                    }),
                }
            }
        }
    }

    /// Belt and braces when stage 2 is killed: ask for stage 1's container to be stopped too. It has normally exited and
    /// is gone, so a failure here is reported as information, not as a failed stop.
    fn stop_first(&self, name1: &str) -> String {
        match self.runner.stop(name1) {
            Ok(()) => format!("; the elaborate container {name1} was stopped too"),
            Err(e) => format!("; stopping the elaborate container {name1} too returned: {e}"),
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
