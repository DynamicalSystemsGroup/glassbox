//! THROWAWAY SPIKE (S0/WP7-U2): a test MCP client. It starts the server binary on pipes and records every message it sends back
//! WITH the time it arrived, so a test can say a streamed line arrived before the reply finished, not only what the text joined to.
//! This is test code: it is the one place that names status words, to check that none is rendered.

#![allow(dead_code)]

use glassbox_server::json::{quote, Json};
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::{Arc, Condvar, Mutex};
use std::thread;
use std::time::{Duration, Instant};

pub const REPL: &str = env!("CARGO_BIN_EXE_stub_repl");
pub const WORKER: &str = env!("CARGO_BIN_EXE_stub_worker");
const SERVER: &str = env!("CARGO_BIN_EXE_glassbox-server");

#[derive(Clone, Debug)]
pub struct Ev {
    pub rid: u64,
    pub kind: String,
    pub detail: String,
}

#[derive(Default, Clone)]
pub struct Opts {
    pub repl_args: Vec<String>,
    /// Use the image's real pinned REPL (through the pool's default configuration) instead of the stand-in.
    pub real_repl: bool,
    pub worker: bool,
    pub worker_args: Vec<String>,
    pub max_uses: Option<u32>,
    pub repl_timeout_ms: Option<u64>,
    pub worker_timeout_ms: Option<u64>,
}

type Inbox = Arc<(Mutex<Vec<(Instant, Json)>>, Condvar)>;

pub struct Srv {
    child: Child,
    stdin: Option<ChildStdin>,
    inbox: Inbox,
    events: Arc<Mutex<Vec<Ev>>>,
    pub started: Instant,
}

