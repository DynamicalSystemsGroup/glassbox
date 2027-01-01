//! THROWAWAY SPIKE (S0/WP7-U3): the pool's behaviours of S0/WP7-R3, against the real Lean REPL (pinned, built in the image).
//! Runs inside the glassbox-skeleton container only (`run.sh pool`). The header is `import Lean`: small, so each spawn is quick.

use glassbox_pool::{Cancel, Config, Pool, PoolError};
use std::process::Command;
use std::time::{Duration, Instant};

const HEADER: &str = "import Lean";
const OTHER: &str = "import Init";
const TRIVIAL: &str = "example : 1 + 1 = 2 := rfl";
const SLOW: Duration = Duration::from_secs(60);

fn cwd() -> String {
    std::env::var("GLASSBOX_POOL_CWD").unwrap_or_else(|_| "/cache/project".into())
}

fn pool(max_uses: u32) -> Pool {
    Pool::new(Config::lean_repl(cwd(), max_uses))
}

/// True when no live process is left in the process group `pid` (checked by `ps`, as R3 has it). SIGKILL is asynchronous for
/// the members of the group, so it polls for up to 3 s; a zombie (state Z, waiting to be reaped) is not a live process.
fn group_gone(pid: u32) -> bool {
    for _ in 0..30 {
        let out = Command::new("ps").args(["-e", "-o", "pgid=,stat="]).output().expect("ps");
        let alive = String::from_utf8_lossy(&out.stdout).lines().any(|l| {
            let mut f = l.split_whitespace();
            f.next() == Some(pid.to_string().as_str()) && !f.next().unwrap_or("").starts_with('Z')
        });
        if !alive {
            return true;
        }
        std::thread::sleep(Duration::from_millis(100));
    }
    false
}

fn sleeping_eval(ms: u32, marker: &str) -> String {
    format!("#eval show IO Unit from do IO.sleep {ms}; IO.println \"{marker}\"")
}

#[test]
fn same_key_same_process_other_key_other_process() {
    let mut p = pool(100);
    let r1 = p.call(HEADER, TRIVIAL, SLOW).expect("first call");
    let pid1 = p.pid(HEADER).expect("pid after first call");
    p.call(HEADER, TRIVIAL, SLOW).expect("second call");
    assert_eq!(p.pid(HEADER), Some(pid1), "same key must reuse the same REPL process");
    p.call(OTHER, TRIVIAL, SLOW).expect("other key");
    let pid2 = p.pid(OTHER).expect("pid of the other key");
    assert_ne!(pid1, pid2, "a different key must have its own REPL process");
    assert!(r1.text.contains("env"), "the REPL's own reply is passed through: {:?}", r1.text);
    p.shutdown();
    assert!(group_gone(pid1) && group_gone(pid2), "shutdown leaves no process");
}

#[test]
fn reply_is_the_repls_text_unchanged() {
    let mut p = pool(100);
    let r = p.call(HEADER, "#eval \"PASSTHROUGH_MARKER\"", SLOW).expect("call");
    assert!(r.text.contains("PASSTHROUGH_MARKER"), "{:?}", r.text);
    assert!(r.text.contains("messages"), "{:?}", r.text);
}

#[test]
fn timeout_kills_the_group_and_respawns() {
    let mut p = pool(100);
    p.call(HEADER, TRIVIAL, SLOW).expect("warm up");
    let old = p.pid(HEADER).unwrap();
    let t = Instant::now();
    let r = p.call(HEADER, &sleeping_eval(60_000, "NEVER"), Duration::from_millis(500));
    assert!(matches!(r, Err(PoolError::Timeout)), "expected Timeout, got {r:?}");
    assert!(t.elapsed() < Duration::from_secs(30), "timeout must not wait for the command");
    assert!(group_gone(old), "the timed-out REPL's process group must be dead, no orphan");
    let new = p.pid(HEADER).expect("respawned process");
    assert_ne!(old, new, "respawn is a new process");
    assert!(p.last_respawn().is_some(), "respawn time recorded");
    let r = p.call(HEADER, "#eval \"AFTER\"", SLOW).expect("call after respawn");
    assert!(r.text.contains("AFTER"), "{:?}", r.text);
    assert!(p.events().iter().any(|e| e.kind == "timeout"));
}

