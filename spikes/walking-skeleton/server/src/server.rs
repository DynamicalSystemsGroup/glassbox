//! THROWAWAY SPIKE (S0/WP7-U2): the MCP server. Standard MCP over stdio (newline-delimited JSON-RPC 2.0): `initialize`, `ping`,
//! `tools/list`, `tools/call` of one tool `check`, and the client's `notifications/cancelled`. Progress is sent as
//! `notifications/progress` when the client gave a `progressToken`.
//!
//! What `check` does: it sends the client's `claim` text to the REPL pool under the `header` key (one pool thread per key: a slow
//! key never blocks another) and passes the REPL's reply text through unread; if a worker is configured it then sends that reply
//! to the worker as the artefact and passes the worker's reflection body through unread. Both arrive as text items of the tool
//! result. The server's own request id is on every call (`_meta` `glassbox/request_id`, and in every event). Every fault
//! (timeout, cancel, crash, malformed or wrong-shaped worker reply, spawn) is a `no_result` with a fixed cause label.
//!
//! The server never reads, compares, maps or writes a status value or label: it has no status type, no status word and no
//! branch on the content of a reply. It branches on JSON-RPC method names, frame types and request ids only.

use crate::events::Events;
use crate::json::{quote, Json};
use crate::transport::{Fault, Transport, WorkerConfig};
use glassbox_pool::{Cancel, Config as PoolConfig, Pool, PoolError, Reply};
use std::collections::HashMap;
use std::io::{self, BufRead, Write};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::{Arc, Mutex, MutexGuard};
use std::thread::{self, JoinHandle};
use std::time::Duration;

pub struct Config {
    pub repl: PoolConfig,
    pub worker: Option<WorkerConfig>,
    pub repl_timeout: Duration,
    pub worker_timeout: Duration,
    pub default_header: String,
}

fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

/// One call for a key's pool thread.
struct Job {
    rid: u64,
    cmd: String,
    timeout: Duration,
    cancel: Cancel,
    on_line: Box<dyn FnMut(&str) + Send>,
    done: Sender<Result<Reply, PoolError>>,
}

/// One pool thread per key. Each thread owns a `Pool` that only ever holds its own key, so a call that takes long (or a timeout
/// kill and respawn) on one key stops nothing on another. Calls on one key are served in order, as the REPL answers one request
/// at a time. The pool's events are copied into the server's log with the request id of the call that met them.
struct KeyedPools {
    cfg: PoolConfig,
    events: Events,
    senders: Mutex<HashMap<String, Sender<Job>>>,
    threads: Mutex<Vec<JoinHandle<()>>>,
}

impl KeyedPools {
    fn new(cfg: PoolConfig, events: Events) -> KeyedPools {
        KeyedPools { cfg, events, senders: Mutex::new(HashMap::new()), threads: Mutex::new(Vec::new()) }
    }

    fn submit(&self, key: &str, job: Job) {
        let mut senders = lock(&self.senders);
        let tx = senders.entry(key.to_string()).or_insert_with(|| {
            let (tx, rx) = channel::<Job>();
            let (cfg, events, key) = (self.cfg.clone(), self.events.clone(), key.to_string());
            lock(&self.threads).push(thread::spawn(move || pool_thread(cfg, events, key, rx)));
            tx
        });
        let _ = tx.send(job);
    }

    fn shutdown(&self) {
        lock(&self.senders).clear(); // each thread's queue closes, it finishes its call and drops its pool (which kills the REPL)
        for h in lock(&self.threads).drain(..) {
            let _ = h.join();
        }
    }
}

fn pool_thread(cfg: PoolConfig, events: Events, key: String, rx: Receiver<Job>) {
    let mut pool = Pool::new(cfg);
    let mut seen = 0;
    for mut job in rx {
        let result = if job.cancel.0.load(Ordering::SeqCst) {
            Err(PoolError::Cancelled) // cancelled while it waited its turn on this key
        } else {
            pool.call_with(&key, &job.cmd, job.timeout, &job.cancel, &mut *job.on_line)
        };
        let all = pool.events();
        for e in &all[seen..] {
            events.push(job.rid, e.kind, format!("key {key:?}: {}", e.detail));
        }
        seen = all.len();
        let _ = job.done.send(result);
    }
}

