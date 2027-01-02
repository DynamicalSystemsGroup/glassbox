mod common;
use common::Tmp;
use glassbox_lean_relay::scan::*;
use glassbox_lean_relay::validate::schema_enum_words;
use std::path::Path;

/// The words the scan must catch, taken from the schema: this test file names none of them.
fn words() -> Vec<String> {
    let mut w = schema_enum_words("/$defs/claim/properties/status/enum");
    w.extend(schema_enum_words(
        "/$defs/file_reply/properties/disposition/enum",
    ));
    w.retain(|x| x != "no_result");
    w
}

#[test]
fn a_comparison_against_a_status_word_is_found_in_every_form() {
    for w in words() {
        let forms = [
            format!("if s == \"{w}\" {{ ok() }}"),
            format!("if \"{w}\" != s {{ ok() }}"),
            format!("match s {{ \"{w}\" => 1, _ => 2 }}"),
            format!("let d = \"{w}\";"),
            format!("assert_eq!(x.status, \"{w}\");"),
            format!("x.status.as_str() == \"{w}\""),
        ];
        for f in forms {
            assert_eq!(scan_text(&f).len(), 1, "{f}");
        }
    }
}

#[test]
fn a_status_enum_or_a_status_comparison_is_found_without_a_word() {
    assert_eq!(
        scan_text("use crate::Status;\nlet x = Status::Done;").len(),
        2
    );
    assert_eq!(scan_text("let x = Status::Done;").len(), 1);
    assert_eq!(scan_text("enum Status { A }").len(), 1);
    assert_eq!(scan_text("enum Disposition { A }").len(), 1);
    assert_eq!(scan_text("if claim.status == other.status {}").len(), 1);
    assert_eq!(scan_text("if status != x {}").len(), 1);
    assert_eq!(scan_text("match status { _ => () }").len(), 1);
    assert_eq!(
        scan_text("match claim.status.as_str() { _ => () }").len(),
        1
    );
}

#[test]
fn ordinary_code_and_the_relays_own_fault_word_pass() {
    let w = words();
    let clean = format!(
        "let d = \"no_result\";\nlet cause = \"timeout\";\n// a comment may say {} freely\nlet open = File::open(p);\nlet opened = \"{}ed\";\n",
        w[0], w[0]
    );
    assert_eq!(scan_text(&clean), vec![], "{clean}");
    // the key name is itself watched now
    assert_eq!(scan_text("let key = \"status\";").len(), 1);
    // the docker capability name and the schema's own keywords are not fragments of a status word
    assert_eq!(scan_text("let a = \"ALL\"; let b = \"items\";"), vec![]);
    assert_eq!(
        scan_text("let s = \"statuses are never compared\";"),
        vec![]
    );
}

#[test]
fn a_planted_file_that_compares_a_status_fails_the_tree_scan() {
    let t = Tmp::new("scan");
    std::fs::create_dir_all(t.join("crate/src")).unwrap();
    std::fs::write(t.join("crate/src/good.rs"), "fn f() {}\n").unwrap();
    assert_eq!(scan_tree(t.path()).unwrap(), vec![]);
    let w = &words()[0];
    std::fs::write(
        t.join("crate/src/bad.rs"),
        format!("fn f(s: &str) -> bool {{\n    s == \"{w}\"\n}}\n"),
    )
    .unwrap();
    let found = scan_tree(t.path()).unwrap();
    assert_eq!(found.len(), 1);
    assert!(found[0].file.ends_with("bad.rs"));
    assert_eq!(found[0].line, 2);
}

#[test]
fn a_planted_file_in_a_subdirectory_of_tests_is_found_too() {
    let t = Tmp::new("scan-deep");
    std::fs::create_dir_all(t.join("a/b/c")).unwrap();
    std::fs::write(
        t.join("a/b/c/x.rs"),
        format!("const A: &str = \"{}\";\n", words()[1]),
    )
    .unwrap();
    assert_eq!(scan_tree(t.path()).unwrap().len(), 1);
}

