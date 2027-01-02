mod common;
use common::Tmp;
use glassbox_lean_relay::copyout::*;
use std::os::unix::fs::symlink;

fn spec() -> Vec<ArtefactSpec> {
    vec![
        ArtefactSpec {
            name: "handoff/elab.json".into(),
            max_bytes: 1024,
            required: true,
        },
        ArtefactSpec {
            name: "handoff/export.ndjson".into(),
            max_bytes: 1024,
            required: false,
        },
    ]
}

struct Dirs {
    t: Tmp,
    root: std::path::PathBuf,
}

fn dirs() -> Dirs {
    let t = Tmp::new("handoff");
    let root = t.join("out");
    std::fs::create_dir_all(root.join("handoff")).unwrap();
    Dirs { t, root }
}

fn elab(d: &Dirs) -> std::path::PathBuf {
    d.root.join("handoff/elab.json")
}

#[test]
fn an_expected_regular_tree_passes_and_nothing_is_copied_or_changed() {
    let d = dirs();
    std::fs::write(elab(&d), "{}").unwrap();
    assert_eq!(check_tree(&d.root, &spec()), Ok(()));
    // an optional file may be there or not
    std::fs::write(d.root.join("handoff/export.ndjson"), "x").unwrap();
    assert_eq!(check_tree(&d.root, &spec()), Ok(()));
    assert_eq!(std::fs::read(elab(&d)).unwrap(), b"{}");
}

#[test]
fn a_symlink_is_refused_whatever_it_points_at_and_wherever_it_is() {
    for target in ["file", "dir", "dangling"] {
        let d = dirs();
        let outside = d.t.join("outside");
        match target {
            "file" => std::fs::write(&outside, "secret").unwrap(),
            "dir" => std::fs::create_dir(&outside).unwrap(),
            _ => {}
        }
        symlink(&outside, elab(&d)).unwrap();
        assert_eq!(
            check_tree(&d.root, &spec()),
            Err(CopyRefusal::Symlink("handoff/elab.json".into())),
            "{target}"
        );
    }
    // a symlinked directory on the way
    let d = dirs();
    std::fs::remove_dir(d.root.join("handoff")).unwrap();
    symlink(d.t.path(), d.root.join("handoff")).unwrap();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::Symlink("handoff".into()))
    );
    // the root itself
    let d = dirs();
    let link = d.t.join("rootlink");
    symlink(&d.root, &link).unwrap();
    assert!(check_tree(&link, &spec()).is_err());
}

#[test]
fn special_files_are_refused() {
    let d = dirs();
    assert!(std::process::Command::new("mkfifo")
        .arg(elab(&d))
        .status()
        .unwrap()
        .success());
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::SpecialFile("handoff/elab.json".into()))
    );

    let d = dirs();
    common::make_socket(&elab(&d));
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::SpecialFile("handoff/elab.json".into()))
    );
}

#[test]
fn a_hard_link_is_refused_from_either_side() {
    let d = dirs();
    let host = d.t.join("host-file");
    std::fs::write(&host, "host secret").unwrap();
    std::fs::hard_link(&host, elab(&d)).unwrap();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::HardLink("handoff/elab.json".into()))
    );

    let d = dirs();
    std::fs::write(elab(&d), "x").unwrap();
    std::fs::hard_link(elab(&d), d.root.join("handoff/export.ndjson")).unwrap();
    assert!(check_tree(&d.root, &spec()).is_err());
}

#[test]
fn a_directory_an_unexpected_name_and_an_oversize_file_are_refused() {
    let d = dirs();
    std::fs::create_dir(elab(&d)).unwrap();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::Directory("handoff/elab.json".into()))
    );

    let d = dirs();
    std::fs::write(elab(&d), "x").unwrap();
    std::fs::write(d.root.join("handoff/extra.txt"), "x").unwrap();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::Unexpected("handoff/extra.txt".into()))
    );

    let d = dirs();
    std::fs::write(elab(&d), "x").unwrap();
    std::fs::write(d.root.join("top.txt"), "x").unwrap();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::Unexpected("top.txt".into()))
    );

    let d = dirs();
    std::fs::write(elab(&d), "x").unwrap();
    std::fs::create_dir(d.root.join("elsewhere")).unwrap();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::Directory("elsewhere".into()))
    );

    let d = dirs();
    std::fs::write(elab(&d), vec![b'a'; 1025]).unwrap();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::TooLarge("handoff/elab.json".into()))
    );
}

#[test]
fn a_missing_required_file_is_refused_and_a_missing_optional_one_is_not() {
    let d = dirs();
    assert_eq!(
        check_tree(&d.root, &spec()),
        Err(CopyRefusal::Missing("handoff/elab.json".into()))
    );
    std::fs::write(elab(&d), "x").unwrap();
    assert_eq!(check_tree(&d.root, &spec()), Ok(()));
}

#[test]
fn nothing_expected_and_nothing_found_is_fine_and_anything_found_is_refused() {
    let d = dirs();
    std::fs::remove_dir(d.root.join("handoff")).unwrap();
    assert_eq!(check_tree(&d.root, &[]), Ok(()));
    std::fs::write(d.root.join("any"), "x").unwrap();
    assert!(check_tree(&d.root, &[]).is_err());
}

#[test]
fn the_librarys_handoff_allows_exactly_its_three_names_and_one_export_per_declaration() {
    let allowed = library_handoff().specs().to_vec();
    let d = dirs();
    let h = d.root.join("handoff");
    for (n, c) in [
        ("Claim.olean", "o"),
        ("elab.json", "{}"),
        ("export-0.ndjson", "x"),
        ("export-1.ndjson", "x"),
        ("export-12.ndjson", "x"),
    ] {
        std::fs::write(h.join(n), c).unwrap();
    }
    assert_eq!(check_tree(&d.root, &allowed), Ok(()));
    // every other name is refused, each alone beside the good ones
    for bad in [
        "export-.ndjson",
        "export-1a.ndjson",
        "export-1.ndjson.bak",
        "export-1.ndjson ",
        "Export-9.ndjson",
        "export-\u{661}.ndjson",
        "export--1.ndjson",
        "export-<n>.ndjson",
        "Claim.olean2",
        "elab.json.tmp",
        "export.ndjson",
        "other",
    ] {
        std::fs::write(h.join(bad), "x").unwrap();
        assert_eq!(
            check_tree(&d.root, &allowed),
            Err(CopyRefusal::Unexpected(format!("handoff/{bad}"))),
            "{bad:?}"
        );
        std::fs::remove_file(h.join(bad)).unwrap();
    }
    // the pattern's file is size-capped like any other
    let cap = allowed
        .iter()
        .find(|s| s.name.contains("<n>"))
        .unwrap()
        .max_bytes;
    std::fs::File::create(h.join("export-7.ndjson"))
        .unwrap()
        .set_len(cap + 1) // sparse: no bytes are written
        .unwrap();
    assert!(matches!(
        check_tree(&d.root, &allowed),
        Err(CopyRefusal::TooLarge(_))
    ));
    drop(d.t);
}

#[test]
fn too_deep_a_tree_is_refused() {
    let d = dirs();
    let deep: Vec<ArtefactSpec> = vec![ArtefactSpec {
        name: "a/b/c/d/e/f/g/h/i/j/k.json".into(),
        max_bytes: 10,
        required: false,
    }];
    std::fs::create_dir_all(d.root.join("a/b/c/d/e/f/g/h/i/j")).unwrap();
    std::fs::write(d.root.join("a/b/c/d/e/f/g/h/i/j/k.json"), "x").unwrap();
    assert!(check_tree(&d.root, &deep).is_err());
}
