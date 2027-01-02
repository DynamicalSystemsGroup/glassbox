//! R1 / F08: an unknown shape from the relay is a fault exit, never a status and never exit 0. Rust never defaults to a
//! status. Fault replies the relay itself emits (the fake's closed causes) are passed through like any reply.

mod common;
use common::*;

fn fixture_text(name: &str) -> String {
    String::from_utf8(fixtures()[name].clone()).unwrap()
}

fn bad_replies() -> Vec<(&'static str, Vec<u8>)> {
    let smoke = fixture_text("smoke");
    let sorry = fixture_text("axiom");
    vec![
        ("empty output", Vec::new()),
        ("not JSON", b"hello\n".to_vec()),
        ("JSON but not an object", b"[1,2]\n".to_vec()),
        ("an empty object", b"{}\n".to_vec()),
        (
            "another version",
            smoke
                .replace("\"version\":\"0\"", "\"version\":\"1\"")
                .into_bytes(),
        ),
        (
            "no version",
            smoke.replace(",\"version\":\"0\"", "").into_bytes(),
        ),
        (
            "an unknown status word",
            smoke
                .replace("\"status\":\"proved\"", "\"status\":\"confirmed\"")
                .into_bytes(),
        ),
        (
            "an unknown disposition",
            smoke
                .replace(
                    "\"disposition\":\"all_proved\"",
                    "\"disposition\":\"mostly\"",
                )
                .into_bytes(),
        ),
        (
            "an extra field",
            smoke
                .replace("\"version\":\"0\"", "\"version\":\"0\",\"verdict\":\"ok\"")
                .into_bytes(),
        ),
        (
            "no claims",
            b"{\"claims\":[],\"disposition\":\"all_proved\",\"version\":\"0\"}\n".to_vec(),
        ),
        (
            "all proved beside a floor item",
            sorry
                .replace("proved_with_floor_items", "all_proved")
                .into_bytes(),
        ),
        ("invalid UTF-8", vec![0xff, 0xfe, b'\n']),
        ("truncated", smoke.as_bytes()[..smoke.len() / 2].to_vec()),
    ]
}

#[test]
fn an_unknown_shape_is_a_fault_exit_on_the_cli() {
    let root = scratch("faults");
    let file = claim_file(&root, "smoke");
    for (label, bytes) in bad_replies() {
        for json in [false, true] {
            let mut args = vec!["status"];
            if json {
                args.push("--json");
            }
            args.push(&file);
            let (code, out, err) = run_cli(&args, &RawRelay(Ok(bytes.clone())), &root);
            assert_eq!(code, 4, "{label} (json={json}): fault exit; stderr: {err}");
            assert!(out.is_empty(), "{label}: nothing is presented as a result");
            assert!(!err.is_empty(), "{label}: the fault is said");
        }
    }
}

#[test]
fn a_relay_that_cannot_answer_is_a_fault_exit_and_never_a_status() {
    let root = scratch("unwired");
    let file = claim_file(&root, "smoke");
    let (code, out, err) = run_cli(&["status", &file], &RawRelay(Err("down".into())), &root);
    assert_eq!(code, 4, "{err}");
    assert!(out.is_empty());
    let (code, _, _) = run_cli(
        &["status", &file],
        &glassbox_mcp::relay::UnwiredRelay,
        &root,
    );
    assert_eq!(code, 4);
}

#[tokio::test(flavor = "multi_thread")]
async fn an_unknown_shape_is_a_tool_error_over_mcp() {
    let root = scratch("faults-mcp");
    let file = claim_file(&root, "smoke");
    for (label, bytes) in bad_replies() {
        let relay: std::sync::Arc<dyn glassbox_mcp::relay::Relay> =
            std::sync::Arc::new(RawRelay(Ok(bytes)));
        let result = mcp_call(relay, &root, &file).await;
        assert_eq!(result.is_error, Some(true), "{label}");
    }
}

#[test]
fn the_fault_replies_the_relay_emits_are_passed_through_with_a_nonzero_exit() {
    let root = scratch("relay-causes");
    let relay = FixtureRelay::new();
    for (name, bytes) in fixtures() {
        if !name.starts_with("cause_") {
            continue;
        }
        let file = claim_file(&root, &name);
        let (code, out, _) = run_cli(&["status", "--json", &file], &relay, &root);
        same_bytes(&out, &bytes, name.as_str());
        assert_eq!(code, 13, "{name}: a no_result disposition exits non-zero");
    }
}