impl Srv {
    pub fn start(o: Opts) -> Srv {
        let mut c = Command::new(SERVER);
        if !o.real_repl {
            c.args(["--repl-program", REPL]);
            for a in &o.repl_args {
                c.args(["--repl-arg", a]);
            }
        }
        if o.worker {
            c.args(["--worker-program", WORKER]);
            for a in &o.worker_args {
                c.args(["--worker-arg", a]);
            }
        }
        if let Some(n) = o.max_uses {
            c.args(["--max-uses", &n.to_string()]);
        }
        if let Some(n) = o.repl_timeout_ms {
            c.args(["--repl-timeout-ms", &n.to_string()]);
        }
        if let Some(n) = o.worker_timeout_ms {
            c.args(["--worker-timeout-ms", &n.to_string()]);
        }
        c.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped());
        let mut child = c.spawn().expect("start the server binary");
        let stdin = child.stdin.take();
        let out = child.stdout.take().unwrap();
        let err = child.stderr.take().unwrap();
        let inbox: Inbox = Arc::new((Mutex::new(Vec::new()), Condvar::new()));
        let ib = inbox.clone();
        thread::spawn(move || {
            for line in BufReader::new(out).lines() {
                let Ok(line) = line else { break };
                let at = Instant::now();
                let msg = Json::parse(&line).unwrap_or_else(|e| panic!("the server wrote a line that is not JSON ({e}): {line:?}"));
                ib.0.lock().unwrap().push((at, msg));
                ib.1.notify_all();
            }
        });
        let events = Arc::new(Mutex::new(Vec::new()));
        let ev = events.clone();
        thread::spawn(move || {
            for line in BufReader::new(err).lines() {
                let Ok(line) = line else { break };
                let mut p = line.splitn(4, '\t');
                if p.next() == Some("EVENT") {
                    let rid = p.next().and_then(|r| r.parse().ok()).unwrap_or(0);
                    let kind = p.next().unwrap_or("").to_string();
                    let detail = p.next().unwrap_or("").to_string();
                    ev.lock().unwrap().push(Ev { rid, kind, detail });
                } else {
                    eprintln!("server stderr: {line}");
                }
            }
        });
        let mut s = Srv { child, stdin, inbox, events, started: Instant::now() };
        s.send("{\"jsonrpc\":\"2.0\",\"id\":\"init\",\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"2025-03-26\",\"capabilities\":{},\"clientInfo\":{\"name\":\"t\",\"version\":\"0\"}}}");
        let init = Json::Str("init".into());
        let mut answered = false;
        for _ in 0..100 {
            if s.wait_response(&init, Duration::from_millis(100)).is_some() {
                answered = true;
                break;
            }
            if let Ok(Some(st)) = s.child.try_wait() {
                thread::sleep(Duration::from_millis(100)); // let the stderr reader print the server's last words
                panic!("the server exited ({st}) before it answered initialize");
            }
        }
        assert!(answered, "the server did not answer initialize within 10 s");
        s.send("{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}");
        s
    }

    pub fn send(&mut self, line: &str) {
        let si = self.stdin.as_mut().expect("stdin open");
        writeln!(si, "{line}").unwrap();
        si.flush().unwrap();
    }

    /// Send a `tools/call` of the tool `check`; `token` asks for progress notifications.
    pub fn call(&mut self, id: u64, header: &str, claim: &str, token: Option<&str>) {
        let meta = token.map(|t| format!(",\"_meta\":{{\"progressToken\":{}}}", quote(t))).unwrap_or_default();
        self.send(&format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"method\":\"tools/call\",\"params\":{{\"name\":\"check\",\"arguments\":{{\"header\":{},\"claim\":{}}}{meta}}}}}",
            quote(header),
            quote(claim)
        ));
    }

    /// The pids of the server's direct children (the REPLs it started), by `ps`; polls up to `timeout` for at least one.
    pub fn children(&self, timeout: Duration) -> Vec<u32> {
        let me = self.child.id();
        let deadline = Instant::now() + timeout;
        loop {
            let out = Command::new("ps").args(["-e", "-o", "pid=,ppid="]).output().expect("ps");
            let kids: Vec<u32> = String::from_utf8_lossy(&out.stdout)
                .lines()
                .filter_map(|l| {
                    let mut f = l.split_whitespace().map(|x| x.parse::<u32>().ok());
                    match (f.next().flatten(), f.next().flatten()) {
                        (Some(p), Some(pp)) if pp == me => Some(p),
                        _ => None,
                    }
                })
                .collect();
            if !kids.is_empty() || Instant::now() >= deadline {
                return kids;
            }
            thread::sleep(Duration::from_millis(50));
        }
    }

    /// Send raw bytes as one line (they need not be UTF-8).
    pub fn send_raw(&mut self, bytes: &[u8]) {
        let si = self.stdin.as_mut().expect("stdin open");
        si.write_all(bytes).unwrap();
        si.write_all(b"\n").unwrap();
        si.flush().unwrap();
    }

    /// The client goes away.
    pub fn close_stdin(&mut self) {
        drop(self.stdin.take());
    }

    /// Wait for the server process to exit; its status.
    pub fn wait_exit(&mut self, timeout: Duration) -> Option<std::process::ExitStatus> {
        let deadline = Instant::now() + timeout;
        loop {
            if let Ok(Some(st)) = self.child.try_wait() {
                return Some(st);
            }
            if Instant::now() >= deadline {
                return None;
            }
            thread::sleep(Duration::from_millis(20));
        }
    }

    pub fn cancel(&mut self, id: u64) {
        self.send(&format!("{{\"jsonrpc\":\"2.0\",\"method\":\"notifications/cancelled\",\"params\":{{\"requestId\":{id}}}}}"));
    }

    /// The response (result or error) for `id`, with its arrival time.
    pub fn wait_response(&self, id: &Json, timeout: Duration) -> Option<(Instant, Json)> {
        let deadline = Instant::now() + timeout;
        let (m, cv) = &*self.inbox;
        let mut g = m.lock().unwrap();
        loop {
            if let Some((t, v)) = g.iter().find(|(_, v)| v.get("id") == Some(id) && (v.get("result").is_some() || v.get("error").is_some())) {
                return Some((*t, v.clone()));
            }
            let now = Instant::now();
            if now >= deadline {
                return None;
            }
            g = cv.wait_timeout(g, deadline - now).unwrap().0;
        }
    }

    pub fn response(&self, id: u64, timeout: Duration) -> (Instant, Json) {
        self.wait_response(&Json::Num(id.to_string()), timeout).unwrap_or_else(|| panic!("no response for request {id} within {timeout:?}"))
    }

    /// Progress messages for `token` so far: (arrival, message).
    pub fn progress(&self, token: &str) -> Vec<(Instant, String)> {
        let g = self.inbox.0.lock().unwrap();
        g.iter()
            .filter(|(_, v)| {
                v.get("method").and_then(Json::as_str) == Some("notifications/progress")
                    && v.get("params").and_then(|p| p.get("progressToken")).and_then(Json::as_str) == Some(token)
            })
            .map(|(t, v)| (*t, v.get("params").unwrap().get("message").and_then(Json::as_str).unwrap_or("").to_string()))
            .collect()
    }

    /// Forget the messages received so far (a client reusing a JSON-RPC id reads only what comes after).
    pub fn clear_responses(&self) {
        self.inbox.0.lock().unwrap().clear();
    }

    pub fn events(&self) -> Vec<Ev> {
        self.events.lock().unwrap().clone()
    }

    pub fn count(&self, kind: &str) -> usize {
        self.events().iter().filter(|e| e.kind == kind).count()
    }

    /// Wait until an event of `kind` (for request `rid`, if given) exists.
    pub fn wait_event(&self, kind: &str, rid: Option<u64>, timeout: Duration) -> Option<Ev> {
        let deadline = Instant::now() + timeout;
        loop {
            if let Some(e) = self.events().into_iter().find(|e| e.kind == kind && rid.is_none_or(|r| r == e.rid)) {
                return Some(e);
            }
            if Instant::now() >= deadline {
                return None;
            }
            thread::sleep(Duration::from_millis(20));
        }
    }
}

