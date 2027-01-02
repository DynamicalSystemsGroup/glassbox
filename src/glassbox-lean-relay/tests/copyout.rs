mod common;
use common::Tmp;
use glassbox_lean_relay::copyout::*;
use std::os::unix::fs::symlink;

fn spec() -> Vec<ArtefactSpec> {
    vec![ArtefactSpec {
        name: "export.ndjson".into(),
        max_bytes: 1024,
    }]
}

struct Dirs {
    t: Tmp,
    src: std::path::PathBuf,
    dst: std::path::PathBuf,
}

fn dirs() -> Dirs {
    let t = Tmp::new("copyout");
    let src = t.join("src");
    let dst = t.join("dst");
    std::fs::create_dir(&src).unwrap();
    std::fs::create_dir(&dst).unwrap();
    Dirs { t, src, dst }
}

#[test]
fn a_regular_expected_file_is_copied_byte_for_byte() {
    let d = dirs();
    let body: Vec<u8> = (0..=255u8).collect();
    std::fs::write(d.src.join("export.ndjson"), &body).unwrap();
    copy_out(&d.src, &d.dst, &spec()).unwrap();
    assert_eq!(std::fs::read(d.dst.join("export.ndjson")).unwrap(), body);
    assert_eq!(std::fs::read_dir(&d.dst).unwrap().count(), 1);
}

#[test]
fn a_symlink_is_refused_whatever_it_points_at() {
    for target in ["file", "dir", "dangling"] {
        let d = dirs();
        let outside = d.t.join("outside");
        match target {
            "file" => std::fs::write(&outside, "secret").unwrap(),
            "dir" => std::fs::create_dir(&outside).unwrap(),
            _ => {}
        }
        symlink(&outside, d.src.join("export.ndjson")).unwrap();
        assert_eq!(
            copy_out(&d.src, &d.dst, &spec()),
            Err(CopyRefusal::Symlink("export.ndjson".into())),
            "{target}"
        );
    }
}

#[test]
fn a_symlink_as_the_source_directory_itself_is_refused() {
    let d = dirs();
    let link = d.t.join("srclink");
    symlink(&d.src, &link).unwrap();
    assert!(copy_out(&link, &d.dst, &spec()).is_err());
}

#[test]
fn special_files_are_refused() {
    let d = dirs();
    assert!(std::process::Command::new("mkfifo")
        .arg(d.src.join("export.ndjson"))
        .status()
        .unwrap()
        .success());
    assert_eq!(
        copy_out(&d.src, &d.dst, &spec()),
        Err(CopyRefusal::SpecialFile("export.ndjson".into()))
    );

    let d = dirs();
    common::make_socket(&d.src.join("export.ndjson"));
    assert_eq!(
        copy_out(&d.src, &d.dst, &spec()),
        Err(CopyRefusal::SpecialFile("export.ndjson".into()))
    );
}

#[test]
fn a_hard_link_is_refused_from_either_side() {
    // a name in the output that is a second name of a file elsewhere (a host file the claim could not otherwise reach)
    let d = dirs();
    let host = d.t.join("host-file");
    std::fs::write(&host, "host secret").unwrap();
    std::fs::hard_link(&host, d.src.join("export.ndjson")).unwrap();
    assert_eq!(
        copy_out(&d.src, &d.dst, &spec()),
        Err(CopyRefusal::HardLink("export.ndjson".into()))
    );

    // two names inside the output for one file
    let d = dirs();
    std::fs::write(d.src.join("export.ndjson"), "x").unwrap();
    std::fs::hard_link(d.src.join("export.ndjson"), d.src.join("twin")).unwrap();
    assert!(copy_out(&d.src, &d.dst, &spec()).is_err());
}

#[test]
fn a_directory_an_unexpected_name_and_an_oversize_file_are_refused() {
    let d = dirs();
    std::fs::create_dir(d.src.join("export.ndjson")).unwrap();
    assert_eq!(
        copy_out(&d.src, &d.dst, &spec()),
        Err(CopyRefusal::Directory("export.ndjson".into()))
    );

    let d = dirs();
    std::fs::write(d.src.join("export.ndjson"), "x").unwrap();
    std::fs::write(d.src.join("extra.txt"), "x").unwrap();
    assert_eq!(
        copy_out(&d.src, &d.dst, &spec()),
        Err(CopyRefusal::Unexpected("extra.txt".into()))
    );

    let d = dirs();
    std::fs::write(d.src.join("export.ndjson"), vec![b'a'; 1025]).unwrap();
    assert_eq!(
        copy_out(&d.src, &d.dst, &spec()),
        Err(CopyRefusal::TooLarge("export.ndjson".into()))
    );
}

#[test]
fn a_missing_expected_artefact_is_refused() {
    let d = dirs();
    assert_eq!(
        copy_out(&d.src, &d.dst, &spec()),
        Err(CopyRefusal::Missing("export.ndjson".into()))
    );
}

#[test]
fn a_nonempty_destination_is_refused() {
    let d = dirs();
    std::fs::write(d.src.join("export.ndjson"), "x").unwrap();
    std::fs::write(d.dst.join("stale"), "x").unwrap();
    assert!(copy_out(&d.src, &d.dst, &spec()).is_err());
}

#[test]
fn nothing_expected_and_nothing_found_is_fine_and_anything_found_is_refused() {
    let d = dirs();
    assert!(copy_out(&d.src, &d.dst, &[]).is_ok());
    std::fs::write(d.src.join("any"), "x").unwrap();
    assert!(copy_out(&d.src, &d.dst, &[]).is_err());
}
