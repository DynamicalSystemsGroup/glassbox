mod common;
use common::Tmp;
use glassbox_lean_relay::claim::*;
use std::os::unix::fs::{symlink, PermissionsExt};

fn setup() -> (Tmp, std::path::PathBuf, std::path::PathBuf) {
    let t = Tmp::new("claim");
    let src = t.join("claim.lean");
    std::fs::write(&src, "theorem t : True := trivial\n").unwrap();
    let dst = t.join("copy.lean");
    (t, src, dst)
}

#[test]
fn a_regular_claim_is_copied_to_a_new_file() {
    let (_t, src, dst) = setup();
    snapshot(&src, &dst).unwrap();
    assert_eq!(std::fs::read(&dst).unwrap(), std::fs::read(&src).unwrap());
    let (a, b) = (
        std::fs::metadata(&src).unwrap(),
        std::fs::metadata(&dst).unwrap(),
    );
    assert_ne!(
        std::os::unix::fs::MetadataExt::ino(&a),
        std::os::unix::fs::MetadataExt::ino(&b)
    );
    assert_eq!(b.permissions().mode() & 0o777, 0o644);
}

#[test]
fn a_symlink_a_directory_a_fifo_a_missing_file_and_a_relative_path_are_refused() {
    let (t, src, dst) = setup();
    let link = t.join("link.lean");
    symlink(&src, &link).unwrap();
    assert!(snapshot(&link, &dst).is_err());
    assert!(snapshot(t.path(), &dst).is_err());
    let fifo = t.join("fifo.lean");
    assert!(std::process::Command::new("mkfifo")
        .arg(&fifo)
        .status()
        .unwrap()
        .success());
    assert!(snapshot(&fifo, &dst).is_err());
    assert!(snapshot(&t.join("missing.lean"), &dst).is_err());
    assert!(snapshot(std::path::Path::new("claim.lean"), &dst).is_err());
    // a symlink on the directory part of the path
    std::fs::create_dir(t.join("real")).unwrap();
    std::fs::write(t.join("real/c.lean"), "x").unwrap();
    symlink(t.join("real"), t.join("dirlink")).unwrap();
    assert!(snapshot(&t.join("dirlink/c.lean"), &dst).is_err());
    assert!(!dst.exists());
}

#[test]
fn a_hard_linked_claim_and_an_oversize_claim_are_refused() {
    let (t, src, dst) = setup();
    std::fs::hard_link(&src, t.join("twin.lean")).unwrap();
    assert!(snapshot(&src, &dst).is_err());
    let big = t.join("big.lean");
    let f = std::fs::File::create(&big).unwrap();
    f.set_len(MAX_CLAIM_BYTES + 1).unwrap();
    assert!(snapshot(&big, &dst).is_err());
    assert!(!dst.exists());
}

#[test]
fn a_symlink_swapped_in_after_the_check_is_not_copied() {
    let (t, src, dst) = setup();
    let secret = t.join("host-secret");
    std::fs::write(&secret, "host secret").unwrap();
    let link = t.join("swap");
    symlink(&secret, &link).unwrap();
    let (s, l) = (src.clone(), link.clone());
    let r = snapshot_with(&src, &dst, &move || {
        std::fs::rename(&l, &s).unwrap();
    });
    assert!(r.is_err(), "copied through a swapped symlink");
    assert!(!dst.exists(), "a refused snapshot leaves no file");
}

#[test]
fn a_fifo_swapped_in_after_the_check_is_refused_and_does_not_hang_the_open() {
    let (t, src, dst) = setup();
    let fifo = t.join("swap");
    assert!(std::process::Command::new("mkfifo")
        .arg(&fifo)
        .status()
        .unwrap()
        .success());
    let (s, f) = (src.clone(), fifo.clone());
    let (tx, rx) = std::sync::mpsc::channel();
    let d2 = dst.clone();
    let h = std::thread::spawn(move || {
        let target = s.clone();
        let r = snapshot_with(&s, &d2, &move || std::fs::rename(&f, &target).unwrap());
        let _ = tx.send(r);
    });
    match rx.recv_timeout(std::time::Duration::from_secs(5)) {
        Ok(r) => {
            assert!(r.is_err(), "a fifo was accepted as the claim");
            h.join().unwrap();
        }
        Err(_) => {
            // unblock the stuck open by giving the fifo a writer, so the test can end, then fail
            let _ = std::fs::OpenOptions::new().write(true).open(&src);
            panic!("the open of a swapped-in fifo blocked (no O_NONBLOCK)");
        }
    }
    assert!(!dst.exists());
}

#[test]
fn a_hard_link_swapped_in_after_the_check_is_not_copied() {
    let (t, src, dst) = setup();
    let secret = t.join("host-secret");
    std::fs::write(&secret, "host secret").unwrap();
    let twin = t.join("swap");
    std::fs::hard_link(&secret, &twin).unwrap();
    let (s, w) = (src.clone(), twin.clone());
    let r = snapshot_with(&src, &dst, &move || {
        std::fs::rename(&w, &s).unwrap();
    });
    assert!(r.is_err(), "copied through a swapped hard link");
    assert!(!dst.exists());
    // the same swap done with a fresh regular file of one link is a different inode from the one checked
    let (t2, src2, dst2) = setup();
    let other = t2.join("other");
    std::fs::write(&other, "another claim").unwrap();
    let (s2, o2) = (src2.clone(), other.clone());
    let r = snapshot_with(&src2, &dst2, &move || {
        std::fs::rename(&o2, &s2).unwrap();
    });
    assert!(r.is_err(), "a file swapped after the check was copied");
}
