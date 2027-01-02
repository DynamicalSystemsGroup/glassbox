//! The no-status-parse scan (F08): no Rust source under `src/` reads, compares, matches, builds or names a status word.
//!
//! This scan is a tripwire, not a proof: review is the control. A pass certifies "none of the forms listed below occurs
//! outside the one allow-listed function", not "the crate does not parse a status".
//!
//! What it flags, in code outside strings and comments (a real lexer pass: block comments nest, raw and multi-line
//! strings, byte strings, escapes and line continuations are decoded first):
//! - a string literal (or a line of one) equal, ignoring case, to a status or disposition word of the schema, or to the
//!   key names `status` and `disposition`; a literal that is a fragment (three characters or more, a prefix or a suffix)
//!   of one of them, which catches a word built from pieces; a JSON pointer into the schema through either key;
//! - `concat!`, `stringify!`, `.concat(`, `from_utf8`, `from_utf16`, `from_u32`, `char::from`, `from_digit` and `as char`
//!   (ways to spell a word without writing it);
//! - a call of `schema_enum_words` whose argument is not a literal;
//! - the type names `Status` and `Disposition`, a `.status` access, a `status:` field, and the word `status` on a line
//!   that compares, matches or asserts.
//!
//! The words come from the contract's schema at run time, so this file writes none of them. The relay's own fault word
//! is allowed (it emits it and never tests for it).
//!
//! The one exception in the relay's logic: the unknown-status-word read in `validate.rs`, function
//! `reads_unknown_status_word`. Two functions of this file are also listed, because the scan must name the schema's own
//! pointers (`tripwire_words`) and turn an escape into a character (`hex_char`). An exception covers the whole function;
//! what happens inside it is for the reviewer.
//!
//! Limits: a text scan cannot see a key or word found at run time with no literal naming it (a schema's property names
//! iterated, a file or environment read), a macro or build script that generates code, code in a dependency, a literal
//! split into three or more pieces each shorter than three characters, or a function hidden behind an identifier that
//! this list does not contain. Directories named `tests`, `target`, `.git` and `.lake` are not scanned, at any depth:
//! test code names the fields it checks, and a hidden `tests` directory inside a source directory would escape (known
//! limit; the scan of the relay's own tests is the reviewer's). A symlinked `.rs` file is refused, not followed.
//! Further known limits of a hint scan, accepted by the office because the no-status-parse guarantee rests on the
//! contract and the byte-identity test, not on this scan: an exception covers the whole line it starts on, so code after
//! the allow-listed function's closing brace on the same line is exempt; a finding is attributed by line, not by token;
//! a status written inside a string that is itself parsed or formatted later (an embedded-literal form) is not seen;
//! `include!` of a non-`.rs` file and any file not ending in `.rs` are not scanned.

//!
//! Scope: each crate owns its scan. This one covers this crate's own `src/` and never a sibling crate's (`own_src_dir`).
//! The MCP crate is covered by its own scan, which allows the contract's disposition-to-exit-code map (Rust may map
//! only the `disposition` field) and the tool and command name; neither crate may read a status word per claim.

use crate::validate::schema_enum_words;
use std::path::{Path, PathBuf};

/// The one directory the repository scan covers: this crate's own `src/`, never the parent `src/` of the workspace.
pub fn own_src_dir() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("src")
}

#[derive(Debug, PartialEq, Eq)]
pub struct Finding {
    pub file: PathBuf,
    pub line: usize,
    pub text: String,
}

/// The functions allowed to name a status key or word: (file name ends with, function).
const ALLOWED_FUNCTIONS: &[(&str, &str)] = &[
    ("validate.rs", "reads_unknown_status_word"),
    ("scan.rs", "tripwire_words"),
    ("scan.rs", "hex_char"),
];

/// Every word the scan watches for, taken from the schema.
struct Words {
    /// The status and disposition words (without the relay's own fault word).
    values: Vec<String>,
    /// The two key names.
    keys: Vec<String>,
    /// The key names with a capital, for the type names.
    types: Vec<String>,
}

