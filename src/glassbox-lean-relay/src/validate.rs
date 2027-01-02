//! Deciding whether bytes are a v0 file reply, by the contract's own schema (embedded), never by a status in Rust.
//!
//! The closed lists (statuses, dispositions, causes, floor kinds) live in the schema and are read from it at run time, so
//! no status word is written in this crate (F08). The relay asks "does this validate, and does it name the declaration
//! that was asked for"; it never asks what the status is.

use crate::cause::Cause;
use serde_json::Value;
use std::collections::HashSet;
use std::sync::OnceLock;

const SCHEMA_TEXT: &str = include_str!("../../../docs/design/contracts/lean-status.schema.json");

#[derive(Debug, PartialEq, Eq)]
pub enum Verdict {
    /// The bytes are a v0 file reply that names the requested declaration.
    Valid,
    /// They are not; the relay emits the reply-level `no_result` with this cause.
    Fault(Cause),
}

fn schema() -> &'static Value {
    static S: OnceLock<Value> = OnceLock::new();
    S.get_or_init(|| serde_json::from_str(SCHEMA_TEXT).expect("the embedded schema is JSON"))
}

/// The words of a closed list in the embedded schema, at a JSON pointer such as `/$defs/cause/enum`.
pub fn schema_enum_words(pointer: &str) -> Vec<String> {
    schema()
        .pointer(pointer)
        .and_then(Value::as_array)
        .map(|a| {
            a.iter()
                .filter_map(|w| w.as_str().map(str::to_string))
                .collect()
        })
        .unwrap_or_default()
}

/// Classify the library's stdout.
pub fn classify(bytes: &[u8], requested_declaration: &str) -> Verdict {
    let malformed = Verdict::Fault(Cause::MalformedOutput);
    let Ok(value) = serde_json::from_slice::<Value>(bytes) else {
        return malformed;
    };
    // a second value under the same key, or a key hidden behind an escape, could read differently to a later reader
    if !keys_are_plain_and_unique(bytes) {
        return malformed;
    }
    if value.get("version") != schema().pointer("/$defs/version/const") {
        return malformed;
    }
    if reads_unknown_status_word(&value) {
        return Verdict::Fault(Cause::UnknownStatusWord);
    }
    let root = schema();
    let Some(file_reply) = root.pointer("/$defs/file_reply") else {
        return malformed;
    };
    if !valid(root, file_reply, &value) {
        return malformed;
    }
    // the reply must speak of the declaration that was asked for (names are compared, never statuses)
    // `*` asks for every top-level theorem: the reply must then hold at least one claim
    let names_it = value
        .get("claims")
        .and_then(Value::as_array)
        .is_some_and(|cs| {
            if requested_declaration == "*" {
                !cs.is_empty()
            } else {
                cs.iter().any(|c| {
                    c.get("declaration").and_then(Value::as_str) == Some(requested_declaration)
                })
            }
        });
    if !names_it {
        return Verdict::Fault(Cause::DeclarationAbsent);
    }
    Verdict::Valid
}

/// THE one allow-listed status read of the crate (F08; named in the scan). A word outside the schema's closed list of
/// statuses is its own cause, `unknown_status_word`; the only way to tell it from a malformed reply is to look at the
/// word. It tests membership in the schema's own list and returns a flag: it never maps a status, never defaults one and
/// never decides one. Everything that reads a claim's status must stay inside this function.
fn reads_unknown_status_word(value: &Value) -> bool {
    let known = schema_enum_words("/$defs/claim/properties/status/enum");
    value
        .get("claims")
        .and_then(Value::as_array)
        .is_some_and(|claims| {
            claims.iter().any(|claim| {
                claim
                    .get("status")
                    .and_then(Value::as_str)
                    .is_some_and(|word| !known.iter().any(|k| k == word))
            })
        })
}

/// True when no object in the JSON text repeats a key and no key is written with an escape.
fn keys_are_plain_and_unique(bytes: &[u8]) -> bool {
    struct Frame {
        is_object: bool,
        expect_key: bool,
        keys: HashSet<Vec<u8>>,
    }
    let mut stack: Vec<Frame> = Vec::new();
    let mut i = 0;
    while i < bytes.len() {
        match bytes[i] {
            b'{' => stack.push(Frame {
                is_object: true,
                expect_key: true,
                keys: HashSet::new(),
            }),
            b'[' => stack.push(Frame {
                is_object: false,
                expect_key: false,
                keys: HashSet::new(),
            }),
            b'}' | b']' => {
                stack.pop();
            }
            b',' => {
                if let Some(f) = stack.last_mut() {
                    f.expect_key = f.is_object;
                }
            }
            b'"' => {
                let start = i + 1;
                i += 1;
                let mut escaped = false;
                while i < bytes.len() && bytes[i] != b'"' {
                    if bytes[i] == b'\\' {
                        escaped = true;
                        i += 1;
                    }
                    i += 1;
                }
                if let Some(f) = stack.last_mut() {
                    if f.is_object && f.expect_key {
                        if escaped || !f.keys.insert(bytes[start..i.min(bytes.len())].to_vec()) {
                            return false;
                        }
                        f.expect_key = false;
                    }
                }
            }
            _ => {}
        }
        i += 1;
    }
    true
}