type Out = Arc<Mutex<Box<dyn Write + Send>>>;

struct Server {
    cfg: Config,
    events: Events,
    pools: KeyedPools,
    transport: Option<Transport>,
    inflight: Mutex<HashMap<String, Cancel>>,
    out: Out,
}

/// Sends a call's progress notifications: one per REPL line or worker chunk, as it arrives.
#[derive(Clone)]
struct Notifier {
    srv: Arc<Server>,
    token: Option<Json>,
    n: Arc<AtomicU64>,
}

impl Notifier {
    fn line(&self, text: &str) {
        if let Some(t) = &self.token {
            let n = self.n.fetch_add(1, Ordering::SeqCst) + 1;
            self.srv.send(&format!(
                "{{\"jsonrpc\":\"2.0\",\"method\":\"notifications/progress\",\"params\":{{\"progressToken\":{},\"progress\":{n},\"message\":{}}}}}",
                t.to_json(),
                quote(text)
            ));
        }
    }
}

const TOOLS: &str = "{\"tools\":[{\"name\":\"check\",\"description\":\"Send a claim to Lean through the REPL pool and return Lean's reply text unchanged, with the worker's reflection text if a worker is attached. The server decides no status: a fault is a no_result with a cause.\",\"inputSchema\":{\"type\":\"object\",\"properties\":{\"header\":{\"type\":\"string\",\"description\":\"the import header, which is also the pool key\"},\"claim\":{\"type\":\"string\",\"description\":\"the Lean text to send\"}},\"required\":[\"claim\"]}}]}";

/// The client's JSON-RPC id as the key of the cancellations table.
fn id_key(id: &Json) -> String {
    id.to_json()
}

impl Server {
    fn send(&self, msg: &str) {
        let mut o = lock(&self.out);
        let _ = writeln!(o, "{msg}");
        let _ = o.flush();
    }

    fn respond(&self, id: &Json, result: &str) {
        self.send(&format!("{{\"jsonrpc\":\"2.0\",\"id\":{},\"result\":{result}}}", id.to_json()));
    }

    fn error(&self, id: &Json, code: i64, message: &str) {
        self.send(&format!("{{\"jsonrpc\":\"2.0\",\"id\":{},\"error\":{{\"code\":{code},\"message\":{}}}}}", id.to_json(), quote(message)));
    }

    fn cancel_from(&self, params: Option<&Json>) {
        let Some(id) = params.and_then(|p| p.get("requestId")) else { return };
        match lock(&self.inflight).get(&id_key(id)) {
            Some(c) => c.cancel(),
            None => self.events.push(0, "cancel-ignored", format!("no call in flight with client id {}", id.to_json())),
        }
    }

    /// A call that ends without a result: the text a client sees names the cause and nothing else.
    fn no_result(&self, id: &Json, rid: u64, stage: &str, fault: &Fault) {
        let cause = fault.cause();
        self.events.push(rid, "no_result", format!("stage {stage}, cause {cause}, detail {fault:?}"));
        self.release(id);
        self.respond(
            id,
            &format!(
                "{{\"content\":[{{\"type\":\"text\",\"text\":\"no_result (cause: {cause})\"}}],\"structuredContent\":{{\"no_result\":{{\"cause\":\"{cause}\",\"stage\":\"{stage}\"}}}},\"isError\":true,\"_meta\":{{\"glassbox/request_id\":{rid}}}}}"
            ),
        );
    }

    fn handle_call(self: Arc<Self>, id: Json, rid: u64, cancel: Cancel, params: Json) {
        self.run_call(&id, rid, &cancel, &params);
    }