fn tripwire_words() -> Words {
    let pointers = [
        "/$defs/claim/properties/status/enum",
        "/$defs/file_reply/properties/disposition/enum",
    ];
    let mut values = Vec::new();
    let mut keys = Vec::new();
    for p in pointers {
        values.extend(schema_enum_words(p));
        // `/.../<key>/enum`
        if let Some(key) = p.rsplit('/').nth(1) {
            keys.push(key.to_string());
        }
    }
    values.retain(|x| x != "no_result");
    let types = keys
        .iter()
        .map(|k| {
            let mut c = k.chars();
            c.next()
                .map(|f| f.to_uppercase().chain(c).collect())
                .unwrap_or_default()
        })
        .collect();
    Words {
        values,
        keys,
        types,
    }
}

struct Lexed {
    /// The source with comments removed and every literal replaced by `""`; newlines are kept.
    code: String,
    /// Literals, decoded, with the 1-based line they start on.
    literals: Vec<(usize, String)>,
}

/// The character a hex escape in a literal stands for (the lexer decodes escapes; this is its one char-from-number).
fn hex_char(h: &str) -> Option<char> {
    u32::from_str_radix(h, 16).ok().and_then(char::from_u32)
}

fn is_id(c: char) -> bool {
    c.is_alphanumeric() || c == '_'
}

fn lex(text: &str) -> Lexed {
    let ch: Vec<char> = text.chars().collect();
    let mut code = String::new();
    let mut literals = Vec::new();
    let mut line = 1usize;
    let mut i = 0;
    while i < ch.len() {
        let c = ch[i];
        if c == '\n' {
            line += 1;
            code.push('\n');
            i += 1;
        } else if c == '/' && ch.get(i + 1) == Some(&'/') {
            while i < ch.len() && ch[i] != '\n' {
                i += 1;
            }
        } else if c == '/' && ch.get(i + 1) == Some(&'*') {
            let mut depth = 0;
            while i < ch.len() {
                if ch[i] == '/' && ch.get(i + 1) == Some(&'*') {
                    depth += 1;
                    i += 2;
                } else if ch[i] == '*' && ch.get(i + 1) == Some(&'/') {
                    depth -= 1;
                    i += 2;
                    if depth == 0 {
                        break;
                    }
                } else {
                    if ch[i] == '\n' {
                        line += 1;
                        code.push('\n');
                    }
                    i += 1;
                }
            }
            code.push(' ');
        } else if let Some((start, hashes)) = raw_string_start(&ch, i) {
            // r"..." and r#"..."#, with an optional b before
            let begin_line = line;
            let mut j = start;
            let mut body = String::new();
            loop {
                if j >= ch.len() {
                    break;
                }
                if ch[j] == '"' && (0..hashes).all(|k| ch.get(j + 1 + k) == Some(&'#')) {
                    j += 1 + hashes;
                    break;
                }
                if ch[j] == '\n' {
                    line += 1;
                    code.push('\n');
                }
                body.push(ch[j]);
                j += 1;
            }
            code.push_str("\"\"");
            literals.push((begin_line, body));
            i = j;
        } else if c == '"' {
            let begin_line = line;
            let mut body = String::new();
            i += 1;
            while i < ch.len() && ch[i] != '"' {
                if ch[i] == '\\' && i + 1 < ch.len() {
                    i += 1;
                    match ch[i] {
                        'n' => body.push('\n'),
                        'r' => body.push('\r'),
                        't' => body.push('\t'),
                        '0' => body.push('\0'),
                        '\\' => body.push('\\'),
                        '\'' => body.push('\''),
                        '"' => body.push('"'),
                        'x' => {
                            let h: String = ch[i + 1..(i + 3).min(ch.len())].iter().collect();
                            if let Some(c) = hex_char(&h) {
                                body.push(c);
                            }
                            i += 2;
                        }
                        'u' if ch.get(i + 1) == Some(&'{') => {
                            let mut j = i + 2;
                            let mut h = String::new();
                            while j < ch.len() && ch[j] != '}' {
                                if ch[j] != '_' {
                                    h.push(ch[j]);
                                }
                                j += 1;
                            }
                            if let Some(c) = hex_char(&h) {
                                body.push(c);
                            }
                            i = j;
                        }
                        '\n' | '\r' => {
                            // a line continuation: the newline and the white space after it are not part of the value
                            while i < ch.len() && ch[i].is_whitespace() {
                                if ch[i] == '\n' {
                                    line += 1;
                                    code.push('\n');
                                }
                                i += 1;
                            }
                            i -= 1;
                        }
                        other => body.push(other),
                    }
                    i += 1;
                } else {
                    if ch[i] == '\n' {
                        line += 1;
                        code.push('\n');
                    }
                    body.push(ch[i]);
                    i += 1;
                }
            }
            i += 1;
            code.push_str("\"\"");
            literals.push((begin_line, body));
        } else if c == '\'' {
            // a char literal ('x', '\n', '"') or a lifetime
            if ch.get(i + 1) == Some(&'\\') {
                let mut j = i + 2;
                while j < ch.len() && ch[j] != '\'' {
                    j += 1;
                }
                code.push_str("   ");
                i = j + 1;
            } else if ch.get(i + 2) == Some(&'\'') {
                code.push_str("   ");
                i += 3;
            } else {
                code.push('\'');
                i += 1;
            }
        } else {
            code.push(c);
            i += 1;
        }
    }
    Lexed { code, literals }
}

