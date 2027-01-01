//! THROWAWAY SPIKE (S0/WP7-U3): the keyed REPL pool of S0/WP7-R3. Std only.
//!
//! One Lean REPL process per key (the key is the import header). The pool starts each REPL in its own process group, sends the
//! header as the first command, and then every command against that environment (the first command of a fresh REPL yields
//! environment 0). A call ends in the REPL's reply text, unchanged, or in an error: the pool never parses a reply, never reads
//! a status, and never writes one. On a timeout or a cancellation it kills the whole process group by the pid it started and
//! respawns. After `max_uses` commands a REPL is recycled. A reply from a killed REPL is dropped and logged.

use std::collections::HashMap;
use std::io::{BufRead, BufReader, Write};
use std::path::PathBuf;
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{channel, Receiver, RecvTimeoutError};
use std::sync::Arc;
use std::thread;
use std::time::{Duration, Instant};

use std::os::unix::process::CommandExt;

#[derive(Clone, Debug)]
pub struct Config {
    pub program: String,
    pub args: Vec<String>,
    pub cwd: Option<PathBuf>,
    /// Commands a REPL serves before it is recycled (killed and respawned before the next call).
    pub max_uses: u32,
    /// How long a spawn may take to import its header.
    pub startup_timeout: Duration,
}

impl Config {
    /// The pinned Lean REPL of the image, started through `lake env` in the Lake project at `cwd`.
    pub fn lean_repl(cwd: impl Into<PathBuf>, max_uses: u32) -> Config {
        Config {
            program: "lake".into(),
            args: vec!["env".into(), "/opt/repl/.lake/build/bin/repl".into()],
            cwd: Some(cwd.into()),
            max_uses,
            startup_timeout: Duration::from_secs(300),
        }
    }
}

/// Why a call has no reply. These are causes, never a status: the caller maps them to `no_result` with the cause.
#[derive(Debug)]
pub enum PoolError {
    Timeout,
    Cancelled,
    Crashed(String),
    Spawn(String),
}

/// A token the caller sets to cancel a call in flight.
#[derive(Clone, Default)]
pub struct Cancel(pub Arc<AtomicBool>);

impl Cancel {
    pub fn new() -> Cancel {
        Cancel::default()
    }
    pub fn cancel(&self) {
        self.0.store(true, Ordering::SeqCst);
    }
    fn is_set(&self) -> bool {
        self.0.load(Ordering::SeqCst)
    }
}

/// The REPL's reply text for call `id`, unchanged.
#[derive(Debug)]
pub struct Reply {
    pub id: u64,
    pub text: String,
}

#[derive(Debug, Clone)]
pub struct Event {
    pub call: u64,
    pub kind: &'static str,
    pub detail: String,
}

struct Repl {
    child: Child,
    stdin: ChildStdin,
    rx: Receiver<String>,
    pid: u32,
    uses: u32,
}

pub struct Pool {
    cfg: Config,
    repls: HashMap<String, Repl>,
    events: Vec<Event>,
    next_id: u64,
    last_respawn: Option<Duration>,
}