    /// Forget a call's cancel token. Every way a call ends does this BEFORE it writes its reply: a client may reuse the id as soon
    /// as it has the reply, and a release after the reply could remove the new call's token.
    fn release(&self, id: &Json) {
        lock(&self.inflight).remove(&id_key(id));
    }

    fn run_call(self: &Arc<Self>, id: &Json, rid: u64, cancel: &Cancel, params: &Json) {
        let args = params.get("arguments");
        if params.get("name").and_then(Json::as_str) != Some("check") {
            self.release(id);
            return self.error(id, -32602, "no such tool");
        }
        let Some(claim) = args.and_then(|a| a.get("claim")).and_then(Json::as_str) else {
            self.release(id);
            return self.error(id, -32602, "the tool `check` needs a string argument `claim`");
        };
        let header = args.and_then(|a| a.get("header")).and_then(Json::as_str).unwrap_or(&self.cfg.default_header).to_string();
        let notifier = Notifier {
            srv: self.clone(),
            token: params.get("_meta").and_then(|m| m.get("progressToken")).cloned(),
            n: Arc::new(AtomicU64::new(0)),
        };
        self.events.push(rid, "request", format!("client id {}, key {header:?}", id.to_json()));

        // The REPL, through the pool thread of this header.
        let (done_tx, done_rx) = channel();
        let n2 = notifier.clone();
        self.pools.submit(
            &header,
            Job {
                rid,
                cmd: claim.to_string(),
                timeout: self.cfg.repl_timeout,
                cancel: cancel.clone(),
                on_line: Box::new(move |l| n2.line(l)),
                done: done_tx,
            },
        );
        let reply = match done_rx.recv() {
            Ok(Ok(r)) => r.text,
            Ok(Err(e)) => {
                let fault = match e {
                    PoolError::Timeout => Fault::Timeout,
                    PoolError::Cancelled => Fault::Cancelled,
                    PoolError::Crashed(t) => Fault::Crashed(t),
                    PoolError::Spawn(t) => Fault::Spawn(t),
                };
                return self.no_result(id, rid, "repl", &fault);
            }
            Err(_) => return self.no_result(id, rid, "repl", &Fault::Crashed("the pool thread is gone".into())),
        };

        // The worker, over the transport, when one is attached.
        let mut content = format!("{{\"type\":\"text\",\"text\":{}}}", quote(&reply));
        if let Some(t) = &self.transport {
            match t.request(rid, &reply, self.cfg.worker_timeout, cancel, &mut |c| notifier.line(c)) {
                Ok(body) => content.push_str(&format!(",{{\"type\":\"text\",\"text\":{}}}", quote(&body))),
                Err(f) => return self.no_result(id, rid, "worker", &f),
            }
        }
        self.events.push(rid, "done", "the reply was passed through unread");
        self.release(id);
        self.respond(id, &format!("{{\"content\":[{content}],\"isError\":false,\"_meta\":{{\"glassbox/request_id\":{rid}}}}}"));
    }