/// If a raw string starts at `i` (`r"`, `r#"`, `br"`), the index of its first body character and its hash count.
fn raw_string_start(ch: &[char], i: usize) -> Option<(usize, usize)> {
    if i > 0 && is_id(ch[i - 1]) {
        return None;
    }
    let mut j = i;
    if ch.get(j) == Some(&'b') {
        j += 1;
    }
    if ch.get(j) != Some(&'r') {
        return None;
    }
    j += 1;
    let mut hashes = 0;
    while ch.get(j) == Some(&'#') {
        hashes += 1;
        j += 1;
    }
    (ch.get(j) == Some(&'"')).then_some((j + 1, hashes))
}

fn has_word(code: &str, word: &str) -> bool {
    code.match_indices(word).any(|(i, _)| {
        !code[..i].chars().next_back().is_some_and(is_id)
            && !code[i + word.len()..].chars().next().is_some_and(is_id)
    })
}

/// For each 1-based line, the name of the innermost function that is open at the start of the line.
fn function_at_line_starts(code: &str) -> Vec<Option<String>> {
    let mut stack: Vec<(String, usize)> = Vec::new();
    let mut pending: Option<String> = None;
    let mut depth = 0usize;
    let mut out = vec![None];
    for l in code.split('\n') {
        out.push(stack.last().map(|(n, _)| n.clone()));
        let chars: Vec<char> = l.chars().collect();
        let mut i = 0;
        while i < chars.len() {
            if chars[i] == 'f'
                && chars.get(i + 1) == Some(&'n')
                && chars.get(i + 2) == Some(&' ')
                && (i == 0 || !is_id(chars[i - 1]))
            {
                let name: String = chars[i + 3..].iter().take_while(|c| is_id(**c)).collect();
                if !name.is_empty() {
                    pending = Some(name);
                }
                i += 3;
                continue;
            }
            match chars[i] {
                '{' => {
                    if let Some(n) = pending.take() {
                        stack.push((n, depth));
                    }
                    depth += 1;
                }
                '}' => {
                    depth = depth.saturating_sub(1);
                    if stack.last().is_some_and(|(_, d)| *d == depth) {
                        stack.pop();
                    }
                }
                ';' => pending = None,
                _ => {}
            }
            i += 1;
        }
    }
    out
}

