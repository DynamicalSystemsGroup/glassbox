//! THROWAWAY SPIKE (S0/WP7-U2): the server over the REAL pinned REPL of the image (the pool's own provider, no stand-in), header
//! `import Lean` so each start is quick. Needs the image and the cache volume: runs inside the container only.

mod common;

use common::*;
use std::time::Duration;

const T: Duration = Duration::from_secs(120);

#[test]
fn the_real_repl_answers_through_the_server_and_is_recycled() {
    let mut s = Srv::start(Opts { real_repl: true, max_uses: Some(1), ..Opts::default() });
    s.call(1, "import Lean", "#eval \"REAL_REPL_MARKER\"", Some("p"));
    let (_, r) = s.response(1, T);
    let t = texts(&r);
    assert!(no_result_cause(&r).is_none(), "{}", r.to_json());
    assert!(t[0].contains("REAL_REPL_MARKER") && t[0].contains("messages"), "the REPL's own reply text: {t:?}");
    assert!(!s.progress("p").is_empty(), "the REPL's reply lines were streamed as progress");
    s.call(2, "import Lean", "#eval \"SECOND\"", None);
    let (_, r) = s.response(2, T);
    assert!(texts(&r)[0].contains("SECOND"), "{}", r.to_json());
    assert!(s.wait_event("recycle", Some(2), T).is_some(), "the second call ran on a recycled REPL");
}