    /// One line from the client. `tools/call` runs on its own thread so one connection can have several calls in flight.
    fn dispatch(self: &Arc<Self>, line: &str, next_rid: &mut u64, handlers: &mut Vec<JoinHandle<()>>) {
        let msg = match Json::parse(line) {
            Ok(m) => m,
            Err(e) => return self.error(&Json::Null, -32700, &format!("parse error: {e}")),
        };
        let id = msg.get("id").cloned();
        let Some(method) = msg.get("method").and_then(Json::as_str) else {
            if let Some(id) = id {
                self.error(&id, -32600, "a request needs a `method`");
            }
            return; // a response from the client: nothing is waiting for one
        };
        let Some(id) = id else {
            if method == "notifications/cancelled" {
                self.cancel_from(msg.get("params"));
            }
            return; // every other notification is ignored
        };
        match method {
            "initialize" => {
                let version = msg.get("params").and_then(|p| p.get("protocolVersion")).and_then(Json::as_str).unwrap_or("2025-03-26");
                self.respond(
                    &id,
                    &format!(
                        "{{\"protocolVersion\":{},\"capabilities\":{{\"tools\":{{}}}},\"serverInfo\":{{\"name\":\"glassbox-walking-skeleton\",\"version\":\"0.0.0\"}}}}",
                        quote(version)
                    ),
                );
            }
            "ping" => self.respond(&id, "{}"),
            "tools/list" => self.respond(&id, TOOLS),
            "tools/call" => {
                // The server's own request id and the call's cancel token are made here, in arrival order, before the thread starts.
                let rid = *next_rid;
                *next_rid += 1;
                let cancel = Cancel::new();
                lock(&self.inflight).insert(id_key(&id), cancel.clone());
                let params = msg.get("params").cloned().unwrap_or(Json::Null);
                let me = self.clone();
                handlers.retain(|h| !h.is_finished());
                handlers.push(thread::spawn(move || me.handle_call(id, rid, cancel, params)));
            }
            other => self.error(&id, -32601, &format!("method not found: {other}")),
        }
    }
}

