mod common;
use common::*;
use glassbox_lean_relay::cause::Cause;
use glassbox_lean_relay::validate::*;

fn is_valid(bytes: &[u8], decl: &str) -> bool {
    matches!(classify(bytes, decl), Verdict::Valid)
}

fn fault(bytes: &[u8], decl: &str) -> Option<Cause> {
    match classify(bytes, decl) {
        Verdict::Valid => None,
        Verdict::Fault(c) => Some(c),
    }
}

fn plants() -> Vec<Fixture> {
    fixtures()
        .into_iter()
        .filter(|f| f.kind == "plant")
        .collect()
}

/// Replace the first occurrence of `from` in `bytes`.
fn replace(bytes: &[u8], from: &str, to: &str) -> Vec<u8> {
    let s = String::from_utf8(bytes.to_vec()).unwrap();
    assert!(s.contains(from), "fixture has no {from}");
    s.replacen(from, to, 1).into_bytes()
}

#[test]
fn every_plant_fixture_of_the_provider_is_valid() {
    let ps = plants();
    // the expected count is the provider's own index, read here directly: a fixture added or removed there is followed
    // exactly, and an empty or half-read list cannot pass
    let index: serde_json::Value =
        serde_json::from_slice(&std::fs::read(fake_dir().join("index.json")).unwrap()).unwrap();
    let in_index = index["fixtures"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|f| f["kind"] == "plant")
        .count();
    assert_eq!(ps.len(), in_index, "plants read differ from the index");
    assert!(ps.len() >= 18, "{} plants", ps.len());
    for f in ps {
        assert!(
            is_valid(&f.bytes, &first_declaration(&f.bytes)),
            "{}",
            f.name
        );
    }
}

#[test]
fn the_relays_own_fault_replies_are_not_a_library_reply() {
    // the library cannot pass off a relay fault (or anything that says emitted_by relay) as its own reply
    for f in fixtures()
        .into_iter()
        .filter(|f| f.kind == "cause" && f.name != "cause_not_a_claim")
    {
        assert_eq!(
            fault(&f.bytes, "smoke"),
            Some(Cause::MalformedOutput),
            "{}",
            f.name
        );
    }
}

#[test]
fn the_closed_lists_are_read_from_the_schema() {
    let causes = schema_enum_words("/$defs/cause/enum");
    assert_eq!(causes.len(), 10);
    for c in Cause::ALL {
        assert!(causes.iter().any(|w| w == c.word()), "{}", c.word());
    }
    assert_eq!(
        schema_enum_words("/$defs/claim/properties/status/enum").len(),
        4
    );
    assert_eq!(
        schema_enum_words("/$defs/file_reply/properties/disposition/enum").len(),
        5
    );
}

#[test]
fn not_json_or_cut_off_or_empty_is_malformed() {
    let smoke = fixture("smoke").bytes;
    assert_eq!(fault(b"", "smoke"), Some(Cause::MalformedOutput));
    assert_eq!(fault(b"\n", "smoke"), Some(Cause::MalformedOutput));
    assert_eq!(fault(b"not json", "smoke"), Some(Cause::MalformedOutput));
    assert_eq!(
        fault(&smoke[..smoke.len() / 2], "smoke"),
        Some(Cause::MalformedOutput)
    );
    assert_eq!(fault(b"[]", "smoke"), Some(Cause::MalformedOutput));
    assert_eq!(fault(b"{}", "smoke"), Some(Cause::MalformedOutput));
    assert_eq!(fault(b"\xff\xfe", "smoke"), Some(Cause::MalformedOutput));
    let mut trailing = smoke.clone();
    trailing.extend_from_slice(b"{}");
    assert_eq!(fault(&trailing, "smoke"), Some(Cause::MalformedOutput));
}

#[test]
fn another_version_or_an_extra_field_or_a_missing_field_is_malformed() {
    let smoke = fixture("smoke").bytes;
    assert_eq!(
        fault(
            &replace(&smoke, "\"version\":\"0\"", "\"version\":\"1\""),
            "smoke"
        ),
        Some(Cause::MalformedOutput)
    );
    assert_eq!(
        fault(
            &replace(&smoke, "\"version\":\"0\"", "\"version\":0"),
            "smoke"
        ),
        Some(Cause::MalformedOutput)
    );
    assert_eq!(
        fault(
            &replace(&smoke, "\"version\":\"0\"", "\"version\":\"0\",\"extra\":1"),
            "smoke"
        ),
        Some(Cause::MalformedOutput)
    );
    assert_eq!(
        fault(&replace(&smoke, "\"binding\":\"as_written\",", ""), "smoke"),
        Some(Cause::MalformedOutput)
    );
    assert_eq!(
        fault(&replace(&smoke, "\"caption\":", "\"caption2\":"), "smoke"),
        Some(Cause::MalformedOutput)
    );
}

