//! THROWAWAY SPIKE (S0/WP7-U2): S0/WP7-R3's faults, through the server binary on a real MCP conversation (`run.sh faults`).
//! Test code: it names status words only to check that no reply renders one.

mod common;

use common::*;
use glassbox_pool::Cancel;
use glassbox_server::events::Events;
use glassbox_server::json::Json;
use glassbox_server::transport::{Transport, WorkerConfig};
use std::time::Duration;

const T: Duration = Duration::from_secs(20);
const HEADER: &str = "import Lean";

fn with_worker() -> Opts {
    Opts { worker: true, ..Opts::default() }
}

/// After a fault the server still answers the next call with its own answer.
fn next_call_is_ok(s: &mut Srv, id: u64) {
    s.call(id, HEADER, "NEXT-OK", None);
    let (_, r) = s.response(id, T);
    let t = texts(&r);
    assert!(no_result_cause(&r).is_none(), "the next call must not be a no_result: {}", r.to_json());
    assert!(t[0].contains("REPL-REPLY NEXT-OK"), "the next call gets its own answer: {t:?}");
    assert!(t[1].contains("REFLECTION[marker-7f3a]"), "{t:?}");
}

#[test]
fn a_repl_timeout_is_no_result_with_a_cause() {
    let mut s = Srv::start(Opts { repl_timeout_ms: Some(500), ..with_worker() });
    s.call(1, HEADER, "hang", None);
    let (_, r) = s.response(1, T);
    assert_eq!(no_result_cause(&r).as_deref(), Some("timeout"), "{}", r.to_json());
    check_no_result_reply(&r).unwrap();
    next_call_is_ok(&mut s, 2);
}

#[test]
fn a_worker_timeout_is_no_result_and_the_worker_is_respawned() {
    let mut s = Srv::start(Opts { worker_timeout_ms: Some(500), ..with_worker() });
    s.call(1, HEADER, "HANG", None);
    let (_, r) = s.response(1, T);
    assert_eq!(no_result_cause(&r).as_deref(), Some("timeout"), "{}", r.to_json());
    check_no_result_reply(&r).unwrap();
    assert!(s.wait_event("timeout", Some(1), T).is_some(), "the timeout is an event");
    next_call_is_ok(&mut s, 2);
    assert_eq!(s.count("worker-spawn"), 2, "the worker was killed and started again");
}

#[test]
fn a_worker_crash_is_no_result_and_the_worker_is_respawned() {
    let mut s = Srv::start(with_worker());
    s.call(1, HEADER, "CRASH", None);
    let (_, r) = s.response(1, T);
    assert_eq!(no_result_cause(&r).as_deref(), Some("crashed"), "{}", r.to_json());
    check_no_result_reply(&r).unwrap();
    assert!(s.wait_event("crash", None, T).is_some(), "the worker's crash is an event");
    next_call_is_ok(&mut s, 2);
}

#[test]
fn a_malformed_worker_reply_is_no_result() {
    let mut s = Srv::start(with_worker());
    s.call(1, HEADER, "MALFORMED", None);
    let (_, r) = s.response(1, T);
    assert_eq!(no_result_cause(&r).as_deref(), Some("malformed-reply"), "{}", r.to_json());
    check_no_result_reply(&r).unwrap();
    next_call_is_ok(&mut s, 2);
}

#[test]
fn a_reply_of_the_wrong_shape_that_holds_a_valid_status_word_is_no_result() {
    let mut s = Srv::start(Opts { worker_args: vec!["--shape-word".into(), "proved".into()], ..with_worker() });
    s.call(1, HEADER, "WRONGSHAPE", None);
    let (_, r) = s.response(1, T);
    assert_eq!(no_result_cause(&r).as_deref(), Some("wrong-shape"), "{}", r.to_json());
    check_no_result_reply(&r).unwrap();
    assert!(!r.to_json().contains("proved"), "the status word inside the wrong-shaped reply is not carried: {}", r.to_json());
    next_call_is_ok(&mut s, 2);
}

/// The wrong-shape check is structural: the same wrong shape without any status word gives the same cause, and a reply of the
/// right shape whose body holds a status word is passed through, not refused (`--echo-body` returns the artefact as the body).
#[test]
fn the_wrong_shape_check_never_reads_a_status_value() {
    let mut s = Srv::start(Opts {
        repl_args: vec!["--emit".into(), "{\"status\": \"proved\", \"note\": \"valid shape, a status word in the body\"}".into()],
        worker_args: vec!["--echo-body".into()],
        ..with_worker()
    });
    s.call(1, HEADER, "anything", None);
    let (_, r) = s.response(1, T);
    assert!(no_result_cause(&r).is_none(), "a right-shaped reply holding a status word is not refused: {}", r.to_json());
    let t = texts(&r);
    assert_eq!(t[0], t[1], "the worker echoed the emitter's text and the server carried it unread");
}

