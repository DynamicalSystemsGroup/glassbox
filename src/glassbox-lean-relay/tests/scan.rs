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
        "let key = \"status\";\nlet d = \"no_result\";\nlet cause = \"timeout\";\n// a comment may say {} freely\nlet open = File::open(p);\nlet opened = \"{}ed\";\n",
        w[0], w[0]
    );
    assert_eq!(scan_text(&clean), vec![], "{clean}");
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
fn the_scan_passes_over_src_of_this_repository() {
    // the crate (its own sources and tests) and the whole src/ tree; a finding here is the F08 failure
    let crate_dir = Path::new(env!("CARGO_MANIFEST_DIR"));
    let src = crate_dir.join("..");
    let found = scan_tree(&src).unwrap();
    assert_eq!(found, vec![], "a status is compared in Rust (F08)");
    // and the scan did look at this crate's files (guards against a scan of an empty tree passing vacuously)
    let mut n = 0;
    fn count(p: &Path, n: &mut usize) {
        for e in std::fs::read_dir(p).unwrap() {
            let e = e.unwrap();
            let t = e.file_type().unwrap();
            if t.is_dir() && e.file_name() != "target" {
                count(&e.path(), n)
            } else if e.path().extension().is_some_and(|x| x == "rs") {
                *n += 1
            }
        }
    }
    count(&src, &mut n);
    assert!(n >= 8, "only {n} .rs files under src/");
}
