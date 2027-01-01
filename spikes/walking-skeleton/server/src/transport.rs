//! THROWAWAY SPIKE (S0/WP7-U2): the supervised transport to the worker (the worker itself is U5's, in Python). Newline-delimited
//! JSON over the worker's pipes, each frame carrying the SERVER'S request id:
//!   server to worker  `{"type":"request","id":N,"artefact":TEXT}` and `{"type":"cancel","id":N}`
//!   worker to server  `{"type":"chunk","id":N,"text":TEXT}`, `{"type":"reply","id":N,"body":TEXT}`, `{"type":"error","id":N,"cause":TEXT}`
//! The transport routes by `type` and `id` only. A frame for an id that is not waiting (finished, cancelled, timed out) is
//! dropped and logged as `dropped-late`; it is never handed to another request. A line that is not JSON, or JSON without the
//! fields routing needs, is a fault: the worker is killed (its output can no longer be trusted) and every request waiting on it
//! gets that fault. `body`, `text` and `cause` are opaque strings: nothing here reads a status or looks inside them.
//! Supervision: the worker runs in its own process group, is started on the first request and again after any exit or kill, and
//! a timeout kills its group. A worker that exits while requests wait gives each of them `Crashed`.

use crate::events::Events;
use crate::json::{quote, Json};
use glassbox_pool::Cancel;
use std::collections::HashMap;
use std::io::{BufRead, BufReader, Write};
use std::os::unix::process::CommandExt;
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::Ordering;
use std::sync::mpsc::{channel, RecvTimeoutError, Sender};
use std::sync::{Arc, Mutex, MutexGuard};
use std::thread;
use std::time::{Duration, Instant};

#[derive(Clone, Debug)]
pub struct WorkerConfig {
    pub program: String,
    pub args: Vec<String>,
}

/// Why a request has no reply. Causes only, never a status.
#[derive(Clone, Debug, PartialEq)]
pub enum Fault {
    Timeout,
    Cancelled,
    Crashed(String),
    Spawn(String),
    Malformed(String),
    WrongShape(String),
    WorkerError(String),
}

impl Fault {
    /// The fixed label a client sees as the cause. The detail strings never reach a client.
    pub fn cause(&self) -> &'static str {
        match self {
            Fault::Timeout => "timeout",
            Fault::Cancelled => "cancelled",
            Fault::Crashed(_) => "crashed",
            Fault::Spawn(_) => "spawn",
            Fault::Malformed(_) => "malformed-reply",
            Fault::WrongShape(_) => "wrong-shape",
            Fault::WorkerError(_) => "worker-error",
        }
    }
}

enum Msg {
    Chunk(String),
    Reply(String),
    Fault(Fault),
}

struct Worker {
    child: Child,
    stdin: Arc<Mutex<ChildStdin>>,
    pid: u32,
    gen: u64,
}

#[derive(Default)]
struct State {
    worker: Option<Worker>,
    pending: HashMap<u64, Sender<Msg>>,
    gen: u64,
}

fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

/// Kill the whole process group of the worker the transport started, then reap it.
fn kill_worker(mut w: Worker) {
    let _ = Command::new("kill").args(["-KILL", "--", &format!("-{}", w.pid)]).status();
    let _ = w.child.kill();
    let _ = w.child.wait();
}

fn send_frame(stdin: &Arc<Mutex<ChildStdin>>, frame: &str) -> std::io::Result<()> {
    let mut s = lock(stdin);
    s.write_all(frame.as_bytes())?;
    s.write_all(b"\n")?;
    s.flush()
}

/// Read a worker frame by structure: its request id, the message it carries and whether it ends the request.
fn shape(v: &Json) -> Result<(u64, Msg, bool), String> {
    if !v.is_obj() {
        return Err("a frame must be a JSON object".into());
    }
    let ty = v.get("type").and_then(Json::as_str).ok_or("the frame has no string `type`")?;
    let id = v.get("id").and_then(Json::as_u64).ok_or("the frame has no numeric `id`")?;
    let field = |name: &str| v.get(name).and_then(Json::as_str).map(str::to_string).ok_or(format!("the `{ty}` frame has no string `{name}`"));
    match ty {
        "chunk" => Ok((id, Msg::Chunk(field("text")?), false)),
        "reply" => Ok((id, Msg::Reply(field("body")?), true)),
        "error" => Ok((id, Msg::Fault(Fault::WorkerError(field("cause")?)), true)),
        other => Err(format!("the frame type {other:?} is not one of chunk, reply, error")),
    }
}

#[derive(Clone)]
pub struct Transport {
    cfg: Arc<WorkerConfig>,
    state: Arc<Mutex<State>>,
    events: Events,
}

impl Transport {
    pub fn new(cfg: WorkerConfig, events: Events) -> Transport {
        Transport { cfg: Arc::new(cfg), state: Arc::new(Mutex::new(State::default())), events }
    }

