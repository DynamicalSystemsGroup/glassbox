//! R7 / F08: no Rust source of this crate compares, matches or parses a status value. The scan runs over `src/` of this
//! crate (test code is exempt: it must name statuses), and each pattern has a planted file it must flag, while clean
//! files pass. A text scan against our own agents, not a security boundary; the byte-identity tests are the behavioural check.

use std::path::{Path, PathBuf};

/// The status words: LD1's four, the export-check values, and a word no list carries.
const WORDS: &str = "proved|open|failed|no_result|accepted|rejected|status-xyz|confirmed|refused|counterexample|all_proved|proved_with_floor_items";

/// A finding: the pattern name and the line.
#[derive(Debug, PartialEq)]
struct Finding {
    pattern: &'static str,
    line: usize,
}

fn is_word_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_' || c == '-'
}

/// Every occurrence of a status word in `line` as a whole word, with the text before and after it.
fn word_hits(line: &str) -> Vec<(usize, usize)> {
    let mut hits = Vec::new();
    for word in WORDS.split('|') {
        let mut from = 0;
        while let Some(i) = line[from..].find(word) {
            let start = from + i;
            let end = start + word.len();
            let before_ok = line[..start]
                .chars()
                .next_back()
                .is_none_or(|c| !is_word_char(c));
            let after_ok = line[end..].chars().next().is_none_or(|c| !is_word_char(c));
            if before_ok && after_ok {
                hits.push((start, end));
            }
            from = end;
        }
    }
    hits
}

/// True if the byte offset sits inside a double-quoted literal (an odd number of quotes before it).
fn in_literal(line: &str, at: usize) -> bool {
    line[..at].matches('"').count() % 2 == 1
}

fn scan_line(line: &str) -> Vec<&'static str> {
    let code = line.trim_start();
    if code.starts_with("//") {
        return Vec::new();
    }
    let mut found = Vec::new();
    // A status word inside a string literal the source authors.
    if word_hits(line).iter().any(|&(s, _)| in_literal(line, s)) {
        found.push("literal-word");
    }
    // A comparison, a match arm or a text method against a status-set word.
    let compact: String = line.split_whitespace().collect::<Vec<_>>().join(" ");
    for marker in [
        "==",
        "!=",
        "=>",
        ".contains(",
        ".starts_with(",
        ".ends_with(",
        ".find(",
        ".eq(",
        ".ne(",
        "matches!(",
    ] {
        if compact.contains(marker) && !word_hits(&compact).is_empty() {
            found.push("word-compare");
            break;
        }
    }
    // A comparison or match on an identifier named status or verdict.
    for ident in ["status", "verdict"] {
        let mut from = 0;
        while let Some(i) = line[from..].find(ident) {
            let start = from + i;
            from = start + ident.len();
            let after = &line[from..];
            let after_word: String = after
                .chars()
                .take_while(|&c| c.is_alphanumeric() || c == '_')
                .collect();
            let rest = after[after_word.len()..].trim_start();
            let before = line[..start].trim_end();
            if !in_literal(line, start)
                && (rest.starts_with("==")
                    || rest.starts_with("!=")
                    || before.ends_with("==")
                    || before.ends_with("!=")
                    || (before.ends_with("match") && after_word.is_empty()))
            {
                found.push("ident-compare");
            }
        }
    }
    // A type named Status or Verdict.
    for head in ["enum ", "struct "] {
        if let Some(i) = line.find(head) {
            let name: String = line[i + head.len()..]
                .chars()
                .take_while(|&c| c.is_alphanumeric() || c == '_')
                .collect();
            if name.ends_with("Status") || name.ends_with("Verdict") {
                found.push("type");
            }
        }
    }
    if line.contains("Status::") || line.contains("Verdict::") {
        found.push("type");
    }
    // Reading a status field by name from loose JSON.
    for field in ["status", "export_check", "floor_items"] {
        if line.contains(&format!(".get(\"{field}\")")) || line.contains(&format!("[\"{field}\"]"))
        {
            found.push("field-read");
        }
    }
    // Pulling in a file from an exempt directory.
    if line.contains("#[path")
        || line.contains("include_str!")
        || line.contains("include_bytes!")
        || line.contains("include!(")
    {
        found.push("include");
    }
    found.sort_unstable();
    found.dedup();
    found
}

