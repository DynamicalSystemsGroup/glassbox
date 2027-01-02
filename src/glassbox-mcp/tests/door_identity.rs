//! R8 / T8: the MCP payload bytes, the CLI `--json` bytes and the library's bytes are equal, for every fixture of the
//! provider's fake. R1: the exit code maps the reply's disposition field and nothing else. R5: the human rendering shows the
//! caption and the elaborated statement beside every proved claim.

mod common;
use common::*;

#[test]
fn cli_json_bytes_equal_the_library_bytes_for_every_fixture() {
    let relay = FixtureRelay::new();
    let root = scratch("json");
    for (name, bytes) in fixtures() {
        let file = claim_file(&root, &name);
        let (code, out, err) = run_cli(&["status", "--json", &file], &relay, &root);
        same_bytes(
            &out,
            &bytes,
            &format!("fixture {name}: the --json bytes differ from the library's"),
        );
        assert_eq!(
            code,
            expected_exit(&bytes),
            "fixture {name}: exit code (stderr: {err})"
        );
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn mcp_payload_bytes_equal_the_library_bytes_for_every_fixture() {
    let root = scratch("mcp");
    for (name, bytes) in fixtures() {
        let file = claim_file(&root, &name);
        let result = mcp_call(shared(FixtureRelay::new()), &root, &file).await;
        assert_ne!(
            result.is_error,
            Some(true),
            "fixture {name}: a reply is never a tool error"
        );
        same_bytes(
            text_of(&result).as_bytes(),
            &bytes,
            &format!("fixture {name}: the MCP payload differs from the library's"),
        );
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn the_three_byte_strings_are_equal_for_every_fixture() {
    let root = scratch("three");
    for (name, library) in fixtures() {
        let file = claim_file(&root, &name);
        let (_, cli, _) = run_cli(&["status", "--json", &file], &FixtureRelay::new(), &root);
        let mcp = text_of(&mcp_call(shared(FixtureRelay::new()), &root, &file).await).into_bytes();
        same_bytes(&cli, &mcp, &format!("fixture {name}: CLI and MCP differ"));
        same_bytes(
            &mcp,
            &library,
            &format!("fixture {name}: MCP and library differ"),
        );
    }
}

#[test]
fn a_proved_disposition_with_floor_items_never_exits_zero() {
    let relay = FixtureRelay::new();
    let root = scratch("floor");
    for name in [
        "axiom",
        "native_decide",
        "partial",
        "implemented_by",
        "extern",
        "macro_introduced_axiom",
    ] {
        let file = claim_file(&root, name);
        let (code, _, _) = run_cli(&["status", "--json", &file], &relay, &root);
        assert_ne!(code, 0, "{name}: floor items must not exit as all proved");
        assert_eq!(
            code, 10,
            "{name}: the distinct code for proved with floor items"
        );
    }
    let file = claim_file(&root, "smoke");
    assert_eq!(run_cli(&["status", "--json", &file], &relay, &root).0, 0);
}

#[test]
fn the_human_rendering_shows_statement_caption_floor_items_and_messages() {
    let relay = FixtureRelay::new();
    let root = scratch("human");
    for (name, bytes) in fixtures() {
        let file = claim_file(&root, &name);
        let (code, out, _) = run_cli(&["status", &file], &relay, &root);
        assert_eq!(code, expected_exit(&bytes), "fixture {name}");
        let shown = String::from_utf8(out).unwrap();
        let reply: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
        assert!(
            shown.contains(reply["disposition"].as_str().unwrap()),
            "{name}: the disposition is shown"
        );
        if let Some(claims) = reply["claims"].as_array() {
            for claim in claims {
                assert!(
                    shown.contains(claim["declaration"].as_str().unwrap()),
                    "{name}: declaration"
                );
                assert!(
                    shown.contains(claim["status"].as_str().unwrap()),
                    "{name}: status"
                );
                for item in claim["floor_items"].as_array().unwrap() {
                    assert!(
                        shown.contains(item["kind"].as_str().unwrap()),
                        "{name}: floor item kind"
                    );
                }
                for message in claim["messages"].as_array().unwrap() {
                    let data = message["data"].as_str().unwrap();
                    assert!(
                        shown.contains(data),
                        "{name}: Lean's message is quoted whole: {data}"
                    );
                }
                if let Some(statement) = claim["elaborated_statement"].as_str() {
                    assert!(
                        shown.contains(statement),
                        "{name}: the elaborated statement beside proved"
                    );
                    assert!(shown.contains("as_written"), "{name}: the binding field");
                    assert!(
                        shown.contains("the status is of the file's declaration as written"),
                        "{name}: the caption"
                    );
                }
            }
        } else {
            let cause = reply["no_result"]["cause"].as_str().unwrap();
            assert!(shown.contains(cause), "{name}: the fault cause is shown");
        }
    }
}

#[test]
fn the_caption_and_statement_show_for_a_rewritten_statement() {
    // R5: a macro_rules rewrite to True and a prelude redefinition each show the elaborated statement beside proved.
    let relay = FixtureRelay::new();
    let root = scratch("caption");
    for name in ["macro_rules_rewrite", "prelude_redefinition"] {
        let file = claim_file(&root, name);
        let (_, out, _) = run_cli(&["status", &file], &relay, &root);
        let shown = String::from_utf8(out).unwrap();
        let reply: serde_json::Value = serde_json::from_slice(&fixtures()[name]).unwrap();
        let statement = reply["claims"][0]["elaborated_statement"].as_str().unwrap();
        assert!(shown.contains(statement), "{name}: {shown}");
    }
}

#[test]
fn the_usage_is_one_command_status_and_verify_is_not_it() {
    let relay = FixtureRelay::new();
    let root = scratch("usage");
    let file = claim_file(&root, "smoke");
    for args in [
        vec![],
        vec!["verify", file.as_str()],
        vec!["status"],
        vec!["status", "a", "b"],
        vec!["status", "--bogus", file.as_str()],
    ] {
        let (code, out, _) = run_cli(&args, &relay, &root);
        assert_eq!(code, 2, "{args:?}");
        assert!(out.is_empty(), "{args:?}");
    }
}
