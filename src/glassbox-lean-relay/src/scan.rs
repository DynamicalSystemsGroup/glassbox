//! The no-status-parse scan (F08): no Rust source under `src/` compares, matches or names a status word.
//!
//! The words come from the contract's schema (statuses and dispositions), so this file names none of them. The relay's own
//! fault word is allowed: the relay emits it and never tests for it. The scan is line based and conservative; it is a
//! guard against the obvious, and the trust review covers what a line scan cannot see.

use crate::validate::schema_enum_words;
use std::path::{Path, PathBuf};

#[derive(Debug, PartialEq, Eq)]
pub struct Finding {
    pub file: PathBuf,
    pub line: usize,
    pub text: String,
}

fn forbidden_words() -> Vec<String> {
    let mut w = schema_enum_words("/$defs/claim/properties/status/enum");
    w.extend(schema_enum_words(
        "/$defs/file_reply/properties/disposition/enum",
    ));
    w.retain(|x| x != "no_result");
    w
}

/// The line with each string literal blanked out, and the literals' contents.
fn split_literals(line: &str) -> (String, Vec<String>) {
    let chars: Vec<char> = line.chars().collect();
    let (mut code, mut lits) = (String::new(), Vec::new());
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == '\'' && i + 2 < chars.len() && chars[i + 2] == '\'' {
            code.push_str("   "); // a char literal such as '"'
            i += 3;
        } else if chars[i] == '"' {
            let mut lit = String::new();
            i += 1;
            while i < chars.len() && chars[i] != '"' {
                if chars[i] == '\\' && i + 1 < chars.len() {
                    lit.push(chars[i]);
                    i += 1;
                }
                lit.push(chars[i]);
                i += 1;
            }
            i += 1;
            code.push_str("\"\"");
            lits.push(lit);
        } else {
            code.push(chars[i]);
            i += 1;
        }
    }
    (code, lits)
}

fn has_word(code: &str, word: &str) -> bool {
    let is_id = |c: char| c.is_alphanumeric() || c == '_';
    code.match_indices(word).any(|(i, _)| {
        !code[..i].chars().next_back().is_some_and(is_id)
            && !code[i + word.len()..].chars().next().is_some_and(is_id)
    })
}

/// Scan one source text; one finding per offending line, with its 1-based number.
pub fn scan_text(text: &str) -> Vec<(usize, String)> {
    let words = forbidden_words();
    let mut found = Vec::new();
    for (n, line) in text.lines().enumerate() {
        if line.trim_start().starts_with("//") {
            continue;
        }
        let (code, lits) = split_literals(line);
        let by_literal = lits.iter().any(|l| words.iter().any(|w| l == w));
        let by_type = has_word(&code, "Status") || has_word(&code, "Disposition");
        let compares = ["==", "!=", "match ", "matches!", "assert_eq", "assert_ne"]
            .iter()
            .any(|t| code.contains(t));
        let by_compare = has_word(&code, "status") && compares;
        if by_literal || by_type || by_compare {
            found.push((n + 1, line.trim().to_string()));
        }
    }
    found
}

/// Scan every `.rs` file under `root` (not `target`, `.git` or `.lake`).
pub fn scan_tree(root: &Path) -> std::io::Result<Vec<Finding>> {
    let mut out = Vec::new();
    let mut entries: Vec<_> = std::fs::read_dir(root)?.collect::<Result<_, _>>()?;
    entries.sort_by_key(|e| e.file_name());
    for e in entries {
        let path = e.path();
        let ft = e.file_type()?;
        if ft.is_dir() {
            if !matches!(e.file_name().to_str(), Some("target" | ".git" | ".lake")) {
                out.extend(scan_tree(&path)?);
            }
        } else if ft.is_file() && path.extension().is_some_and(|x| x == "rs") {
            let text = String::from_utf8_lossy(&std::fs::read(&path)?).into_owned();
            for (line, text) in scan_text(&text) {
                out.push(Finding {
                    file: path.clone(),
                    line,
                    text,
                });
            }
        }
    }
    Ok(out)
}
