//! R8 / T7: the path input resolves against an allowed root; a symlink, a path outside the root and a path starting with
//! `-` are each refused before the relay (and so before any argv) is reached. Each plant goes through both doors.

mod common;
use common::*;

/// A root with a real claim, a symlink to it, a symlinked directory, a file outside, and a file named with a dash.
struct Plant {
    root: std::path::PathBuf,
    outside: std::path::PathBuf,
}

fn plant() -> Plant {
    let base = scratch("paths");
    let root = base.join("root");
    let outside = base.join("outside");
    std::fs::create_dir(&root).unwrap();
    std::fs::create_dir(&outside).unwrap();
    std::fs::write(root.join("smoke.lean"), "-- claim\n").unwrap();
    std::fs::write(outside.join("smoke.lean"), "-- elsewhere\n").unwrap();
    std::fs::write(root.join("-smoke.lean"), "-- dash\n").unwrap();
    std::fs::create_dir(root.join("sub")).unwrap();
    std::fs::write(root.join("sub").join("smoke.lean"), "-- nested\n").unwrap();
    std::os::unix::fs::symlink(root.join("smoke.lean"), root.join("link.lean")).unwrap();
    std::os::unix::fs::symlink(outside.join("smoke.lean"), root.join("escape.lean")).unwrap();
    std::os::unix::fs::symlink(&outside, root.join("dirlink")).unwrap();
    std::os::unix::fs::symlink(root.join("sub"), root.join("sublink")).unwrap();
    Plant { root, outside }
}

fn refused_inputs(p: &Plant) -> Vec<(&'static str, String)> {
    vec![
        ("symlink to a file inside the root", "link.lean".to_string()),
        (
            "symlink to a file outside the root",
            "escape.lean".to_string(),
        ),
        (
            "a symlinked directory component",
            "dirlink/smoke.lean".to_string(),
        ),
        (
            "a symlinked directory inside the root",
            "sublink/smoke.lean".to_string(),
        ),
        (
            "dot-dot out of the root",
            "../outside/smoke.lean".to_string(),
        ),
        (
            "dot-dot in the middle",
            "sub/../../outside/smoke.lean".to_string(),
        ),
        (
            "dot-dot that stays inside the root and names a real file",
            "sub/../smoke.lean".to_string(),
        ),
        (
            "absolute dot-dot that stays inside the root",
            p.root
                .join("sub")
                .join("..")
                .join("smoke.lean")
                .to_string_lossy()
                .into_owned(),
        ),
        (
            "absolute path outside the root",
            p.outside.join("smoke.lean").to_string_lossy().into_owned(),
        ),
        (
            "absolute path to the filesystem root",
            "/etc/hosts".to_string(),
        ),
        ("leading dash", "-smoke.lean".to_string()),
        ("leading dash, an option", "--version".to_string()),
        ("leading dash with a path", "-rf/smoke.lean".to_string()),
        ("a directory", "sub".to_string()),
        ("a missing file", "nothing.lean".to_string()),
        ("an empty path", String::new()),
        ("a newline in the path", "smoke.lean\nx".to_string()),
        ("a NUL in the path", "smoke\0.lean".to_string()),
    ]
}

#[test]
fn the_cli_refuses_each_plant_and_the_relay_is_never_asked() {
    let p = plant();
    let relay = FixtureRelay::new();
    for (label, input) in refused_inputs(&p) {
        for json in [false, true] {
            let mut args = vec!["status"];
            if json {
                args.push("--json");
            }
            args.push("--root");
            let root = p.root.to_string_lossy().into_owned();
            args.push(&root);
            // `--` ends the options so that a leading-dash input reaches the path rule rather than the option parser.
            args.push("--");
            args.push(&input);
            let (code, out, err) = run_cli(&args, &relay, &p.root);
            assert_eq!(code, 3, "{label}: refused exit code (stderr: {err})");
            assert!(out.is_empty(), "{label}: nothing on stdout");
            assert!(!err.is_empty(), "{label}: a reason on stderr");
        }
    }
    assert!(
        relay.seen.lock().unwrap().is_empty(),
        "a refused path reached the relay: {:?}",
        relay.seen.lock().unwrap()
    );
}

#[test]
fn a_leading_dash_is_refused_even_as_a_bare_argument_after_the_options() {
    let p = plant();
    let relay = FixtureRelay::new();
    let (code, out, _) = run_cli(&["status", "-smoke.lean"], &relay, &p.root);
    assert_ne!(code, 0);
    assert!(out.is_empty());
    assert!(relay.seen.lock().unwrap().is_empty());
}

#[tokio::test(flavor = "multi_thread")]
async fn the_mcp_tool_refuses_each_plant_and_the_relay_is_never_asked() {
    let p = plant();
    for (label, input) in refused_inputs(&p) {
        let relay = shared(FixtureRelay::new());
        let result = mcp_call(relay.clone(), &p.root, &input).await;
        assert_eq!(result.is_error, Some(true), "{label}: a tool error");
        assert!(!text_of(&result).is_empty(), "{label}: a reason");
        assert!(
            relay.seen.lock().unwrap().is_empty(),
            "{label}: reached the relay"
        );
    }
}

#[test]
fn accepted_paths_reach_the_relay_absolute_and_never_with_a_leading_dash() {
    let p = plant();
    let relay = FixtureRelay::new();
    for input in [
        "smoke.lean",
        "./smoke.lean",
        "sub/smoke.lean",
        "./-smoke.lean",
    ] {
        // The fake has no fixture for the dash-named file, so that call is a relay fault; what matters is the path it saw.
        let _ = run_cli(
            &[
                "status",
                "--json",
                "--root",
                p.root.to_str().unwrap(),
                "--",
                input,
            ],
            &relay,
            &p.root,
        );
    }
    let seen = relay.seen.lock().unwrap();
    assert_eq!(seen.len(), 4);
    for path in seen.iter() {
        assert!(path.is_absolute(), "{path:?}");
        assert!(!path.to_string_lossy().starts_with('-'), "{path:?}");
        assert!(path.starts_with(&p.root), "{path:?}");
    }
}

#[test]
fn an_absolute_path_inside_the_root_is_accepted() {
    let p = plant();
    let relay = FixtureRelay::new();
    let inside = p.root.join("smoke.lean");
    let (code, _, err) = run_cli(
        &[
            "status",
            "--json",
            "--root",
            p.root.to_str().unwrap(),
            inside.to_str().unwrap(),
        ],
        &relay,
        &p.root,
    );
    assert_eq!(code, 0, "{err}");
}
