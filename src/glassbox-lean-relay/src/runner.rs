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
    TimedOut,
    /// A cancel was seen; the process group was killed before this returned.
    Cancelled,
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
}

/// Starts `program` with `argv` in its own process group. On a timeout or a cancel it kills the group, then runs
/// `stop_program` with the policy's kill argv to remove the container the client started.
pub struct ProcessRunner {
    pub program: String,
    pub stop_program: Option<String>,
    pub max_stdout_bytes: usize,
}

impl ContainerRunner for ProcessRunner {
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
            let stop = if cancel.is_cancelled() {
                Some(RunOutcome::Cancelled)
            } else if start.elapsed() >= wall_clock {
                Some(RunOutcome::TimedOut)
            } else {
                None
            };
            if let Some(outcome) = stop {
                // the process group first, then the container the client started, then reap
                kill_group(pgid);
                self.stop_container(container_name);
                let _ = child.wait();
                let _ = reader; // detached: it ends when the pipe closes, and its bytes are dropped
                return outcome;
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
    fn stop_container(&self, name: &str) {
        let (Some(program), Ok(argv)) = (&self.stop_program, kill_argv(name)) else {
            return;
        };
        let Ok(mut c) = Command::new(program)
            .args(&argv)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
        else {
            return;
        };
        let until = Instant::now() + Duration::from_secs(10);
        while Instant::now() < until {
            if matches!(c.try_wait(), Ok(Some(_))) {
                return;
            }
            std::thread::sleep(Duration::from_millis(10));
        }
        let _ = c.kill(); // a process this function started
        let _ = c.wait();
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