#[test]
fn late_reply_is_never_the_answer_to_the_next_call() {
    let mut p = pool(100);
    let r = p.call(HEADER, &sleeping_eval(1500, "LATE_MARKER"), Duration::from_millis(300));
    assert!(matches!(r, Err(PoolError::Timeout)), "expected Timeout, got {r:?}");
    std::thread::sleep(Duration::from_secs(2)); // the moment the old answer would have come
    let r = p.call(HEADER, "#eval \"SECOND_MARKER\"", SLOW).expect("second call");
    assert!(r.text.contains("SECOND_MARKER"), "{:?}", r.text);
    assert!(!r.text.contains("LATE_MARKER"), "a late reply was delivered to the next call: {:?}", r.text);
}

#[test]
fn recycles_after_max_uses() {
    let mut p = pool(2);
    p.call(HEADER, TRIVIAL, SLOW).unwrap();
    let first = p.pid(HEADER).unwrap();
    p.call(HEADER, TRIVIAL, SLOW).unwrap();
    assert_eq!(p.pid(HEADER), Some(first), "still the same process at the limit");
    assert_eq!(p.uses(HEADER), Some(2));
    p.call(HEADER, TRIVIAL, SLOW).unwrap();
    let second = p.pid(HEADER).unwrap();
    assert_ne!(first, second, "the third call runs on a recycled REPL");
    assert!(group_gone(first), "the recycled REPL is gone");
    assert_eq!(p.uses(HEADER), Some(1));
    assert!(p.events().iter().any(|e| e.kind == "recycle"));
}

#[test]
fn a_crashed_repl_gives_an_error_and_is_respawned() {
    let mut p = pool(100);
    p.call(HEADER, TRIVIAL, SLOW).unwrap();
    let pid = p.pid(HEADER).unwrap();
    let st = Command::new("kill").args(["-KILL", "--", &format!("-{pid}")]).status().unwrap();
    assert!(st.success());
    let r = p.call(HEADER, TRIVIAL, SLOW);
    assert!(matches!(r, Err(PoolError::Crashed(_))), "expected Crashed, got {r:?}");
    let r = p.call(HEADER, "#eval \"BACK\"", SLOW).expect("call after crash");
    assert!(r.text.contains("BACK"));
    assert_ne!(p.pid(HEADER), Some(pid));
}

#[test]
fn cancel_in_flight_kills_and_leaves_no_orphan() {
    let mut p = pool(100);
    p.call(HEADER, TRIVIAL, SLOW).unwrap();
    let old = p.pid(HEADER).unwrap();
    let cancel = Cancel::new();
    let c2 = cancel.clone();
    let h = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(500));
        c2.cancel();
    });
    let t = Instant::now();
    let r = p.call_with(HEADER, &sleeping_eval(60_000, "NEVER"), SLOW, &cancel, &mut |_| {});
    h.join().unwrap();
    assert!(matches!(r, Err(PoolError::Cancelled)), "expected Cancelled, got {r:?}");
    assert!(t.elapsed() < Duration::from_secs(30));
    assert!(group_gone(old), "no orphan after cancellation (ps)");
    let r = p.call(HEADER, "#eval \"NEXT\"", SLOW).expect("next call");
    assert!(r.text.contains("NEXT"));
}

#[test]
fn a_reply_streams_line_by_line_and_the_lines_make_the_reply() {
    let mut p = pool(100);
    let mut lines: Vec<String> = Vec::new();
    let cmd = "#eval IO.println \"l1\"\n#eval IO.println \"l2\"\n#eval IO.println \"l3\"";
    let r = p
        .call_with(HEADER, cmd, SLOW, &Cancel::new(), &mut |l| lines.push(l.to_string()))
        .expect("call");
    assert!(lines.len() >= 3, "expected several streamed lines, got {lines:?}");
    assert_eq!(lines.join("\n"), r.text.trim_end_matches('\n'));
}

#[test]
fn call_ids_are_distinct_and_increasing() {
    let mut p = pool(100);
    let a = p.call(HEADER, TRIVIAL, SLOW).unwrap().id;
    let b = p.call(HEADER, TRIVIAL, SLOW).unwrap().id;
    assert!(b > a);
}
