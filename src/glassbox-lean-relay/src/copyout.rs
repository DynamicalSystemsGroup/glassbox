//! Copy-out of the one writable output directory, refusing symlinks, special files and hard links (T6).

use std::fs;
use std::io::{Read, Write};
use std::os::unix::fs::MetadataExt;
use std::path::Path;

/// One artefact the relay expects in the output: its name and a size bound.
#[derive(Clone, Debug)]
pub struct ArtefactSpec {
    pub name: String,
    pub max_bytes: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum CopyRefusal {
    Symlink(String),
    SpecialFile(String),
    HardLink(String),
    Directory(String),
    Unexpected(String),
    TooLarge(String),
    Missing(String),
    Io(String),
}

/// Copy the expected artefacts from `src` (the container's output, already dead) into the empty directory `dst`.
/// Any refusal copies nothing that the caller may use: the caller discards `dst`.
pub fn copy_out(src: &Path, dst: &Path, expected: &[ArtefactSpec]) -> Result<(), CopyRefusal> {
    let io = |what: &str, e: std::io::Error| CopyRefusal::Io(format!("{what}: {e}"));
    // the output directory itself must not be a symlink, and the destination must be an empty real directory
    let sm = fs::symlink_metadata(src).map_err(|e| io("output directory", e))?;
    if sm.file_type().is_symlink() {
        return Err(CopyRefusal::Symlink(".".into()));
    }
    if !sm.file_type().is_dir() {
        return Err(CopyRefusal::Io("output is not a directory".into()));
    }
    let dm = fs::symlink_metadata(dst).map_err(|e| io("destination", e))?;
    if !dm.file_type().is_dir()
        || fs::read_dir(dst)
            .map_err(|e| io("destination", e))?
            .next()
            .is_some()
    {
        return Err(CopyRefusal::Io(
            "destination is not an empty directory".into(),
        ));
    }

    let mut names: Vec<String> = Vec::new();
    for entry in fs::read_dir(src).map_err(|e| io("output directory", e))? {
        let entry = entry.map_err(|e| io("output entry", e))?;
        let Some(name) = entry.file_name().to_str().map(str::to_string) else {
            return Err(CopyRefusal::Unexpected(
                entry.file_name().to_string_lossy().into_owned(),
            ));
        };
        names.push(name);
    }
    names.sort();

    for name in &names {
        let path = src.join(name);
        let meta = fs::symlink_metadata(&path).map_err(|e| io(name, e))?;
        let ft = meta.file_type();
        if ft.is_symlink() {
            return Err(CopyRefusal::Symlink(name.clone()));
        }
        if ft.is_dir() {
            return Err(CopyRefusal::Directory(name.clone()));
        }
        if !ft.is_file() {
            return Err(CopyRefusal::SpecialFile(name.clone()));
        }
        if meta.nlink() != 1 {
            return Err(CopyRefusal::HardLink(name.clone()));
        }
        let Some(spec) = expected.iter().find(|s| &s.name == name) else {
            return Err(CopyRefusal::Unexpected(name.clone()));
        };
        if meta.len() > spec.max_bytes {
            return Err(CopyRefusal::TooLarge(name.clone()));
        }
        // open, then check the handle is the very file that was inspected (a swap between the two is refused)
        let mut f = fs::File::open(&path).map_err(|e| io(name, e))?;
        let hm = f.metadata().map_err(|e| io(name, e))?;
        if !hm.file_type().is_file()
            || hm.dev() != meta.dev()
            || hm.ino() != meta.ino()
            || hm.nlink() != 1
        {
            return Err(CopyRefusal::SpecialFile(name.clone()));
        }
        let mut body = Vec::new();
        (&mut f)
            .take(spec.max_bytes + 1)
            .read_to_end(&mut body)
            .map_err(|e| io(name, e))?;
        if body.len() as u64 > spec.max_bytes {
            return Err(CopyRefusal::TooLarge(name.clone()));
        }
        let mut out = fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(dst.join(name))
            .map_err(|e| io(name, e))?;
        out.write_all(&body).map_err(|e| io(name, e))?;
    }
    if let Some(missing) = expected.iter().find(|s| !names.contains(&s.name)) {
        return Err(CopyRefusal::Missing(missing.name.clone()));
    }
    Ok(())
}