/// Serve one MCP connection until `input` ends. Closing the input is the client going away: calls in flight are cancelled, the
/// pool threads end (which kills every REPL) and the worker is killed.
pub fn serve(cfg: Config, events: Events, input: impl BufRead, output: Box<dyn Write + Send>) -> io::Result<()> {
    let transport = cfg.worker.clone().map(|w| Transport::new(w, events.clone()));
    let srv = Arc::new(Server {
        pools: KeyedPools::new(cfg.repl.clone(), events.clone()),
        transport,
        events,
        inflight: Mutex::new(HashMap::new()),
        out: Arc::new(Mutex::new(output)),
        cfg,
    });
    let mut handlers: Vec<JoinHandle<()>> = Vec::new();
    let mut next_rid = 1u64;
    // Read BYTES: a line that is not UTF-8 is a parse error for that line, not the end of the connection. A read error ends the
    // loop, and the cleanup below runs on every way out of it.
    let mut input = input;
    let mut read_error: Option<io::Error> = None;
    loop {
        let mut buf = Vec::new();
        match input.read_until(b'\n', &mut buf) {
            Ok(0) => break,
            Ok(_) => match String::from_utf8(buf) {
                Ok(line) => {
                    if !line.trim().is_empty() {
                        srv.dispatch(&line, &mut next_rid, &mut handlers);
                    }
                }
                Err(_) => srv.error(&Json::Null, -32700, "parse error: the line is not valid UTF-8"),
            },
            Err(e) => {
                read_error = Some(e);
                break;
            }
        }
    }
    for c in lock(&srv.inflight).values() {
        c.cancel();
    }
    for h in handlers {
        let _ = h.join();
    }
    srv.pools.shutdown();
    if let Some(t) = &srv.transport {
        t.shutdown();
    }
    match read_error {
        Some(e) => Err(e),
        None => Ok(()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// An output that, the moment a reply for client id 5 is written, looks at the cancellation table.
    struct Probe {
        srv: Arc<Mutex<Option<Arc<Server>>>>,
        seen: Arc<Mutex<Vec<(bool, String)>>>,
    }

    type Cell = Arc<Mutex<Option<Arc<Server>>>>;
    type Seen = Arc<Mutex<Vec<(bool, String)>>>;

    fn repl_config(program: &str, args: &[&str]) -> PoolConfig {
        PoolConfig {
            program: program.into(),
            args: args.iter().map(|a| a.to_string()).collect(),
            cwd: None,
            max_uses: 100,
            startup_timeout: Duration::from_secs(10),
        }
    }

    /// A server whose output is a `Probe`, over the REPL described by `repl`.
    fn probe_server(repl: PoolConfig) -> (Arc<Server>, Cell, Seen) {
        let cell: Cell = Arc::new(Mutex::new(None));
        let seen: Seen = Arc::new(Mutex::new(Vec::new()));
        let cfg = Config {
            repl,
            worker: None,
            repl_timeout: Duration::from_secs(60),
            worker_timeout: Duration::from_secs(60),
            default_header: "h".into(),
        };
        let events = Events::new(false);
        let srv = Arc::new(Server {
            pools: KeyedPools::new(cfg.repl.clone(), events.clone()),
            transport: None,
            events,
            inflight: Mutex::new(HashMap::new()),
            out: Arc::new(Mutex::new(Box::new(Probe { srv: cell.clone(), seen: seen.clone() }))),
            cfg,
        });
        *lock(&cell) = Some(srv.clone());
        (srv, cell, seen)
    }

    /// A shell REPL that speaks the pinned REPL's framing: it answers the header, then reads one request and either answers it
    /// or never does. A stand-in for the pool's provider, in a unit test, where the stub binaries do not exist.
    const SH_REPL_ANSWERS: &str = "read a; read b; echo '{\"env\": 0}'; echo; read c; read d; echo 'REPL-REPLY'; echo; sleep 3600";
    const SH_REPL_HANGS: &str = "read a; read b; echo '{\"env\": 0}'; echo; read c; read d; sleep 3600";

    /// Pids of the shell REPLs that are direct children of this test process, by `ps`.
    fn my_children() -> Vec<u32> {
        let out = std::process::Command::new("ps").args(["-e", "-o", "pid=,ppid=,comm="]).output().expect("ps");
        let me = std::process::id();
        String::from_utf8_lossy(&out.stdout)
            .lines()
            .filter_map(|l| {
                let f: Vec<&str> = l.split_whitespace().collect();
                // `ps` itself is a child of this process while it runs, so only the shells count
                match (f.first().and_then(|x| x.parse::<u32>().ok()), f.get(1).and_then(|x| x.parse::<u32>().ok()), f.get(2)) {
                    (Some(p), Some(pp), Some(&"sh")) if pp == me => Some(p),
                    _ => None,
                }
            })
            .collect()
    }

    fn gone(pid: u32) -> bool {
        for _ in 0..50 {
            let out = std::process::Command::new("ps").args(["-o", "stat=", "-p", &pid.to_string()]).output().expect("ps");
            let stat = String::from_utf8_lossy(&out.stdout).trim().to_string();
            if stat.is_empty() || stat.starts_with('Z') {
                return true;
            }
            std::thread::sleep(Duration::from_millis(100));
        }
        false
    }

    /// A reader that gives one line and then, after a pause (so the call it carried is in flight), a read error.
    struct ErrAfter {
        data: Vec<u8>,
        pos: usize,
        children_at_error: Arc<Mutex<Vec<u32>>>,
    }

    impl io::Read for ErrAfter {
        fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
            let avail = self.fill_buf()?;
            let n = avail.len().min(buf.len());
            buf[..n].copy_from_slice(&avail[..n]);
            self.consume(n);
            Ok(n)
        }
    }

    impl BufRead for ErrAfter {
        fn fill_buf(&mut self) -> io::Result<&[u8]> {
            if self.pos < self.data.len() {
                return Ok(&self.data[self.pos..]);
            }
            std::thread::sleep(Duration::from_millis(1500));
            *lock(&self.children_at_error) = my_children();
            Err(io::Error::other("the client's pipe broke"))
        }
        fn consume(&mut self, n: usize) {
            self.pos += n;
        }
    }

    struct Sink(Arc<Mutex<Vec<u8>>>);

    impl Write for Sink {
        fn write(&mut self, b: &[u8]) -> io::Result<usize> {
            lock(&self.0).extend_from_slice(b);
            Ok(b.len())
        }
        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }

    /// A: F1's read-error path. The connection breaks while a call is in flight on a REPL that never answers: `serve` must still
    /// cancel it, end the REPL (by its pid) and then return the error.
    #[test]
    fn a_read_error_still_cancels_the_call_and_ends_the_repl() {
        let children = Arc::new(Mutex::new(Vec::new()));
        let line = "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"tools/call\",\"params\":{\"name\":\"check\",\"arguments\":{\"claim\":\"x\"}}}\n";
        let input = ErrAfter { data: line.as_bytes().to_vec(), pos: 0, children_at_error: children.clone() };
        let sink = Arc::new(Mutex::new(Vec::<u8>::new()));
        let cfg = Config {
            repl: repl_config("sh", &["-c", SH_REPL_HANGS]),
            worker: None,
            repl_timeout: Duration::from_secs(60),
            worker_timeout: Duration::from_secs(60),
            default_header: "h".into(),
        };
        let r = serve(cfg, Events::new(false), input, Box::new(Sink(sink.clone())));
        assert!(r.is_err(), "a read error is returned");
        let pids = lock(&children).clone();
        assert_eq!(pids.len(), 1, "one REPL was running for the hung call when the read broke: {pids:?}");
        assert!(gone(pids[0]), "the REPL (pid {}) outlived `serve`: the read-error path skipped the cleanup", pids[0]);
        let out = String::from_utf8_lossy(&lock(&sink)).to_string();
        assert!(out.contains("\"cause\":\"cancelled\""), "the call in flight was cancelled and answered: {out}");
    }

    impl Write for Probe {
        fn write(&mut self, b: &[u8]) -> io::Result<usize> {
            let s = String::from_utf8_lossy(b);
            if s.contains("\"id\":5") {
                if let Some(srv) = lock(&self.srv).as_ref() {
                    let present = lock(&srv.inflight).contains_key("5");
                    lock(&self.seen).push((present, s.to_string()));
                }
            }
            Ok(b.len())
        }
        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }

    /// F5. A call's entry in the cancellation table is gone BEFORE its reply is written, on every way a call can end, so a client
    /// that reuses the id on seeing the reply cannot have its new call's token removed by the old call's cleanup.
    #[test]
    fn the_cancellation_entry_is_released_before_the_reply_is_written() {
        let (srv, srv_cell, seen) = probe_server(repl_config("/nonexistent/repl", &[]));
        let mut handlers = Vec::new();
        let mut rid = 1;
        // a call that ends in an error (no `claim`) and one that ends in a no_result (the REPL cannot be started)
        for line in [
            r#"{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"check","arguments":{}}}"#,
            r#"{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"check","arguments":{"claim":"x"}}}"#,
        ] {
            srv.dispatch(line, &mut rid, &mut handlers);
            for h in handlers.drain(..) {
                h.join().unwrap();
            }
        }
        let seen = lock(&seen).clone();
        assert!(!seen.is_empty(), "no reply for id 5 was written");
        assert!(seen.iter().all(|(present, _)| !present), "a reply was written while its id was still in the cancellation table: {seen:?}");
        *lock(&srv_cell) = None; // break the cycle
        srv.pools.shutdown();
    }

    /// B. The same for a call that SUCCEEDS, over a shell REPL that answers: the success path releases the id before it replies.
    #[test]
    fn the_cancellation_entry_is_released_before_a_success_reply_is_written() {
        let (srv, srv_cell, seen) = probe_server(repl_config("sh", &["-c", SH_REPL_ANSWERS]));
        let mut handlers = Vec::new();
        let mut rid = 1;
        srv.dispatch(
            r#"{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"check","arguments":{"claim":"x"}}}"#,
            &mut rid,
            &mut handlers,
        );
        for h in handlers.drain(..) {
            h.join().unwrap();
        }
        let seen = lock(&seen).clone();
        assert!(seen.iter().any(|(_, text)| text.contains("\"isError\":false") && text.contains("REPL-REPLY")), "no success reply for id 5: {seen:?}");
        assert!(seen.iter().all(|(present, _)| !present), "a success reply was written while its id was still in the table: {seen:?}");
        *lock(&srv_cell) = None;
        srv.pools.shutdown();
    }
}