#[test]
fn the_scan_root_is_this_crates_own_src_and_never_a_sibling_crates() {
    let root = own_src_dir();
    let crate_dir = Path::new(env!("CARGO_MANIFEST_DIR"));
    assert_eq!(root, crate_dir.join("src"));
    assert_eq!(root.file_name().unwrap(), "src");
    assert_eq!(
        root.parent().unwrap().file_name().unwrap(),
        "glassbox-lean-relay"
    );
    // every file the scan looks at is inside it; with the parent src/ as the root this would list sibling crates
    for f in scanned_files(&root).unwrap() {
        assert!(f.starts_with(&root), "{f:?} is outside the crate's own src");
    }
}

#[test]
fn the_scan_passes_over_this_crates_own_src() {
    // a finding here is the F08 failure; a sibling crate is covered by its own scan
    let src = own_src_dir();
    let found = scan_tree(&src).unwrap();
    assert_eq!(found, vec![], "a status is read or compared in Rust (F08)");
    // and the scan did look at this crate's own sources (a scan of an empty tree must not pass vacuously)
    let files = scanned_files(&src).unwrap();
    for name in [
        "cause", "claim", "copyout", "policy", "relay", "runner", "scan", "validate",
    ] {
        let want = format!("src/{name}.rs");
        assert!(
            files.iter().any(|f| f.ends_with(&want)),
            "{want} was not scanned"
        );
    }
}

// ---- the reviewer's ten evasions, planted as sources: each must be flagged ----

fn spell_escaped(w: &str, how: &str) -> String {
    let mut c = w.chars();
    let first = c.next().unwrap();
    let esc = match how {
        "unicode" => format!("\\u{{{:x}}}", first as u32),
        _ => format!("\\x{:02x}", first as u32),
    };
    format!("{esc}{}", c.as_str())
}

fn evasions() -> Vec<(&'static str, String)> {
    let w = words()[0].clone();
    let (a, b) = (w[..3].to_string(), w[3..].to_string());
    let bytes: Vec<String> = w.bytes().map(|x| x.to_string()).collect();
    let ptr = "/$defs/claim/properties/status/enum";
    vec![
        (
            "unicode escape",
            format!("fn f(s: &str) -> bool {{ s == \"{}\" }}", spell_escaped(&w, "unicode")),
        ),
        (
            "hex escape",
            format!("fn f(s: &str) -> bool {{ s == \"{}\" }}", spell_escaped(&w, "hex")),
        ),
        (
            "line continuation inside a literal",
            format!("fn f(s: &str) -> bool {{\n    s == \"{a}\\\n        {b}\"\n}}"),
        ),
        (
            "concat!",
            format!("fn f(s: &str) -> bool {{ s == concat!(\"{a}\", \"{b}\") }}"),
        ),
        (
            "slice concat",
            format!("fn f(s: &str) -> bool {{ s == [\"{a}\", \"{b}\"].concat() }}"),
        ),
        (
            "byte vector",
            format!(
                "fn f(s: &str) -> bool {{ s == String::from_utf8(vec![{}]).unwrap() }}",
                bytes.join(", ")
            ),
        ),
        (
            "schema enum first member compared",
            format!(
                "fn f(c: &Claim) -> bool {{\n    let p = schema_enum_words(\"{ptr}\");\n    c.get(\"k\") == Some(&p[0])\n}}"
            ),
        ),
        (
            "renamed variable compared",
            "fn f(c: &Claim, t: &str) -> bool {\n    let s = c.get(\"status\").unwrap();\n    s == t\n}".to_string(),
        ),
        (
            "lookup with no compare token",
            "fn f(c: &Claim) -> String {\n    c[\"status\"].to_string()\n}".to_string(),
        ),
        (
            "multi-line raw string",
            format!("fn f() -> &'static str {{\n    r#\"\n{w}\n\"#\n}}"),
        ),
        (
            "disposition key",
            "fn f(c: &Claim) -> String {\n    c[\"disposition\"].to_string()\n}".to_string(),
        ),
        (
            "case folded literal",
            format!("fn f(s: &str) -> bool {{ s == \"{}\" }}", w.to_uppercase()),
        ),
        (
            "byte string literal",
            format!("fn f(s: &[u8]) -> bool {{ s == b\"{w}\" }}"),
        ),
        (
            "char by char",
            "fn f() -> char { char::from_u32(112).unwrap() }".to_string(),
        ),
    ]
}