/// A planted renderer: it changes the text a client shows for a no_result so that it reads as one of the statuses, either in
/// place of it or beside it. The structure of the reply is left alone, so it is the text check that must catch it.
fn planted_renderer(resp: &Json, word: &str, keep: bool) -> Json {
    let shown = "no_result (cause: timeout)";
    let with = if keep { format!("{shown} {word}") } else { word.to_string() };
    let s = resp.to_json().replace(shown, &with);
    assert_ne!(s, resp.to_json(), "the planted renderer changed nothing: the reply text is not {shown:?}");
    Json::parse(&s).unwrap()
}

#[test]
fn a_planted_renderer_that_maps_no_result_to_a_status_is_caught() {
    let mut s = Srv::start(Opts { repl_timeout_ms: Some(300), ..Opts::default() });
    s.call(1, HEADER, "hang", None);
    let (_, r) = s.response(1, T);
    check_no_result_reply(&r).expect("the real reply passes the check");
    for word in ["proved", "failed", "unknown"] {
        let replaced = check_no_result_reply(&planted_renderer(&r, word, false));
        assert!(replaced.is_err(), "a renderer that shows no_result as {word:?} must be caught");
        let beside = check_no_result_reply(&planted_renderer(&r, word, true));
        assert!(beside.as_ref().is_err_and(|e| e.contains(word)), "a renderer that adds {word:?} must be caught by name: {beside:?}");
    }
}

/// REQUIRED (1). A reply for a cancelled request id never reaches a later request, and the drop is an event carrying that id.
/// Request 1 is answered late by the worker after it was cancelled; request 2 is waiting at that moment and must get its own.
#[test]
fn a_late_reply_is_dropped_by_request_id() {
    let mut s = Srv::start(with_worker());
    s.call(1, HEADER, "LATE", None);
    std::thread::sleep(Duration::from_millis(300));
    s.cancel(1);
    let (_, a) = s.response(1, T);
    assert_eq!(no_result_cause(&a).as_deref(), Some("cancelled"), "{}", a.to_json());
    s.call(2, HEADER, "SLOW", None); // the worker answers this one after 3 s; request 1's late answer comes at 2 s
    let (_, b) = s.response(2, T);
    let t = texts(&b);
    assert!(no_result_cause(&b).is_none(), "{}", b.to_json());
    assert!(t[1].contains("OWN-ANSWER-FOR-2"), "request 2 gets its own answer: {t:?}");
    assert!(!t[1].contains("LATE-ANSWER-FOR-1"), "request 1's late answer reached request 2: {t:?}");
    let e = s.wait_event("dropped-late", Some(1), T).expect("the dropped late reply is an event for request 1");
    assert!(e.detail.contains("request 1"), "{e:?}");
    assert_eq!(s.events().iter().filter(|e| e.kind == "dropped-late" && e.rid == 2).count(), 0, "nothing of request 2 was dropped");
}

/// A reply for a request that already FINISHED (a duplicate) is dropped too, while a later request waits.
#[test]
fn a_duplicate_reply_for_a_finished_request_is_dropped() {
    let ev = Events::new(false);
    let t = Transport::new(WorkerConfig { program: WORKER.into(), args: vec![] }, ev.clone());
    let c = Cancel::new();
    let first = t.request(1, "REPL-REPLY DUP", Duration::from_secs(10), &c, &mut |_| {}).expect("first");
    assert!(first.contains("REFLECTION"), "{first}");
    // request 2 is waiting when the duplicate for request 1 arrives (1 s after the first reply)
    let second = t.request(2, "REPL-REPLY SLOW", Duration::from_secs(10), &c, &mut |_| {}).expect("second");
    assert!(second.contains("OWN-ANSWER-FOR-2"), "{second}");
    assert!(!second.contains("DUP-AGAIN"), "the duplicate reached request 2: {second}");
    let dropped: Vec<_> = ev.snapshot().into_iter().filter(|e| e.kind == "dropped-late").collect();
    assert_eq!(dropped.len(), 1, "{dropped:?}");
    assert_eq!(dropped[0].rid, 1);
    t.shutdown();
}

/// REQUIRED (2). The `recycle` event and the `crash` event are asserted at the server, with the request that met them.
#[test]
fn the_recycle_and_the_crash_events_are_asserted() {
    let mut s = Srv::start(Opts { max_uses: Some(2), ..Opts::default() });
    for id in 1..=3 {
        s.call(id, HEADER, "REPL-ONLY", None);
        let (_, r) = s.response(id, T);
        assert!(no_result_cause(&r).is_none(), "{}", r.to_json());
    }
    let rec = s.wait_event("recycle", Some(3), T).expect("the third call recycles the REPL that served two");
    assert!(rec.detail.contains("pid"), "{rec:?}");
    assert_eq!(s.count("recycle"), 1);
    assert_eq!(s.count("crash"), 0);
    s.call(4, HEADER, "crash", None);
    let (_, r) = s.response(4, T);
    assert_eq!(no_result_cause(&r).as_deref(), Some("crashed"), "{}", r.to_json());
    check_no_result_reply(&r).unwrap();
    let cr = s.wait_event("crash", Some(4), T).expect("the REPL's crash is an event for request 4");
    assert!(cr.detail.contains("respawned"), "{cr:?}");
    s.call(5, HEADER, "AFTER-CRASH", None);
    let (_, r) = s.response(5, T);
    assert!(texts(&r)[0].contains("REPL-REPLY AFTER-CRASH"), "{}", r.to_json());
}