/// JSON string escaping for the command text (the only JSON the pool writes).
fn json_string(s: &str) -> String {
    let mut o = String::with_capacity(s.len() + 2);
    o.push('"');
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => o.push_str("\\r"),
            '\t' => o.push_str("\\t"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o.push('"');
    o
}

/// Kill the whole process group led by `pid` (the pid the pool started), then reap the child. Returns the lines the dead REPL
/// had already sent that nobody read: late replies, dropped.
fn kill_repl(mut r: Repl) -> Vec<String> {
    let _ = Command::new("kill").args(["-KILL", "--", &format!("-{}", r.pid)]).status();
    let _ = r.child.kill();
    let _ = r.child.wait();
    let mut dropped = Vec::new();
    // The reader thread ends when the pipe closes; read what it had queued until it hangs up.
    while let Ok(l) = r.rx.recv_timeout(Duration::from_millis(200)) {
        dropped.push(l);
    }
    dropped
}

/// Read one reply (lines up to a blank line) from `rx`, calling `on_line` per line.
fn read_reply(
    rx: &Receiver<String>,
    timeout: Duration,
    cancel: &Cancel,
    on_line: &mut dyn FnMut(&str),
) -> Result<String, PoolError> {
    let deadline = Instant::now() + timeout;
    let mut text = String::new();
    loop {
        if cancel.is_set() {
            return Err(PoolError::Cancelled);
        }
        let now = Instant::now();
        if now >= deadline {
            return Err(PoolError::Timeout);
        }
        match rx.recv_timeout((deadline - now).min(Duration::from_millis(20))) {
            Ok(line) => {
                if line.is_empty() {
                    if !text.is_empty() {
                        return Ok(text);
                    }
                } else {
                    on_line(&line);
                    text.push_str(&line);
                    text.push('\n');
                }
            }
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => {
                return Err(PoolError::Crashed("the REPL's output closed".into()));
            }
        }
    }
}

impl Pool {
    pub fn new(cfg: Config) -> Pool {
        Pool { cfg, repls: HashMap::new(), events: Vec::new(), next_id: 1, last_respawn: None }
    }

    /// One call, no cancellation, no streaming.
    pub fn call(&mut self, key: &str, cmd: &str, timeout: Duration) -> Result<Reply, PoolError> {
        self.call_with(key, cmd, timeout, &Cancel::new(), &mut |_| {})
    }

    /// Send `cmd` to the REPL keyed `key` (spawned on first use, with `key` as its import header) and return its reply.
    /// `on_line` sees each reply line as it arrives. A timeout or a cancel kills the REPL's process group and respawns it;
    /// a crash is respawned too; nothing is retried.
    pub fn call_with(
        &mut self,
        key: &str,
        cmd: &str,
        timeout: Duration,
        cancel: &Cancel,
        on_line: &mut dyn FnMut(&str),
    ) -> Result<Reply, PoolError> {
        let id = self.next_id;
        self.next_id += 1;
        if self.repls.get(key).is_some_and(|r| r.uses >= self.cfg.max_uses) {
            let old = self.repls.remove(key).unwrap();
            let old_pid = old.pid;
            self.drop_lines(id, kill_repl(old));
            let new = self.spawn(key)?;
            self.events.push(Event { call: id, kind: "recycle", detail: format!("pid {old_pid} -> {}", new.pid) });
            self.repls.insert(key.to_string(), new);
        }
        if !self.repls.contains_key(key) {
            let r = self.spawn(key)?;
            self.events.push(Event { call: id, kind: "spawn", detail: format!("pid {}", r.pid) });
            self.repls.insert(key.to_string(), r);
        }
        let repl = self.repls.get_mut(key).unwrap();
        let request = format!("{{\"cmd\": {}, \"env\": 0}}\n\n", json_string(cmd));
        let sent = repl.stdin.write_all(request.as_bytes()).and_then(|_| repl.stdin.flush());
        let outcome = match sent {
            Ok(()) => read_reply(&repl.rx, timeout, cancel, on_line),
            Err(e) => Err(PoolError::Crashed(format!("write to the REPL failed: {e}"))),
        };
        match outcome {
            Ok(text) => {
                repl.uses += 1;
                Ok(Reply { id, text })
            }
            Err(e) => {
                let kind = match e {
                    PoolError::Timeout => "timeout",
                    PoolError::Cancelled => "cancel",
                    _ => "crash",
                };
                let dead = self.repls.remove(key).unwrap();
                let pid = dead.pid;
                let t = Instant::now();
                self.drop_lines(id, kill_repl(dead));
                match self.spawn(key) {
                    Ok(r) => {
                        let took = t.elapsed();
                        self.last_respawn = Some(took);
                        self.events.push(Event {
                            call: id,
                            kind,
                            detail: format!("killed group {pid}, respawned as {} in {:.3}s", r.pid, took.as_secs_f64()),
                        });
                        self.repls.insert(key.to_string(), r);
                    }
                    Err(se) => {
                        self.events.push(Event { call: id, kind, detail: format!("killed group {pid}, respawn failed: {se:?}") });
                    }
                }
                Err(e)
            }
        }
    }

    fn drop_lines(&mut self, call: u64, lines: Vec<String>) {
        if lines.iter().any(|l| !l.is_empty()) {
            self.events.push(Event { call, kind: "dropped-late", detail: format!("{} line(s) from a killed REPL", lines.len()) });
        }
    }

    /// Start a REPL in its own process group and import its header (the first command; yields environment 0).
    fn spawn(&mut self, header: &str) -> Result<Repl, PoolError> {
        let mut cmd = Command::new(&self.cfg.program);
        cmd.args(&self.cfg.args).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).process_group(0);
        if let Some(d) = &self.cfg.cwd {
            cmd.current_dir(d);
        }
        let mut child = cmd.spawn().map_err(|e| PoolError::Spawn(e.to_string()))?;
        let pid = child.id();
        let stdin = child.stdin.take().unwrap();
        let stdout = child.stdout.take().unwrap();
        let (tx, rx) = channel();
        thread::spawn(move || {
            for line in BufReader::new(stdout).lines() {
                match line {
                    Ok(l) => {
                        if tx.send(l).is_err() {
                            break;
                        }
                    }
                    Err(_) => break,
                }
            }
        });
        let mut repl = Repl { child, stdin, rx, pid, uses: 0 };
        let request = format!("{{\"cmd\": {}}}\n\n", json_string(header));
        let sent = repl.stdin.write_all(request.as_bytes()).and_then(|_| repl.stdin.flush());
        let ready = match sent {
            Ok(()) => read_reply(&repl.rx, self.cfg.startup_timeout, &Cancel::new(), &mut |_| {}),
            Err(e) => Err(PoolError::Crashed(e.to_string())),
        };
        match ready {
            Ok(_) => Ok(repl),
            Err(e) => {
                kill_repl(repl);
                Err(PoolError::Spawn(format!("header import failed: {e:?}")))
            }
        }
    }

    /// Start the REPL for `key` now, if none is running; returns the time the spawn and header import took.
    pub fn prewarm(&mut self, key: &str) -> Result<Duration, PoolError> {
        if self.repls.contains_key(key) {
            return Ok(Duration::ZERO);
        }
        let t = Instant::now();
        let r = self.spawn(key)?;
        self.events.push(Event { call: 0, kind: "spawn", detail: format!("pid {}", r.pid) });
        self.repls.insert(key.to_string(), r);
        Ok(t.elapsed())
    }

    /// The pid the pool started for `key`.
    pub fn pid(&self, key: &str) -> Option<u32> {
        self.repls.get(key).map(|r| r.pid)
    }

    /// Commands served by the current REPL of `key`.
    pub fn uses(&self, key: &str) -> Option<u32> {
        self.repls.get(key).map(|r| r.uses)
    }

    pub fn events(&self) -> &[Event] {
        &self.events
    }

    /// Kill-to-ready time of the last respawn after a timeout, a cancel or a crash.
    pub fn last_respawn(&self) -> Option<Duration> {
        self.last_respawn
    }

    pub fn shutdown(&mut self) {
        for (_, r) in self.repls.drain() {
            kill_repl(r);
        }
    }
}

impl Drop for Pool {
    fn drop(&mut self) {
        self.shutdown();
    }
}