    /// Start the worker if none runs. Called with the state locked.
    fn ensure_worker(&self, st: &mut State) -> Result<(), Fault> {
        if st.worker.is_some() {
            return Ok(());
        }
        let mut cmd = Command::new(&self.cfg.program);
        // The worker's stderr is discarded: the server's own stderr carries its `EVENT` lines, and a worker must not be able to
        // write lines that look like them.
        cmd.args(&self.cfg.args).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).process_group(0);
        let mut child = cmd.spawn().map_err(|e| Fault::Spawn(e.to_string()))?;
        let pid = child.id();
        let stdin = child.stdin.take().expect("piped stdin");
        let stdout = child.stdout.take().expect("piped stdout");
        st.gen += 1;
        let gen = st.gen;
        st.worker = Some(Worker { child, stdin: Arc::new(Mutex::new(stdin)), pid, gen });
        self.events.push(0, "worker-spawn", format!("pid {pid} generation {gen}"));
        let t = self.clone();
        thread::spawn(move || {
            for line in BufReader::new(stdout).lines() {
                let Ok(line) = line else { break };
                if !t.on_line(gen, &line) {
                    break;
                }
            }
            t.gone(gen);
        });
        Ok(())
    }

    /// One line from worker generation `gen`. Returns false when the worker is no longer to be read.
    fn on_line(&self, gen: u64, line: &str) -> bool {
        let parsed = match Json::parse(line) {
            Ok(v) => v,
            Err(e) => {
                self.poison(gen, Fault::Malformed(e), "malformed");
                return false;
            }
        };
        let (rid, msg, ends) = match shape(&parsed) {
            Ok(x) => x,
            Err(e) => {
                self.poison(gen, Fault::WrongShape(e), "wrong-shape");
                return false;
            }
        };
        let mut st = lock(&self.state);
        if st.worker.as_ref().map(|w| w.gen) != Some(gen) {
            return false; // a worker that was already killed or replaced
        }
        // Route by the request id. A reply that ends its request takes the route with it, so a second one for the same id finds none.
        let route = if ends { st.pending.remove(&rid) } else { st.pending.get(&rid).cloned() };
        drop(st);
        match route {
            Some(tx) => {
                let _ = tx.send(msg);
            }
            None => self.events.push(rid, "dropped-late", format!("a frame for request {rid}, which is not waiting, was dropped")),
        }
        true
    }

    /// The worker's output can no longer be trusted: kill it and give every waiting request the fault.
    fn poison(&self, gen: u64, fault: Fault, kind: &str) {
        let mut st = lock(&self.state);
        if st.worker.as_ref().map(|w| w.gen) != Some(gen) {
            return;
        }
        let w = st.worker.take().expect("checked above");
        let detail = format!("{fault:?}; killed worker pid {}", w.pid);
        kill_worker(w);
        for (_, tx) in st.pending.drain() {
            let _ = tx.send(Msg::Fault(fault.clone()));
        }
        drop(st);
        self.events.push(0, kind, detail);
    }

    /// The worker's output closed: it exited or was killed.
    fn gone(&self, gen: u64) {
        let mut st = lock(&self.state);
        if st.worker.as_ref().map(|w| w.gen) != Some(gen) {
            return;
        }
        let w = st.worker.take().expect("checked above");
        let pid = w.pid;
        kill_worker(w); // reaps it; kills anything left in its group
        let waiting = st.pending.len();
        for (_, tx) in st.pending.drain() {
            let _ = tx.send(Msg::Fault(Fault::Crashed("the worker's output closed".into())));
        }
        drop(st);
        self.events.push(0, "crash", format!("worker pid {pid} exited with {waiting} request(s) waiting"));
    }

    /// Send `artefact` to the worker as request `rid` and wait for its reply body. `on_chunk` sees each chunk as it arrives.
    /// A timeout kills the worker's group (the next request starts a new one); a cancel sends the worker a cancel frame and
    /// forgets the id, so an answer that comes later is dropped.
    pub fn request(
        &self,
        rid: u64,
        artefact: &str,
        timeout: Duration,
        cancel: &Cancel,
        on_chunk: &mut dyn FnMut(&str),
    ) -> Result<String, Fault> {
        let (tx, rx) = channel();
        let stdin = {
            let mut st = lock(&self.state);
            self.ensure_worker(&mut st)?;
            st.pending.insert(rid, tx);
            st.worker.as_ref().expect("just ensured").stdin.clone()
        };
        let frame = format!("{{\"type\":\"request\",\"id\":{rid},\"artefact\":{}}}", quote(artefact));
        if let Err(e) = send_frame(&stdin, &frame) {
            lock(&self.state).pending.remove(&rid);
            return Err(Fault::Crashed(format!("writing to the worker: {e}")));
        }
        let deadline = Instant::now() + timeout;
        loop {
            if cancel.0.load(Ordering::SeqCst) {
                lock(&self.state).pending.remove(&rid);
                let _ = send_frame(&stdin, &format!("{{\"type\":\"cancel\",\"id\":{rid}}}"));
                self.events.push(rid, "cancel", "the worker was sent a cancel frame and the request id was forgotten");
                return Err(Fault::Cancelled);
            }
            let now = Instant::now();
            if now >= deadline {
                let mut st = lock(&self.state);
                st.pending.remove(&rid);
                let pid = st.worker.as_ref().map(|w| w.pid);
                if let Some(w) = st.worker.take() {
                    kill_worker(w);
                    for (_, tx) in st.pending.drain() {
                        let _ = tx.send(Msg::Fault(Fault::Crashed("the worker was killed after another request timed out".into())));
                    }
                }
                drop(st);
                self.events.push(rid, "timeout", format!("killed worker group {}", pid.map_or("none".to_string(), |p| p.to_string())));
                return Err(Fault::Timeout);
            }
            match rx.recv_timeout((deadline - now).min(Duration::from_millis(20))) {
                Ok(Msg::Chunk(t)) => on_chunk(&t),
                Ok(Msg::Reply(body)) => return Ok(body),
                Ok(Msg::Fault(f)) => return Err(f),
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => {
                    return Err(Fault::Crashed("the route to the request was lost".into()));
                }
            }
        }
    }

    /// Kill the worker, if one runs.
    pub fn shutdown(&self) {
        let mut st = lock(&self.state);
        if let Some(w) = st.worker.take() {
            kill_worker(w);
        }
        st.pending.clear();
    }
}