/// A small interpreter for the JSON Schema keywords the contract's schema uses. Anything else in the reachable part of
/// the schema is reported by `unsupported_keywords`, and a unit test keeps that list empty.
fn valid(root: &Value, schema: &Value, inst: &Value) -> bool {
    let obj = match schema {
        Value::Bool(b) => return *b,
        Value::Object(o) => o,
        _ => return false,
    };
    for (kw, arg) in obj {
        let ok = match kw.as_str() {
            "$ref" => resolve(root, arg).is_some_and(|s| valid(root, s, inst)),
            "type" => arg.as_str().is_some_and(|t| type_is(t, inst)),
            "const" => inst == arg,
            "enum" => arg.as_array().is_some_and(|a| a.contains(inst)),
            "required" => match (inst.as_object(), arg.as_array()) {
                (Some(o), Some(names)) => names
                    .iter()
                    .all(|n| n.as_str().is_some_and(|n| o.contains_key(n))),
                (None, _) => true,
                _ => false,
            },
            "properties" => match (inst.as_object(), arg.as_object()) {
                (Some(o), Some(props)) => props
                    .iter()
                    .all(|(k, s)| o.get(k).is_none_or(|v| valid(root, s, v))),
                _ => true,
            },
            "additionalProperties" => match (
                inst.as_object(),
                obj.get("properties").and_then(Value::as_object),
            ) {
                (Some(o), props) => o
                    .iter()
                    .filter(|(k, _)| props.is_none_or(|p| !p.contains_key(*k)))
                    .all(|(_, v)| valid(root, arg, v)),
                _ => true,
            },
            "items" => inst
                .as_array()
                .is_none_or(|a| a.iter().all(|v| valid(root, arg, v))),
            "contains" => inst
                .as_array()
                .is_none_or(|a| a.iter().any(|v| valid(root, arg, v))),
            "minItems" => inst
                .as_array()
                .is_none_or(|a| Some(a.len() as u64) >= arg.as_u64()),
            "maxItems" => inst
                .as_array()
                .is_none_or(|a| Some(a.len() as u64) <= arg.as_u64()),
            "minLength" => inst
                .as_str()
                .is_none_or(|s| Some(s.chars().count() as u64) >= arg.as_u64()),
            "minimum" => inst
                .as_f64()
                .is_none_or(|n| arg.as_f64().is_some_and(|m| n >= m)),
            "allOf" => arg
                .as_array()
                .is_some_and(|a| a.iter().all(|s| valid(root, s, inst))),
            "oneOf" => arg
                .as_array()
                .is_some_and(|a| a.iter().filter(|s| valid(root, s, inst)).count() == 1),
            "if" => {
                let branch = if valid(root, arg, inst) {
                    "then"
                } else {
                    "else"
                };
                obj.get(branch).is_none_or(|b| valid(root, b, inst))
            }
            "then" | "else" => true, // applied with their `if`
            "$schema" | "$defs" | "title" | "description" => true,
            _ => false, // an unknown keyword never passes silently
        };
        if !ok {
            return false;
        }
    }
    true
}

fn type_is(t: &str, v: &Value) -> bool {
    match t {
        "object" => v.is_object(),
        "array" => v.is_array(),
        "string" => v.is_string(),
        "boolean" => v.is_boolean(),
        "null" => v.is_null(),
        "number" => v.is_number(),
        "integer" => v.is_i64() || v.is_u64() || v.as_f64().is_some_and(|f| f.fract() == 0.0),
        _ => false,
    }
}

fn resolve<'a>(root: &'a Value, r: &Value) -> Option<&'a Value> {
    root.pointer(r.as_str()?.strip_prefix('#')?)
}

/// Keywords in the part of the schema a file reply reaches that `valid` does not know.
pub fn unsupported_keywords() -> Vec<String> {
    fn walk(root: &Value, s: &Value, seen: &mut HashSet<String>, out: &mut Vec<String>) {
        let Value::Object(o) = s else { return };
        for (k, v) in o {
            match k.as_str() {
                "$ref" => {
                    if let Some(r) = v.as_str() {
                        if seen.insert(r.to_string()) {
                            if let Some(t) = resolve(root, v) {
                                walk(root, t, seen, out);
                            }
                        }
                    }
                }
                "properties" => v
                    .as_object()
                    .into_iter()
                    .flatten()
                    .for_each(|(_, s)| walk(root, s, seen, out)),
                "items" | "contains" | "if" | "then" | "else" | "additionalProperties" => {
                    walk(root, v, seen, out)
                }
                "allOf" | "oneOf" => v
                    .as_array()
                    .into_iter()
                    .flatten()
                    .for_each(|s| walk(root, s, seen, out)),
                "type" | "const" | "enum" | "required" | "minItems" | "maxItems" | "minLength"
                | "minimum" | "$schema" | "$defs" | "title" | "description" => {}
                other => out.push(other.to_string()),
            }
        }
    }
    let root = schema();
    let mut out = Vec::new();
    let mut seen = HashSet::new();
    if let Some(fr) = root.pointer("/$defs/file_reply") {
        walk(root, fr, &mut seen, &mut out);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_schema_uses_only_keywords_the_interpreter_knows() {
        assert_eq!(unsupported_keywords(), Vec::<String>::new());
    }

    #[test]
    fn unknown_keywords_never_pass_silently() {
        let root: Value = serde_json::json!({});
        let s = serde_json::json!({"pattern": "^a$"});
        assert!(!valid(&root, &s, &serde_json::json!("a")));
    }
}
