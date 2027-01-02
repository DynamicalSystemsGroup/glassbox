//! The handoff check (T6): before the judging container starts, the directory the elaborating container wrote is walked,
//! and anything that is not a plain, expected, bounded regular file refuses the call. Nothing is copied out: the directory
//! itself is what the second container mounts, read-only.

use std::fs;
use std::os::unix::fs::MetadataExt;
use std::path::Path;

/// One file the handoff directory may hold: its path relative to the directory (`handoff/elab.json`), a size bound, and
/// whether the judging container needs it (a missing required file refuses the call).
#[derive(Clone, Debug)]
pub struct ArtefactSpec {
    pub name: String,
    pub max_bytes: u64,
    pub required: bool,
}

/// The names the Lean status library's stage 1 writes under `handoff/` (its README): the artefact, one export per
/// declaration (`<n>` stands for one or more ASCII digits), and `elab.json`. None is required: the judge reads a missing
/// file as a fault of its own. The byte caps are the relay's own (the README gives none): they bound what stage 2 mounts.
pub fn library_handoff() -> Handoff {
    let spec = |name: &str, max_bytes: u64| ArtefactSpec {
        name: name.into(),
        max_bytes,
        required: false,
    };
    Handoff(vec![
        spec("handoff/Claim.olean", 512 << 20),
        spec("handoff/export-<n>.ndjson", 256 << 20),
        spec("handoff/elab.json", 4 << 20),
    ])
}

/// A handoff list that is never empty: the type says so, so no config can mean "the directory must be empty" by leaving
/// the list out. The product builds it with `library_handoff()`.
#[derive(Clone, Debug)]
pub struct Handoff(Vec<ArtefactSpec>);

/// `Handoff::new` was given no names.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EmptyHandoff;

impl Handoff {
    pub fn new(specs: Vec<ArtefactSpec>) -> Result<Handoff, EmptyHandoff> {
        if specs.is_empty() {
            Err(EmptyHandoff)
        } else {
            Ok(Handoff(specs))
        }
    }
    pub fn specs(&self) -> &[ArtefactSpec] {
        &self.0
    }
}

/// A spec name matches a found name when they are equal, or when the spec holds `<n>` and the found name has one or more
/// ASCII digits in its place and is otherwise equal.
fn name_matches(spec: &str, found: &str) -> bool {
    match spec.split_once("<n>") {
        None => spec == found,
        Some((head, tail)) => found
            .strip_prefix(head)
            .and_then(|r| r.strip_suffix(tail))
            .is_some_and(|d| !d.is_empty() && d.bytes().all(|b| b.is_ascii_digit())),
    }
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

const MAX_ENTRIES: usize = 1000;
const MAX_DEPTH: usize = 8;

/// Walk `root` (the elaborating container's output, already dead) and refuse symlinks, special files, hard links,
/// directories that lead to no expected file, files not in `expected`, files over their bound, and a missing required file.
pub fn check_tree(root: &Path, expected: &[ArtefactSpec]) -> Result<(), CopyRefusal> {
    let sm = fs::symlink_metadata(root)
        .map_err(|e| CopyRefusal::Io(format!("handoff directory: {e}")))?;
    if sm.file_type().is_symlink() {
        return Err(CopyRefusal::Symlink(".".into()));
    }
    if !sm.file_type().is_dir() {
        return Err(CopyRefusal::Io("handoff is not a directory".into()));
    }
    let mut seen: Vec<String> = Vec::new();
    let mut count = 0usize;
    walk(root, "", expected, &mut seen, &mut count, 0)?;
    if let Some(missing) = expected
        .iter()
        .find(|s| s.required && !seen.contains(&s.name))
    {
        return Err(CopyRefusal::Missing(missing.name.clone()));
    }
    Ok(())
}

fn walk(
    dir: &Path,
    rel: &str,
    expected: &[ArtefactSpec],
    seen: &mut Vec<String>,
    count: &mut usize,
    depth: usize,
) -> Result<(), CopyRefusal> {
    let io = |what: &str, e: std::io::Error| CopyRefusal::Io(format!("{what}: {e}"));
    let mut names: Vec<String> = Vec::new();
    for entry in fs::read_dir(dir).map_err(|e| io("handoff directory", e))? {
        let entry = entry.map_err(|e| io("handoff entry", e))?;
        let Some(name) = entry.file_name().to_str().map(str::to_string) else {
            return Err(CopyRefusal::Unexpected(
                entry.file_name().to_string_lossy().into_owned(),
            ));
        };
        names.push(name);
    }
    names.sort();
    for name in names {
        *count += 1;
        if *count > MAX_ENTRIES {
            return Err(CopyRefusal::Unexpected("too many entries".into()));
        }
        let path = dir.join(&name);
        let relname = if rel.is_empty() {
            name.clone()
        } else {
            format!("{rel}/{name}")
        };
        let meta = fs::symlink_metadata(&path).map_err(|e| io(&relname, e))?;
        let ft = meta.file_type();
        if ft.is_symlink() {
            return Err(CopyRefusal::Symlink(relname));
        }
        if ft.is_dir() {
            // only a directory on the way to an expected file may exist
            let prefix = format!("{relname}/");
            if depth >= MAX_DEPTH || !expected.iter().any(|s| s.name.starts_with(&prefix)) {
                return Err(CopyRefusal::Directory(relname));
            }
            walk(&path, &relname, expected, seen, count, depth + 1)?;
            continue;
        }
        if !ft.is_file() {
            return Err(CopyRefusal::SpecialFile(relname));
        }
        if meta.nlink() != 1 {
            return Err(CopyRefusal::HardLink(relname));
        }
        let Some(spec) = expected.iter().find(|s| name_matches(&s.name, &relname)) else {
            return Err(CopyRefusal::Unexpected(relname));
        };
        if meta.len() > spec.max_bytes {
            return Err(CopyRefusal::TooLarge(relname));
        }
        seen.push(spec.name.clone());
    }
    Ok(())
}