#[test]
fn cancelling_a_call_in_flight_gives_no_result_and_the_next_call_works() {
    let mut s = Srv::start(Opts::default());
    s.call(1, HEADER, "sleep:60000", None);
    std::thread::sleep(Duration::from_millis(300));
    s.cancel(1);
    let (_, r) = s.response(1, T);
    assert_eq!(no_result_cause(&r).as_deref(), Some("cancelled"), "{}", r.to_json());
    check_no_result_reply(&r).unwrap();
    assert!(s.wait_event("cancel", Some(1), T).is_some());
    s.call(2, HEADER, "AFTER-CANCEL", None);
    let (_, r) = s.response(2, T);
    assert!(texts(&r)[0].contains("REPL-REPLY AFTER-CANCEL"), "{}", r.to_json());
}

#[test]
fn every_call_carries_the_servers_own_request_id() {
    let mut s = Srv::start(Opts::default());
    s.call(10, HEADER, "a", None);
    s.call(11, HEADER, "b", None);
    let a = request_id(&s.response(10, T).1).expect("request id on the reply");
    let b = request_id(&s.response(11, T).1).expect("request id on the reply");
    assert_ne!(a, b);
    assert_eq!((a, b), (1, 2), "the server's ids count its own calls, not the client's");
}

/// True when no live process has this pid (checked by `ps`; a zombie waiting to be reaped is not alive). Polls up to 5 s.
fn pid_gone(pid: u32) -> bool {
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

/// F1. A client line that is not UTF-8 is a parse error (-32700), not the end of the server; and when the client then goes away
/// the server cleans up on that path too: the hung REPL that was in flight is killed, by its pid.
#[test]
fn a_line_that_is_not_utf8_is_a_parse_error_and_cleanup_still_runs() {
    let mut s = Srv::start(Opts::default());
    s.call(1, HEADER, "hang", None);
    // the pool's own `spawn` event is pushed only when a call ends, and this one never does: find the REPL by its parent, the server
    let kids = s.children(Duration::from_secs(5));
    assert_eq!(kids.len(), 1, "one REPL is running for the hung call: {kids:?}");
    let pid = kids[0];
    s.send_raw(b"{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"ping\",\"x\":\"\xff\xfe\"}");
    let (_, r) = s.wait_response(&Json::Null, Duration::from_secs(5)).expect("a parse error answers the bad line");
    assert_eq!(r.get("error").and_then(|e| e.get("code")).map(|c| c.to_json()).as_deref(), Some("-32700"), "{}", r.to_json());
    s.call(2, "import Init", "still-served", None); // another key: the hung call holds HEADER's
    assert!(texts(&s.response(2, T).1)[0].contains("REPL-REPLY still-served"), "the server keeps serving after the bad line");
    s.close_stdin();
    let st = s.wait_exit(Duration::from_secs(15)).expect("the server exits when the client goes away");
    assert!(st.success(), "the server exited with {st}");
    assert!(pid_gone(pid), "the hung REPL (pid {pid}) is still running after the server exited");
}

/// F4. The worker's stderr is not the server's: a worker that writes a line shaped like an event cannot add one.
#[test]
fn a_worker_cannot_forge_a_server_event_on_stderr() {
    let mut s = Srv::start(with_worker());
    s.call(1, HEADER, "FORGE", None);
    let (_, r) = s.response(1, T);
    assert!(no_result_cause(&r).is_none(), "{}", r.to_json());
    std::thread::sleep(Duration::from_millis(500));
    assert!(s.events().iter().all(|e| e.kind != "forged" && e.rid != 99), "a worker's stderr line became an event: {:?}", s.events());
}

/// F5, end to end (a regression guard only: the window is microseconds, so this passes on the old code too; the test that fails
/// on it is the unit test in `src/server.rs`). A client reuses a JSON-RPC id as soon as it has the reply and cancels the new call.
#[test]
fn a_reused_client_id_keeps_its_own_cancel_token() {
    let mut s = Srv::start(Opts::default());
    for round in 0..40 {
        s.call(1, HEADER, "quick", None);
        s.response(1, T);
        s.clear_responses(); // the next reply under id 1 is the new call's
        s.call(1, HEADER, "sleep:60000", None);
        s.cancel(1);
        let r = s.wait_response(&Json::Num("1".into()), Duration::from_secs(3));
        let r = r.unwrap_or_else(|| panic!("round {round}: the cancel of a reused id was lost: the call is still running")).1;
        assert_eq!(no_result_cause(&r).as_deref(), Some("cancelled"), "round {round}: {}", r.to_json());
        s.clear_responses();
    }
}