/// The crate's own typed spellings: a claim word variant anywhere, a disposition variant outside `exit_code` (the one
/// mapping Rust does), and a `.status` field access (a method call `.status(` is the relay seam and is not one).
fn scan_typed(line: &str, in_exit_code: bool) -> Vec<&'static str> {
    let mut found = Vec::new();
    if line.trim_start().starts_with("//") {
        return found;
    }
    if line.contains("ClaimWord::") || (!in_exit_code && line.contains("Disposition::")) {
        found.push("variant");
    }
    let mut from = 0;
    while let Some(i) = line[from..].find(".status") {
        let end = from + i + ".status".len();
        let next = line[end..].chars().next();
        if next.is_none_or(|c| !(c.is_alphanumeric() || c == '_' || c == '(')) {
            found.push("status-field");
        }
        from = end;
    }
    found
}

fn scan_source(text: &str) -> Vec<Finding> {
    let mut out = Vec::new();
    let mut in_exit_code = false;
    for (n, line) in text.lines().enumerate() {
        if line.starts_with("pub fn exit_code") {
            in_exit_code = true;
        }
        let mut found = scan_line(line);
        found.extend(scan_typed(line, in_exit_code));
        if in_exit_code && line == "}" {
            in_exit_code = false;
        }
        for pattern in found {
            out.push(Finding {
                pattern,
                line: n + 1,
            });
        }
    }
    out
}

fn rust_files(dir: &Path, out: &mut Vec<PathBuf>) {
    for entry in std::fs::read_dir(dir).unwrap() {
        let path = entry.unwrap().path();
        let meta = std::fs::symlink_metadata(&path).unwrap();
        assert!(
            !meta.file_type().is_symlink(),
            "a symbolic link in the scanned tree: {path:?}"
        );
        if meta.is_dir() {
            rust_files(&path, out);
        } else if path.extension().is_some_and(|e| e == "rs") {
            out.push(path);
        }
    }
}

#[test]
fn the_crate_source_passes_the_scan() {
    let mut files = Vec::new();
    rust_files(
        &Path::new(env!("CARGO_MANIFEST_DIR")).join("src"),
        &mut files,
    );
    assert!(
        files.len() >= 6,
        "the scan saw the crate's sources: {files:?}"
    );
    let mut findings = Vec::new();
    for file in files {
        for f in scan_source(&std::fs::read_to_string(&file).unwrap()) {
            findings.push(format!("{}:{}: {}", file.display(), f.line, f.pattern));
        }
    }
    assert!(
        findings.is_empty(),
        "status-compared:\n{}",
        findings.join("\n")
    );
}