impl Drop for Srv {
    fn drop(&mut self) {
        drop(self.stdin.take());
        for _ in 0..100 {
            if let Ok(Some(_)) = self.child.try_wait() {
                return;
            }
            thread::sleep(Duration::from_millis(50));
        }
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

/// The text items of a `tools/call` result, in order.
pub fn texts(resp: &Json) -> Vec<String> {
    resp.get("result")
        .and_then(|r| r.get("content"))
        .and_then(Json::as_arr)
        .map(|a| a.iter().filter_map(|i| i.get("text").and_then(Json::as_str).map(str::to_string)).collect())
        .unwrap_or_default()
}

/// The cause of a `no_result` reply, read from its structured content; None when the reply is not a `no_result`.
pub fn no_result_cause(resp: &Json) -> Option<String> {
    resp.get("result")?.get("structuredContent")?.get("no_result")?.get("cause")?.as_str().map(str::to_string)
}

pub fn request_id(resp: &Json) -> Option<u64> {
    resp.get("result")?.get("_meta")?.get("glassbox/request_id")?.as_u64()
}

const STATUS_WORDS: [&str; 4] = ["proved", "failed", "unknown", "open"];

/// R3: a `no_result` reply shows `no_result` and is neither proved, failed, unknown nor open, anywhere in the message and
/// with no `status` key in it. Returns the reason it is not.
pub fn check_no_result_reply(resp: &Json) -> Result<(), String> {
    let whole = resp.to_json().to_lowercase();
    if no_result_cause(resp).is_none() {
        return Err("the reply has no structured no_result with a cause".into());
    }
    if !texts(resp).iter().any(|t| t.contains("no_result")) {
        return Err("the reply text does not say no_result".into());
    }
    for w in STATUS_WORDS {
        let bytes = whole.as_bytes();
        let mut from = 0;
        while let Some(p) = whole[from..].find(w) {
            let at = from + p;
            let before = at == 0 || !bytes[at - 1].is_ascii_alphanumeric();
            let after = at + w.len() >= bytes.len() || !bytes[at + w.len()].is_ascii_alphanumeric();
            if before && after {
                return Err(format!("the reply shows the word {w:?}"));
            }
            from = at + w.len();
        }
    }
    if whole.contains("\"status\"") {
        return Err("the reply has a status key".into());
    }
    Ok(())
}