#[test]
fn every_one_of_the_reviewers_evasions_is_flagged() {
    for (name, src) in evasions() {
        let found = scan_source(Path::new("crates/x/src/lib.rs"), &src);
        assert!(!found.is_empty(), "evasion not flagged: {name}\n{src}");
    }
}

#[test]
fn the_direct_forms_and_a_block_comment_hiding_nothing_are_still_right() {
    let w = &words()[0];
    // a quoted word inside a block comment is not code
    let commented = format!("/* s == \"{w}\" */\nfn f() {{}}");
    assert_eq!(scan_source(Path::new("a.rs"), &commented), vec![]);
    let nested = format!("/* a /* b */ s == \"{w}\" */\nfn f() {{}}");
    assert_eq!(scan_source(Path::new("a.rs"), &nested), vec![]);
    // but code after a comment on the same line is
    let after = format!("/* c */ fn f(s: &str) -> bool {{ s == \"{w}\" }}");
    assert_eq!(scan_source(Path::new("a.rs"), &after).len(), 1);
}

// ---- the one allow-listed status read ----

fn unknown_word_reader(fn_name: &str) -> String {
    format!(
        "fn {fn_name}(value: &Value) -> bool {{\n    let known = schema_enum_words(\"/$defs/claim/properties/status/enum\");\n    value[\"claims\"][0].get(\"status\").is_some_and(|w| !known.contains(w))\n}}\n"
    )
}

#[test]
fn the_unknown_status_word_read_is_allowed_in_exactly_one_named_function_in_one_file() {
    let ok = unknown_word_reader("reads_unknown_status_word");
    assert_eq!(scan_source(Path::new("src/validate.rs"), &ok), vec![]);
    // the same code moved to another function of the same file
    let moved = unknown_word_reader("some_other_function");
    assert!(!scan_source(Path::new("src/validate.rs"), &moved).is_empty());
    // the same function name in another file
    assert!(!scan_source(Path::new("src/relay.rs"), &ok).is_empty());
    // the exception does not cover a line outside the function
    let outside = format!("{ok}\nfn g(c: &Value) -> bool {{ c[\"status\"].is_null() }}\n");
    assert_eq!(scan_source(Path::new("src/validate.rs"), &outside).len(), 1);
    // nor a compare of a word inside the exception
    let w = &words()[0];
    let with_compare = format!(
        "fn reads_unknown_status_word(v: &Value) -> bool {{\n    let x = schema_enum_words(\"/$defs/claim/properties/status/enum\");\n    v == \"{w}\"\n}}\n"
    );
    assert_eq!(
        scan_source(Path::new("src/validate.rs"), &with_compare).len(),
        0,
        "the named function is exempt as a whole: review is the control for what it does"
    );
}

// ---- stated limits of a scan of source text: these forms are NOT caught ----

#[test]
fn known_limits_are_not_caught_and_are_stated_in_the_crate_docs() {
    // the key found at run time from the schema's own property names, with no literal naming it
    let src = "fn f(schema: &Value, c: &Value) {\n    for key in schema[\"properties\"].as_object().unwrap().keys() {\n        let _ = &c[key.as_str()];\n    }\n}\n";
    assert_eq!(scan_source(Path::new("x.rs"), src), vec![]);
    // and a macro or build script that generates the code is outside a text scan
    let docs =
        std::fs::read_to_string(Path::new(env!("CARGO_MANIFEST_DIR")).join("src/scan.rs")).unwrap();
    assert!(docs.contains("tripwire"));
    assert!(docs.contains("Limits"));
}

#[test]
fn a_symlinked_rs_file_is_refused_not_followed() {
    let t = Tmp::new("scan-link");
    std::fs::write(t.join("real.rs"), "fn f() {}\n").unwrap();
    std::os::unix::fs::symlink(t.join("real.rs"), t.join("link.rs")).unwrap();
    assert!(scan_tree(t.path()).is_err());
}

#[test]
fn test_directories_are_not_scanned() {
    let t = Tmp::new("scan-tests-dir");
    std::fs::create_dir_all(t.join("crate/tests")).unwrap();
    std::fs::write(
        t.join("crate/tests/t.rs"),
        format!("const A: &str = \"{}\";\n", words()[0]),
    )
    .unwrap();
    assert_eq!(scan_tree(t.path()).unwrap(), vec![]);
}