/// Planted sources: (name, source, the pattern that must flag it, or None if it must pass).
fn planted() -> Vec<(&'static str, &'static str, Option<&'static str>)> {
    vec![
        (
            "clean",
            "fn main() { let n = 1; if n == 2 { println!(\"x\"); } }",
            None,
        ),
        ("clean-comment", "// a status is proved only by Lean", None),
        (
            "clean-identifier-word",
            "fn f(proved_count: u8) -> u8 { proved_count + 1 }",
            None,
        ),
        (
            "eq",
            "fn f(s: &str) -> bool { s == \"proved\" }",
            Some("word-compare"),
        ),
        (
            "ne-left",
            "fn f(s: &str) -> bool { \"failed\" != s }",
            Some("word-compare"),
        ),
        (
            "match-arm",
            "fn f(s: &str) -> u8 { match s { \"failed\" => 1, _ => 0 } }",
            Some("word-compare"),
        ),
        (
            "or-arm",
            "fn f(s: &str) -> u8 { match s { \"a\" | \"open\" => 1, _ => 0 } }",
            Some("word-compare"),
        ),
        (
            "contains",
            "fn f(r: &str) -> bool { r.contains(\"no_result\") }",
            Some("word-compare"),
        ),
        (
            "starts-with",
            "fn f(r: &str) -> bool { r.starts_with(\"not proved\") }",
            Some("word-compare"),
        ),
        (
            "matches-macro",
            "fn f(s: &str) -> bool { matches!(s, \"proved\") }",
            Some("word-compare"),
        ),
        (
            "unseen-word",
            "fn f(s: &str) -> bool { s == \"status-xyz\" }",
            Some("word-compare"),
        ),
        (
            "literal",
            "fn f() -> &'static str { \"proved\" }",
            Some("literal-word"),
        ),
        (
            "ident",
            "fn f(status: &str, other: &str) -> bool { status == other }",
            Some("ident-compare"),
        ),
        (
            "ident-match",
            "fn f(verdict: u8) -> u8 { match verdict { _ => 0 } }",
            Some("ident-compare"),
        ),
        ("enum", "enum Status { A, B }", Some("type")),
        (
            "type-path",
            "fn f() { let _ = Verdict::Proved; }",
            Some("type"),
        ),
        (
            "field-read",
            "fn f(v: &Json) { let _ = v.get(\"status\"); }",
            Some("field-read"),
        ),
        (
            "index-read",
            "fn f(v: &Json) { let _ = v[\"floor_items\"]; }",
            Some("field-read"),
        ),
        (
            "variant-matches",
            "fn f(c: &C) -> bool { matches!(c.word, ClaimWord::Proved) }",
            Some("variant"),
        ),
        (
            "variant-split-over-lines",
            "fn f(c: &C) -> bool {\n    matches!(\n        c.word,\n        ClaimWord::Failed\n    )\n}",
            Some("variant"),
        ),
        (
            "disposition-variant-outside-exit-code",
            "fn f(d: D) -> bool { d == Disposition::AllProved }",
            Some("variant"),
        ),
        (
            "disposition-variant-inside-exit-code",
            "pub fn exit_code(p: &P) -> i32 {\n    match p.d() {\n        Disposition::AllProved => 0,\n        Disposition::Open => 11,\n    }\n}",
            None,
        ),
        (
            "disposition-after-exit-code",
            "pub fn exit_code(p: &P) -> i32 {\n    0\n}\nfn g(d: D) -> bool { matches!(d, Disposition::Open) }",
            Some("variant"),
        ),
        (
            "status-field-access",
            "fn f(c: &C) -> bool { let s = &c.status; true }",
            Some("status-field"),
        ),
        (
            "status-field-split",
            "fn f(c: &C) {\n    let s = c\n        .status;\n}",
            Some("status-field"),
        ),
        (
            "status-method-call-is-not-a-field",
            "fn f(r: &R) { let _ = r.status(p); let _ = r.status_of(p); }",
            None,
        ),
        (
            "path-attr",
            "#[path = \"../tests/exempt.rs\"] mod m;",
            Some("include"),
        ),
        (
            "include",
            "const X: &str = include_str!(\"x\");",
            Some("include"),
        ),
    ]
}

#[test]
fn every_planted_file_is_flagged_as_its_row_says() {
    for (name, source, expect) in planted() {
        let findings = scan_source(source);
        match expect {
            None => assert!(findings.is_empty(), "{name}: should pass, got {findings:?}"),
            Some(pattern) => assert!(
                findings.iter().any(|f| f.pattern == pattern),
                "{name}: expected {pattern}, got {findings:?}"
            ),
        }
    }
}

#[test]
fn a_planted_file_in_the_tree_fails_the_tree_scan() {
    // The tree scan is the same function over a real file on disk: plant one in a scratch copy and scan it.
    let dir =
        Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("u3-scan-{}", std::process::id()));
    std::fs::create_dir_all(dir.join("src")).unwrap();
    std::fs::write(
        dir.join("src").join("planted.rs"),
        "fn f(s: &str) -> bool { s == \"proved\" }\n",
    )
    .unwrap();
    let mut files = Vec::new();
    rust_files(&dir.join("src"), &mut files);
    let findings: Vec<_> = files
        .iter()
        .flat_map(|f| scan_source(&std::fs::read_to_string(f).unwrap()))
        .collect();
    assert!(
        findings.iter().any(|f| f.pattern == "word-compare"),
        "{findings:?}"
    );
}