#[test]
fn an_unknown_status_word_is_its_own_cause_and_never_a_status() {
    let words = schema_enum_words("/$defs/claim/properties/status/enum");
    let smoke = fixture("smoke").bytes;
    let known = words
        .iter()
        .find(|w| String::from_utf8_lossy(&smoke).contains(&format!("\"status\":\"{w}\"")))
        .unwrap()
        .clone();
    for bogus in ["maybe", "", "PROVED", "Proved ", "true"] {
        let mutated = replace(
            &smoke,
            &format!("\"status\":\"{known}\""),
            &format!("\"status\":\"{bogus}\""),
        );
        assert_eq!(
            fault(&mutated, "smoke"),
            Some(Cause::UnknownStatusWord),
            "{bogus:?}"
        );
    }
    // a status that is not a string at all is malformed, not a word
    let mutated = replace(&smoke, &format!("\"status\":\"{known}\""), "\"status\":7");
    assert_eq!(fault(&mutated, "smoke"), Some(Cause::MalformedOutput));
    // an unknown word in the second claim of a multi-claim file is found too
    let multi = fixture("multi_claim").bytes;
    let v: serde_json::Value = serde_json::from_slice(&multi).unwrap();
    let second = v["claims"][1]["status"].as_str().unwrap().to_string();
    let mutated = replace(
        &multi,
        &format!("\"status\":\"{second}\""),
        "\"status\":\"bogus\"",
    );
    assert_eq!(
        fault(&mutated, &first_declaration(&multi)),
        Some(Cause::UnknownStatusWord)
    );
}

#[test]
fn a_disposition_that_disagrees_with_the_claims_is_malformed() {
    let words = schema_enum_words("/$defs/file_reply/properties/disposition/enum");
    let sorry = fixture("sorry").bytes;
    let s = String::from_utf8(sorry.clone()).unwrap();
    let current = words
        .iter()
        .find(|w| s.contains(&format!("\"disposition\":\"{w}\"")))
        .unwrap()
        .clone();
    let mut disagreed = 0;
    for w in words.iter().filter(|w| **w != current) {
        let mutated = replace(
            &sorry,
            &format!("\"disposition\":\"{current}\""),
            &format!("\"disposition\":\"{w}\""),
        );
        assert_eq!(
            fault(&mutated, &first_declaration(&sorry)),
            Some(Cause::MalformedOutput),
            "{w}"
        );
        disagreed += 1;
    }
    assert_eq!(disagreed, words.len() - 1);
}

#[test]
fn duplicate_keys_and_escaped_keys_are_malformed() {
    let smoke = fixture("smoke").bytes;
    let dup = replace(
        &smoke,
        "\"version\":\"0\"",
        "\"version\":\"0\",\"version\":\"0\"",
    );
    assert_eq!(fault(&dup, "smoke"), Some(Cause::MalformedOutput));
    // the same key written with an escape would hide a duplicate from a byte comparison
    let esc = replace(
        &smoke,
        "\"version\":\"0\"",
        "\"version\":\"0\",\"vers\\u0069on\":\"0\"",
    );
    assert_eq!(fault(&esc, "smoke"), Some(Cause::MalformedOutput));
    // a duplicate inside a nested object
    let nested = replace(
        &smoke,
        "\"provenance\":\"lean_library\"",
        "\"provenance\":\"lean_library\",\"provenance\":\"lean_library\"",
    );
    assert_eq!(fault(&nested, "smoke"), Some(Cause::MalformedOutput));
    // a key that repeats in two different objects is fine
    assert!(is_valid(
        &fixture("multi_claim").bytes,
        &first_declaration(&fixture("multi_claim").bytes)
    ));
}

#[test]
fn a_reply_that_does_not_name_the_requested_declaration_is_declaration_absent() {
    let smoke = fixture("smoke").bytes;
    assert_eq!(
        fault(&smoke, "other_declaration"),
        Some(Cause::DeclarationAbsent)
    );
    assert_eq!(fault(&smoke, ""), Some(Cause::DeclarationAbsent));
    assert_eq!(fault(&smoke, "smok"), Some(Cause::DeclarationAbsent));
    // any one claim of a multi-claim file may be the requested one
    let multi = fixture("multi_claim").bytes;
    let v: serde_json::Value = serde_json::from_slice(&multi).unwrap();
    for c in v["claims"].as_array().unwrap() {
        assert!(is_valid(&multi, c["declaration"].as_str().unwrap()));
    }
}
