//! Spike 4 (throwaway): drive the Lean REPL from Rust over stdio, std + serde_json only.
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::mpsc::{channel, Receiver};
use std::thread;
use std::time::{Duration, Instant};

const REPL: &str = "/opt/repl/.lake/build/bin/repl";
const PROJECT: &str = "/v"; // the Mathlib project (spike 2's volume)

struct Repl { child: Child, stdin: ChildStdin, rx: Receiver<String> }

impl Repl {
    fn spawn() -> Repl {
        let mut child = Command::new("lake").args(["env", REPL]).current_dir(PROJECT)
            .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null())
            .spawn().expect("spawn repl");
        let stdin = child.stdin.take().unwrap();
        let stdout = child.stdout.take().unwrap();
        let (tx, rx) = channel();
        // Reader thread: responses are JSON objects separated by a blank line.
        thread::spawn(move || {
            let mut buf = String::new();
            for line in BufReader::new(stdout).lines() {
                let Ok(line) = line else { break };
                if line.trim().is_empty() {
                    if !buf.trim().is_empty() { let _ = tx.send(std::mem::take(&mut buf)); }
                } else { buf.push_str(&line); buf.push('\n'); }
            }
            if !buf.trim().is_empty() { let _ = tx.send(buf); }
        });
        Repl { child, stdin, rx }
    }
    /// Send one command; wait up to `timeout`. None = timed out (caller decides to kill).
    fn send(&mut self, cmd: &Value, timeout: Duration) -> Option<Value> {
        writeln!(self.stdin, "{}\n", cmd).ok()?;
        self.stdin.flush().ok()?;
        let s = self.rx.recv_timeout(timeout).ok()?;
        Some(serde_json::from_str(&s).unwrap_or_else(|e| json!({"unparsed": s, "err": e.to_string()})))
    }
    fn rss_mb(&self) -> u64 {
        // RSS of the repl process tree: lake env execs the repl, so the pid is the repl.
        std::fs::read_to_string(format!("/proc/{}/status", self.child.id())).ok()
            .and_then(|s| s.lines().find(|l| l.starts_with("VmRSS")).map(|l| l.split_whitespace().nth(1).unwrap().parse::<u64>().unwrap() / 1024))
            .unwrap_or(0)
    }
    fn kill(mut self) { let _ = self.child.kill(); let _ = self.child.wait(); }
}

fn timed<T>(label: &str, f: impl FnOnce() -> T) -> T {
    let t = Instant::now(); let r = f();
    println!("[{:>6.2}s] {}", t.elapsed().as_secs_f64(), label); r
}
fn brief(v: &Option<Value>) -> String {
    let s = match v { Some(v) => v.to_string(), None => "TIMEOUT".into() };
    if s.len() > 220 { format!("{}… ({} bytes)", &s[..220], s.len()) } else { s }
}

fn pss_mb(pid: u32) -> u64 {
    std::fs::read_to_string(format!("/proc/{}/smaps_rollup", pid)).ok()
        .and_then(|s| s.lines().find(|l| l.starts_with("Pss:")).map(|l| l.split_whitespace().nth(1).unwrap().parse::<u64>().unwrap() / 1024))
        .unwrap_or(0)
}

fn main() {
    let long = Duration::from_secs(300);
    let hdr = json!({"cmd": "import Mathlib.Tactic.Ring\nimport Mathlib.Data.Real.Basic"});
    let mut r = Repl::spawn();
    timed("import header", || r.send(&hdr, long));

    // A genuine runaway: an infinite loop in #eval. Lean's heartbeat limit does not stop #eval.
    let v = timed("define a non-terminating function", || r.send(&json!({"cmd": "partial def spin (n : Nat) : Nat := spin (n + 1)", "env": 0}), long));
    println!("   {}", brief(&v));
    let v = timed("#eval spin 0 with a 5 s timeout", || r.send(&json!({"cmd": "#eval spin 0", "env": 1}), Duration::from_secs(5)));
    println!("   {}", brief(&v));
    if v.is_none() {
        timed("kill the stuck REPL", || r.kill());
        r = timed("respawn + re-import", || { let mut n = Repl::spawn(); n.send(&hdr, long); n });
    }
    // An elaboration runaway that Lean's own heartbeat limit does stop.
    let v = timed("elaboration bounded by maxHeartbeats 20000", || r.send(&json!({"cmd": "set_option maxHeartbeats 300 in\nexample (a b c d : ℝ) : (a+b+c+d)^6 = (d+c+b+a)^6 := by ring", "env": 0}), long));
    println!("   {}", brief(&v));

    // Malformed input: does the REPL survive?
    writeln!(r.stdin, "{{not json\n").unwrap(); r.stdin.flush().unwrap();
    let v = r.rx.recv_timeout(Duration::from_secs(5)).ok();
    println!("   malformed input -> {:?}", v.map(|s| s.chars().take(160).collect::<String>()));
    let v = timed("still alive after malformed input?", || r.send(&json!({"cmd": "#check Nat", "env": 0}), Duration::from_secs(10)));
    println!("   {}  exited={:?}", brief(&v), r.child.try_wait().ok().flatten());
    if v.is_none() { r.kill(); r = Repl::spawn(); r.send(&hdr, long); }

    // Memory: RSS vs PSS (proportional, sharing mmapped .olean pages) for 3 REPLs on one header.
    let mut more: Vec<Repl> = (0..2).map(|_| Repl::spawn()).collect();
    for m in more.iter_mut() { m.send(&hdr, long); }
    let pids: Vec<u32> = std::iter::once(r.child.id()).chain(more.iter().map(|m| m.child.id())).collect();
    for p in &pids { println!("   pid {} rss={} MB pss={} MB", p, std::fs::read_to_string(format!("/proc/{}/status", p)).unwrap().lines().find(|l| l.starts_with("VmRSS")).unwrap().split_whitespace().nth(1).unwrap().parse::<u64>().unwrap()/1024, pss_mb(*p)); }
    for m in more { m.kill(); }
    r.kill();
}
