//! Running the container: a trait, so tests use a stub, and a real runner that owns a process group.

use crate::policy::kill_argv;
use std::io::Read;
use std::os::unix::process::CommandExt;
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

/// A cancel request: set once, seen by the runner, which kills the process group.
#[derive(Clone, Default)]
pub struct CancelToken(Arc<AtomicBool>);

impl CancelToken {
    pub fn new() -> Self {
        Self::default()
    }
    pub fn cancel(&self) {
        self.0.store(true, Ordering::SeqCst);
    }
    pub fn is_cancelled(&self) -> bool {
        self.0.load(Ordering::SeqCst)
    }
}

#[derive(Debug)]
pub enum RunOutcome {
    /// The process ended by itself. `code` is None when a signal ended it.
    Exited {
        code: Option<i32>,
        stdout: Vec<u8>,
        stdout_truncated: bool,
    },
    SpawnFailed(String),
    /// The wall clock ran out; the process group was killed before this returned.
    /// `stop_error` says why stopping the container failed, if it did.
    TimedOut {
        stop_error: Option<String>,
    },
    /// A cancel was seen; the process group was killed before this returned.
    Cancelled {
        stop_error: Option<String>,
    },
}

pub trait ContainerRunner {
    /// Run `argv` (after the program), capture stdout, and return only once nothing of it is alive.
    fn run(
        &self,
        argv: &[String],
        container_name: &str,
        wall_clock: Duration,
        cancel: &CancelToken,
    ) -> RunOutcome;

    /// Stop a container by name (the mandatory stop program). Ok only when it ran and succeeded.
    fn stop(&self, container_name: &str) -> Result<(), String>;
}

/// Starts `program` with `argv` in its own process group. On a timeout or a cancel it kills the group, then runs
/// `stop_program` with the policy's kill argv to remove the container the client started.
pub struct ProcessRunner {
    pub program: String,
    /// The program that stops a container by name (`docker` in production). Mandatory: killing the `docker run` client
    /// does not stop the container it started.
    pub stop_program: String,
    pub max_stdout_bytes: usize,
}

impl ContainerRunner for ProcessRunner {
    fn stop(&self, container_name: &str) -> Result<(), String> {
        self.stop_container(container_name)
    }

    fn run(
        &self,
        argv: &[String],
        container_name: &str,
        wall_clock: Duration,
        cancel: &CancelToken,
    ) -> RunOutcome {
        let mut child = match Command::new(&self.program)
            .args(argv)
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .process_group(0)
            .spawn()
        {
            Ok(c) => c,
            Err(e) => return RunOutcome::SpawnFailed(e.to_string()),
        };
        // we started this child, so its pid is the id of the group it leads
        let pgid = child.id() as i32;
        let captured = Arc::new((
            Mutex::new((Vec::<u8>::new(), false)),
            AtomicBool::new(false),
        ));
        let reader = {
            let captured = Arc::clone(&captured);
            let mut pipe = child.stdout.take().expect("stdout was piped");
            let cap = self.max_stdout_bytes;
            std::thread::spawn(move || {
                let mut chunk = [0u8; 8192];
                while let Ok(n) = pipe.read(&mut chunk) {
                    if n == 0 {
                        break;
                    }
                    let mut g = captured.0.lock().unwrap();
                    let room = cap.saturating_sub(g.0.len());
                    g.0.extend_from_slice(&chunk[..n.min(room)]);
                    if n > room {
                        g.1 = true; // the rest is read and dropped, so the child never blocks on a full pipe
                    }
                }
                captured.1.store(true, Ordering::SeqCst);
            })
        };

        let start = Instant::now();
        let verdict = loop {
            match child.try_wait() {
                Ok(Some(status)) => break Ok(status.code()),
                Ok(None) => {}
                Err(e) => break Err(e.to_string()),
            }
            let cancelled = cancel.is_cancelled();
            if cancelled || start.elapsed() >= wall_clock {
                // the process group first, then the container the client started, then reap
                kill_group(pgid);
                let stop_error = self.stop_container(container_name).err();
                let _ = child.wait();
                let _ = reader; // detached: it ends when the pipe closes, and its bytes are dropped
                return if cancelled {
                    RunOutcome::Cancelled { stop_error }
                } else {
                    RunOutcome::TimedOut { stop_error }
                };
            }
            std::thread::sleep(Duration::from_millis(10));
        };
        let code = match verdict {
            Ok(c) => c,
            Err(e) => {
                kill_group(pgid);
                let _ = child.wait();
                return RunOutcome::SpawnFailed(format!("waiting for the process failed: {e}"));
            }
        };
        // the pipe closes with the last holder; give the reader a bounded moment, then take what it has
        let wait_until = Instant::now() + Duration::from_secs(2);
        while !captured.1.load(Ordering::SeqCst) && Instant::now() < wait_until {
            std::thread::sleep(Duration::from_millis(5));
        }
        let finished = captured.1.load(Ordering::SeqCst);
        let g = captured.0.lock().unwrap();
        RunOutcome::Exited {
            code,
            stdout: g.0.clone(),
            stdout_truncated: g.1 || !finished,
        }
    }
}

impl ProcessRunner {
    /// Stop the container by name. Ok only when the stop program ran and exited 0 within ten seconds.
    fn stop_container(&self, name: &str) -> Result<(), String> {
        let argv = kill_argv(name).map_err(|r| format!("no stop argv: {}", r.0))?;
        let mut c = Command::new(&self.stop_program)
            .args(&argv)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .map_err(|e| format!("the stop program could not start: {e}"))?;
        let until = Instant::now() + Duration::from_secs(10);
        while Instant::now() < until {
            match c.try_wait() {
                Ok(Some(status)) if status.success() => return Ok(()),
                Ok(Some(status)) => return Err(format!("the stop program failed: {status}")),
                Ok(None) => {}
                Err(e) => return Err(format!("waiting for the stop program failed: {e}")),
            }
            std::thread::sleep(Duration::from_millis(10));
        }
        let _ = c.kill(); // a process this function started
        let _ = c.wait();
        Err("the stop program did not finish in 10 s".into())
    }
}

extern "C" {
    fn kill(pid: i32, sig: i32) -> i32;
}

/// SIGKILL to the process group this runner's child leads (and only that group: the id came from `Child::id`).
fn kill_group(pgid: i32) {
    const SIGKILL: i32 = 9;
    if pgid > 1 {
        // SAFETY: plain system call with integer arguments; the negative pid addresses the group we created with
        // `process_group(0)`.
        unsafe {
            kill(-pgid, SIGKILL);
        }
    }
}
