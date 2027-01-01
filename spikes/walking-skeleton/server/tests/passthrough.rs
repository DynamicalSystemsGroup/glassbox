//! THROWAWAY SPIKE (S0/WP7-U2): `run.sh passthrough`, S0/WP7-R2's behavioural check, independent of the source scan. The reply
//! source is a stand-in (`stub_repl --emit`) for the Lean-side emitter's typed output, because `lean-status/` is not on dev yet:
//! it sends a status value no component has seen (`status-xyz`), a floor item likewise and text with characters that JSON
//! escapes, and a stand-in worker returns a reflection text with a planted marker. All three must arrive at the client
//! unchanged. Test code: it compares texts that carry these planted values.

mod common;

use common::*;
use std::time::Duration;

const T: Duration = Duration::from_secs(20);

const EMIT_STATUS: &str = "{\"status\": \"status-xyz\", \"floor_items\": [\"floor-item-qq9\"], \"export_check\": \"export-xyz\"}";
const EMIT_TEXT: &str = "label \"quoted\" back\\slash tab\there caf\u{e9} \u{2713} \u{1f600} {not: json";

#[test]
fn the_status_the_floor_item_and_the_reflection_arrive_unchanged() {
    let mut s = Srv::start(Opts {
        repl_args: vec!["--emit".into(), EMIT_STATUS.into(), "--emit".into(), EMIT_TEXT.into()],
        worker: true,
        ..Opts::default()
    });
    s.call(1, "import Lean", "theorem t : True := trivial", None);
    let (_, r) = s.response(1, T);
    assert!(no_result_cause(&r).is_none(), "{}", r.to_json());
    let t = texts(&r);
    // the emitter's reply, byte for byte (the pool returns each line and a newline)
    assert_eq!(t[0], format!("{EMIT_STATUS}\n{EMIT_TEXT}\n"));
    assert!(t[0].contains("status-xyz") && t[0].contains("floor-item-qq9") && t[0].contains("export-xyz"));
    // the reflection text, byte for byte, with its planted marker
    assert_eq!(t[1], format!("REFLECTION[marker-7f3a] artefact-bytes={}", t[0].len()));
    assert!(t[1].contains("marker-7f3a"));
    // the server added nothing of its own to the content and no field that reads like a status
    assert_eq!(t.len(), 2);
    assert!(r.get("result").unwrap().get("structuredContent").is_none(), "{}", r.to_json());
}

/// The same values, with the worker echoing the artefact as its reflection: the reply-level fields are identical for a value the
/// server has never seen and for one it might have, so the server cannot be branching on the value.
#[test]
fn an_unseen_value_and_a_familiar_one_are_carried_alike() {
    let run = |emit: &str| {
        let mut s = Srv::start(Opts {
            repl_args: vec!["--emit".into(), emit.into()],
            worker: true,
            worker_args: vec!["--echo-body".into()],
            ..Opts::default()
        });
        s.call(1, "import Lean", "c", None);
        let (_, r) = s.response(1, T);
        assert!(no_result_cause(&r).is_none(), "{}", r.to_json());
        r.to_json()
    };
    let a = run("{\"status\": \"status-xyz\"}");
    let b = run("{\"status\": \"proved\"}");
    assert_eq!(a.replace("status-xyz", "X"), b.replace("proved", "X"), "the server treated the two values differently");
}
