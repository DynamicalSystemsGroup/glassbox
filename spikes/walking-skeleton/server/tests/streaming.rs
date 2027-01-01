//! THROWAWAY SPIKE (S0/WP7-U2): streaming and concurrency through the server binary (`run.sh server-test`). The arrival time of
//! every message is recorded, so the tests compare arrivals with the completion of the reply, not only the joined text.

mod common;

use common::*;
use std::time::Duration;

const T: Duration = Duration::from_secs(30);

/// REQUIRED (3). Lines of a long reply reach the client as progress messages while the reply is still being produced: the
/// stand-in REPL writes a line every 300 ms for four lines, and the first must arrive long before the reply does.
#[test]
fn streamed_lines_arrive_at_the_client_before_the_reply_finishes() {
    let mut s = Srv::start(Opts::default());
    s.call(1, "import Lean", "stream:4:300", Some("tok"));
    let (done, r) = s.response(1, T);
    let lines = s.progress("tok");
    assert_eq!(lines.len(), 4, "one progress message per REPL line: {lines:?}");
    let want: Vec<String> = (1..=4).map(|k| format!("stream line {k}")).collect();
    assert_eq!(lines.iter().map(|(_, l)| l.clone()).collect::<Vec<_>>(), want, "the lines, in order and unchanged");
    let first = lines[0].0;
    let last = lines[3].0;
    assert!(done > last, "the reply finished after its last line");
    assert!(done.duration_since(first) >= Duration::from_millis(700), "the first line came {:?} before the reply: not streamed", done.duration_since(first));
    assert!(last.duration_since(first) >= Duration::from_millis(700), "the lines arrived together ({:?} apart)", last.duration_since(first));
    eprintln!(
        "MEASURE streaming: four lines 300 ms apart arrived {:?} to {:?} after the first, the reply {:?} after the first",
        Duration::ZERO,
        last.duration_since(first),
        done.duration_since(first)
    );
    let joined = texts(&r).join("\n");
    assert_eq!(joined.trim_end(), want.join("\n"), "the lines make the reply");
}

/// REQUIRED (4). One pool thread per key: a slow key must not block another key. The slow call is sent first on the same
/// connection; the fast one, on another key, must answer first and while the slow one is still running.
#[test]
fn a_slow_key_does_not_block_a_fast_key() {
    let mut s = Srv::start(Opts::default());
    s.call(1, "import Lean", "sleep:2500", None); // key A, slow
    std::thread::sleep(Duration::from_millis(200));
    let sent_fast = std::time::Instant::now();
    s.call(2, "import Init", "fast", None); // key B
    let (fast_at, fast) = s.response(2, T);
    let (slow_at, slow) = s.response(1, T);
    assert!(no_result_cause(&fast).is_none() && no_result_cause(&slow).is_none(), "{} {}", fast.to_json(), slow.to_json());
    assert!(fast_at < slow_at, "the fast key answered second: it was blocked by the slow key");
    assert!(fast_at.duration_since(sent_fast) < Duration::from_millis(1500), "the fast call took {:?}", fast_at.duration_since(sent_fast));
    assert!(slow_at.duration_since(fast_at) > Duration::from_millis(1000), "the slow call was still running when the fast one answered");
    eprintln!(
        "MEASURE concurrency: fast call (other key, incl. REPL spawn) answered {:?} after it was sent; slow call answered {:?} later",
        fast_at.duration_since(sent_fast),
        slow_at.duration_since(fast_at)
    );
}

/// A measurement, not an assertion of speed: the server's own cost of one call on a warm stand-in REPL, through the whole MCP
/// path (JSON-RPC in, pool thread, stand-in REPL, JSON-RPC out), median of 50 sequential calls. The bound is loose on purpose.
#[test]
fn measure_the_cost_of_one_call_through_the_server() {
    let mut s = Srv::start(Opts::default());
    s.call(1, "import Lean", "warm-up", None);
    s.response(1, T);
    let mut us: Vec<u128> = Vec::new();
    for id in 2..52 {
        let t = std::time::Instant::now();
        s.call(id, "import Lean", "x", None);
        let (at, _) = s.response(id, T);
        us.push(at.duration_since(t).as_micros());
    }
    us.sort();
    eprintln!("MEASURE call cost through the server, 50 calls: median {} us, min {} us, max {} us", us[25], us[0], us[49]);
    assert!(us[25] < 200_000, "median {} us", us[25]);
}

/// The same key is served one call at a time (the REPL answers one request at a time): two calls on one key run in order.
#[test]
fn calls_on_one_key_are_served_in_order() {
    let mut s = Srv::start(Opts::default());
    let t0 = std::time::Instant::now();
    s.call(1, "import Lean", "sleep:800", None);
    std::thread::sleep(Duration::from_millis(100));
    s.call(2, "import Lean", "second", None);
    let (a, _) = s.response(1, T);
    let (b, r2) = s.response(2, T);
    // The two replies are written by two threads within microseconds of each other, in either order, so the order of arrival says
    // nothing. What shows one call at a time is that the second cannot be answered before the first's 800 ms are over.
    let _ = a;
    assert!(b.duration_since(t0) >= Duration::from_millis(750), "the second call was answered after {:?}: it did not wait for the first", b.duration_since(t0));
    assert!(texts(&r2)[0].contains("REPL-REPLY second"));
}

/// A worker's chunk frames also reach the client as progress before the reply.
#[test]
fn worker_chunks_stream_as_progress_too() {
    let mut s = Srv::start(Opts { worker: true, ..Opts::default() });
    s.call(1, "import Lean", "STREAM", Some("w"));
    let (done, _) = s.response(1, T);
    let got = s.progress("w");
    let chunks: Vec<&str> = got.iter().map(|(_, m)| m.as_str()).filter(|m| m.starts_with("chunk ")).collect();
    assert_eq!(chunks, ["chunk 1", "chunk 2", "chunk 3"]);
    let first = got.iter().find(|(_, m)| m == "chunk 1").unwrap().0;
    assert!(done.duration_since(first) >= Duration::from_millis(400), "chunks were held back until the reply");
}
