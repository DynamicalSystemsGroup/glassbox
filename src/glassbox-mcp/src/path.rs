//! Path input rules (T7, R8). The claim file is code, so where it may come from is decided here, before the relay:
//!
//! - a path resolves against one allowed root, and a path that leaves it (an absolute path elsewhere, any `..`) is refused;
//! - a symbolic link is refused, as the file or as any directory on the way (the relay mounts a regular file);
//! - a path that starts with `-`, or holds a NUL or a newline, is refused, and what reaches the relay is always absolute, so
//!   no leading `-` can reach an argument list;
//! - the target must be a regular file.
//!
//! One check and one use are not atomic (a file can be swapped between them); the relay's own copy-out and mount rules
//! (S2, R6) carry the rest. This is the host-side refusal the contract assigns to S1.

use std::fmt;
use std::path::{Component, Path, PathBuf};

/// Why a path was refused. The text is for the reader.
#[derive(Debug)]
pub struct Refusal(pub String);

impl fmt::Display for Refusal {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "path not allowed: {}", self.0)
    }
}

impl std::error::Error for Refusal {}

fn refuse<T>(why: impl Into<String>) -> Result<T, Refusal> {
    Err(Refusal(why.into()))
}

/// The allowed root: a directory, known by its real path and by the path it was given as.
#[derive(Debug, Clone)]
pub struct Root {
    real: PathBuf,
    given: PathBuf,
}

impl Root {
    /// The root must exist and be a directory. It may itself be reached through a link (a temporary directory often is);
    /// only what lies beneath it is held to the no-symlink rule.
    pub fn new(root: &Path) -> Result<Root, Refusal> {
        let real = root
            .canonicalize()
            .or_else(|e| refuse(format!("the allowed root {root:?} cannot be used: {e}")))?;
        if !real.is_dir() {
            return refuse(format!("the allowed root {root:?} is not a directory"));
        }
        let given = if root.is_absolute() {
            root.to_path_buf()
        } else {
            real.clone()
        };
        Ok(Root { real, given })
    }

    /// Resolve `input` to an absolute path of a regular file beneath the root, or say why not.
    pub fn resolve(&self, input: &str) -> Result<PathBuf, Refusal> {
        if input.is_empty() {
            return refuse("the path is empty");
        }
        if input.starts_with('-') {
            return refuse(
                "a path that starts with '-' is never allowed (it could read as an option)",
            );
        }
        if input.contains('\0') || input.contains('\n') {
            return refuse("the path holds a NUL or a newline");
        }
        let given = Path::new(input);
        if given
            .components()
            .any(|c| matches!(c, Component::ParentDir))
        {
            return refuse("the path holds '..', which could leave the allowed root");
        }
        let relative: PathBuf = if given.is_absolute() {
            match given
                .strip_prefix(&self.real)
                .or_else(|_| given.strip_prefix(&self.given))
            {
                Ok(rest) => rest.to_path_buf(),
                Err(_) => return refuse("the path is outside the allowed root"),
            }
        } else {
            given.to_path_buf()
        };
        let parts: Vec<_> = relative
            .components()
            .filter(|c| matches!(c, Component::Normal(_)))
            .collect();
        if parts.is_empty() {
            return refuse("the path names no file beneath the allowed root");
        }
        let mut current = self.real.clone();
        for (i, part) in parts.iter().enumerate() {
            current.push(part);
            let meta = std::fs::symlink_metadata(&current)
                .or_else(|e| refuse(format!("{:?} cannot be read: {e}", part.as_os_str())))?;
            if meta.file_type().is_symlink() {
                return refuse(format!(
                    "{:?} is a symbolic link; symbolic links are not allowed",
                    part.as_os_str()
                ));
            }
            let last = i + 1 == parts.len();
            if last && !meta.is_file() {
                return refuse(format!("{:?} is not a regular file", part.as_os_str()));
            }
            if !last && !meta.is_dir() {
                return refuse(format!("{:?} is not a directory", part.as_os_str()));
            }
        }
        Ok(current)
    }
}
