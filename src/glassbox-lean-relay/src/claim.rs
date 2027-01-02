//! Taking a private copy of the claim file, so the path that was checked is not the path that is mounted.

use std::fs;
use std::io::{Read, Write};
use std::os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt};
use std::path::Path;

/// The largest claim the relay will take.
pub const MAX_CLAIM_BYTES: u64 = 16 * 1024 * 1024;

/// Copy `src` into the new file `dst` (mode 0644, in a directory only the relay can enter).
pub fn snapshot(src: &Path, dst: &Path) -> Result<(), String> {
    snapshot_with(src, dst, &|| {})
}

/// As `snapshot`, with a hook that runs between the path check and the open: the seam a plant uses to swap the file.
pub fn snapshot_with(src: &Path, dst: &Path, after_check: &dyn Fn()) -> Result<(), String> {
    let e = |what: &str, err: std::io::Error| format!("claim file {what}: {err}");
    if !src.is_absolute() {
        return Err("claim file: the path is not absolute".into());
    }
    // no symlink anywhere on the path: the path is its own real path
    match fs::canonicalize(src) {
        Ok(real) if real == src => {}
        Ok(real) => {
            return Err(format!(
                "claim file: {} is not its own real path (a symlink is on it, resolves to {})",
                src.display(),
                real.display()
            ))
        }
        Err(err) => return Err(e("cannot be read", err)),
    }
    let checked = fs::symlink_metadata(src).map_err(|err| e("cannot be inspected", err))?;
    if !checked.file_type().is_file() {
        return Err("claim file: not a regular file".into());
    }
    if checked.nlink() != 1 {
        return Err("claim file: has another hard link".into());
    }
    if checked.len() > MAX_CLAIM_BYTES {
        return Err("claim file: larger than the claim bound".into());
    }

    after_check();

    // open without following a final symlink, then check that the handle is the file that was checked
    let mut f = fs::OpenOptions::new()
        .read(true)
        // O_NONBLOCK: a fifo swapped in after the check must not block the open; the fstat below then refuses it
        .custom_flags(O_NOFOLLOW | O_NONBLOCK)
        .open(src)
        .map_err(|err| e("cannot be opened", err))?;
    let hm = f.metadata().map_err(|err| e("cannot be inspected", err))?;
    if !hm.file_type().is_file()
        || hm.nlink() != 1
        || hm.dev() != checked.dev()
        || hm.ino() != checked.ino()
    {
        return Err("claim file: changed between the check and the open".into());
    }
    let mut body = Vec::new();
    (&mut f)
        .take(MAX_CLAIM_BYTES + 1)
        .read_to_end(&mut body)
        .map_err(|err| e("cannot be read", err))?;
    if body.len() as u64 > MAX_CLAIM_BYTES {
        return Err("claim file: larger than the claim bound".into());
    }
    let mut out = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o644)
        .open(dst)
        .map_err(|err| e("copy cannot be made", err))?;
    let written = out.write_all(&body);
    // the mode above is subject to the umask: set it exactly, so the container's user can read the copy
    let chmod = fs::set_permissions(dst, fs::Permissions::from_mode(0o644));
    if let Err(err) = written.and(chmod) {
        let _ = fs::remove_file(dst);
        return Err(e("copy cannot be written", err));
    }
    Ok(())
}

/// `O_NONBLOCK` (linux on every supported architecture, and macOS).
#[cfg(target_os = "macos")]
const O_NONBLOCK: i32 = 0x4;
#[cfg(target_os = "linux")]
const O_NONBLOCK: i32 = 0o4000;

/// `O_NOFOLLOW` for the platforms this relay runs on (the value differs by OS and architecture).
#[cfg(target_os = "macos")]
const O_NOFOLLOW: i32 = 0x100;
#[cfg(all(target_os = "linux", any(target_arch = "aarch64", target_arch = "arm")))]
const O_NOFOLLOW: i32 = 0o100000;
#[cfg(all(target_os = "linux", any(target_arch = "x86_64", target_arch = "x86")))]
const O_NOFOLLOW: i32 = 0o400000;
#[cfg(not(any(
    target_os = "macos",
    all(
        target_os = "linux",
        any(
            target_arch = "aarch64",
            target_arch = "arm",
            target_arch = "x86_64",
            target_arch = "x86"
        )
    )
)))]
compile_error!("O_NOFOLLOW is not known for this target: add it here");