/// Scan one source text as the file `file`; one finding per offending line, with its 1-based number.
pub fn scan_source(file: &Path, text: &str) -> Vec<(usize, String)> {
    let w = tripwire_words();
    let lexed = lex(text);
    let fns = function_at_line_starts(&lexed.code);
    let allowed = |line: usize| {
        let Some(Some(name)) = fns.get(line) else {
            return false;
        };
        ALLOWED_FUNCTIONS
            .iter()
            .any(|(f, n)| file.ends_with(f) && n == name)
    };
    let watched: Vec<&String> = w.values.iter().chain(w.keys.iter()).collect();
    let mut bad = std::collections::BTreeSet::new();

    for (line, lit) in &lexed.literals {
        let hit = lit
            .lines()
            .chain(std::iter::once(lit.as_str()))
            .any(|l_exact| {
                let l = l_exact.trim().to_lowercase();
                let exact = l_exact.trim();
                watched.iter().any(|k| {
                    **k == l
                    // a piece of a single-token word, in the case it is written in (a word built from pieces)
                    || (!k.contains('_')
                        && exact.chars().count() >= 3
                        && (k.starts_with(exact) || k.ends_with(exact)))
                    || l.contains(&format!("/{k}/"))
                    || l.ends_with(&format!("/{k}"))
                })
            });
        if hit {
            bad.insert(*line);
        }
    }
    let compares = ["==", "!=", "match ", "matches!", "assert_eq", "assert_ne"];
    let spellers = [
        "concat!",
        "stringify!",
        ".concat(",
        "from_utf8",
        "from_utf16",
        "from_u32",
        "char::from",
        "from_digit",
        " as char",
    ];
    for (n, code) in lexed.code.split('\n').enumerate() {
        let line = n + 1;
        let defines_reader = code.contains("fn schema_enum_words");
        let by_type = w.types.iter().any(|t| has_word(code, t));
        let by_field = w
            .keys
            .iter()
            .any(|k| code.contains(&format!(".{k}")) || code.contains(&format!("{k}:")));
        let by_compare =
            w.keys.iter().any(|k| has_word(code, k)) && compares.iter().any(|t| code.contains(t));
        let by_speller = spellers.iter().any(|s| code.contains(s));
        let by_reader_call = !defines_reader
            && code
                .match_indices("schema_enum_words(")
                .any(|(i, m)| !code[i + m.len()..].starts_with("\"\""));
        if by_type || by_field || by_compare || by_speller || by_reader_call {
            bad.insert(line);
        }
    }

    let lines: Vec<&str> = text.lines().collect();
    bad.into_iter()
        .filter(|l| !allowed(*l))
        .map(|l| {
            (
                l,
                lines
                    .get(l - 1)
                    .map(|s| s.trim().to_string())
                    .unwrap_or_default(),
            )
        })
        .collect()
}

/// Scan one source text with no file context (no exception applies).
pub fn scan_text(text: &str) -> Vec<(usize, String)> {
    scan_source(Path::new(""), text)
}

const SKIPPED_DIRS: &[&str] = &["target", ".git", ".lake", "tests"];

/// The `.rs` files `scan_tree` looks at under `root`.
pub fn scanned_files(root: &Path) -> std::io::Result<Vec<PathBuf>> {
    let mut v = Vec::new();
    let mut entries: Vec<_> = std::fs::read_dir(root)?.collect::<Result<_, _>>()?;
    entries.sort_by_key(|e| e.file_name());
    for e in entries {
        let path = e.path();
        let ft = e.file_type()?;
        if ft.is_dir() {
            if !e
                .file_name()
                .to_str()
                .is_some_and(|n| SKIPPED_DIRS.contains(&n))
            {
                v.extend(scanned_files(&path)?);
            }
        } else if ft.is_symlink() && path.extension().is_some_and(|x| x == "rs") {
            return Err(std::io::Error::other(format!(
                "{} is a symlink: the scan does not follow links",
                path.display()
            )));
        } else if ft.is_file() && path.extension().is_some_and(|x| x == "rs") {
            v.push(path);
        }
    }
    Ok(v)
}

/// Scan every `.rs` file under `root` (not in `target`, `.git`, `.lake` or `tests` directories).
pub fn scan_tree(root: &Path) -> std::io::Result<Vec<Finding>> {
    let mut out = Vec::new();
    for path in scanned_files(root)? {
        let text = std::fs::read_to_string(&path)?;
        for (line, text) in scan_source(&path, &text) {
            out.push(Finding {
                file: path.clone(),
                line,
                text,
            });
        }
    }
    Ok(out)
}
