//! The container policy: ONE function builds the only command form; the host asserts the exact argv before the start.

use std::path::{Path, PathBuf};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Limits {
    pub timeout_seconds: u64,
    pub memory_mib: u64,
    pub pids: u64,
}

/// What a launch needs. No field is a docker flag; the policy writes every flag itself.
#[derive(Clone, Debug)]
pub struct LaunchSpec {
    /// Container name, `glassbox-` and a closed alphabet.
    pub name: String,
    /// Image reference (by digest in real use).
    pub image: String,
    /// Which form `image` is in; each form has its own check.
    pub image_kind: ImageKind,
    /// The claim file on the host: a regular file, no symlink on its path, mounted read-only at `CLAIM_TARGET`.
    pub claim_file: PathBuf,
    /// The handoff directory on the host. Stage `Elaborate`: the one writable mount, at `OUT_TARGET`. Stage `Judge`: the
    /// same directory, read-only, at `IN_TARGET`.
    pub out_dir: PathBuf,
    /// Which of the two containers this is.
    pub stage: Stage,
    /// The Mathlib cache: a named volume, mounted read-only at `CACHE_TARGET`.
    pub cache_volume: String,
    /// The working directory inside the image.
    pub library_dir: String,
    /// The compiled library executable inside the image, run directly (no `lake env`).
    pub executable: String,
    /// The value of `LEAN_PATH` inside the container.
    pub lean_path: String,
    /// The declaration the status is asked of; cannot start with `-`.
    pub declaration: String,
    pub limits: Limits,
    /// CPUs the container may use (a decimal such as `1` or `1.5`); set by the relay's configuration, not the request.
    pub cpus: String,
}

/// How an image is named. Two forms, never a loosened pattern: a registry digest (`name@sha256:<64 hex>`), or the local
/// image ID (`sha256:<64 hex>`) of an image built on this host, which docker accepts as a reference.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ImageKind {
    Digest,
    Id,
}

/// The two containers of a call (the ACE's two-stage ruling). They are never the same container and never share a
/// writable mount: the claim's code runs only in `Elaborate`; `Judge` sees its output read-only.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stage {
    Elaborate,
    Judge,
}

pub const CLAIM_TARGET: &str = "/claim/claim.lean";
pub const CACHE_TARGET: &str = "/cache";
pub const OUT_TARGET: &str = "/out";
pub const IN_TARGET: &str = "/in";
pub const USER: &str = "65532:65532";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PolicyRefusal(pub String);

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ArgvMismatch {
    pub index: Option<usize>,
    pub detail: String,
}

fn refuse<T>(why: impl Into<String>) -> Result<T, PolicyRefusal> {
    Err(PolicyRefusal(why.into()))
}

fn in_alphabet(s: &str, extra: &str) -> bool {
    !s.is_empty()
        && s.chars()
            .all(|c| c.is_ascii_alphanumeric() || extra.contains(c))
}

fn check_name(name: &str) -> Result<(), PolicyRefusal> {
    match name.strip_prefix("glassbox-") {
        Some(rest) if in_alphabet(rest, "_.-") => Ok(()),
        _ => refuse(format!(
            "container name {name:?} must be glassbox- and a closed alphabet"
        )),
    }
}

/// A host path that may reach a `--mount`: absolute, UTF-8, free of what would add a mount option, and its own real path
/// (no symlink, `.` or `..` anywhere on it). Returns the path as text.
fn check_host_path(p: &Path, what: &str) -> Result<String, PolicyRefusal> {
    let Some(text) = p.to_str() else {
        return refuse(format!("{what}: the path is not UTF-8"));
    };
    if !p.is_absolute() {
        return refuse(format!("{what}: {text:?} is not an absolute path"));
    }
    if text.chars().any(|c| ",\"'\n\r\0=".contains(c)) {
        return refuse(format!(
            "{what}: {text:?} holds a character that would add --mount options"
        ));
    }
    match std::fs::canonicalize(p) {
        Ok(real) if real == p => Ok(text.to_string()),
        Ok(real) => refuse(format!(
            "{what}: {text:?} is not its own real path (resolves to {}): a symlink is on the path",
            real.display()
        )),
        Err(e) => refuse(format!("{what}: {text:?} cannot be read: {e}")),
    }
}

fn check_limits(l: &Limits) -> Result<(), PolicyRefusal> {
    if !(1..=86_400).contains(&l.timeout_seconds)
        || !(1..=1_048_576).contains(&l.memory_mib)
        || !(1..=1_000_000).contains(&l.pids)
    {
        return refuse(format!(
            "limits {l:?} are outside 1..=86400 s, 1..=1048576 MiB, 1..=1000000 pids"
        ));
    }
    Ok(())
}

fn check_cpus(c: &str) -> Result<(), PolicyRefusal> {
    let ok = match c.split_once('.') {
        None => !c.is_empty() && c.chars().all(|x| x.is_ascii_digit()),
        Some((a, b)) => {
            !a.is_empty() && !b.is_empty() && a.chars().chain(b.chars()).all(|x| x.is_ascii_digit())
        }
    };
    match c.parse::<f64>() {
        Ok(v) if ok && v > 0.0 && v <= 64.0 => Ok(()),
        _ => refuse(format!("cpus {c:?} is not a decimal in (0, 64]")),
    }
}

fn check_declaration(d: &str) -> Result<(), PolicyRefusal> {
    if d.is_empty() || d.starts_with('-') || d.chars().any(|c| c.is_whitespace() || c.is_control())
    {
        return refuse(format!("declaration {d:?} is empty, starts with '-', or holds whitespace or a control character"));
    }
    Ok(())
}

/// An image is named by digest only: a repository part in a closed alphabet, then `@sha256:` and 64 lowercase hex digits.
/// A tag or a bare name would let the image change under the same argv (images pinned by digest, AGENTS.md).
fn check_image(image: &str) -> Result<(), PolicyRefusal> {
    let ok = image.split_once("@sha256:").is_some_and(|(repo, digest)| {
        repo.starts_with(|c: char| c.is_ascii_alphanumeric())
            && in_alphabet(repo, "_.:/-")
            && digest.len() == 64
            && digest
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    });
    if ok {
        Ok(())
    } else {
        refuse(format!(
            "image {image:?} is not pinned by digest (name@sha256: and 64 lowercase hex digits)"
        ))
    }
}

/// The local image ID form: exactly `sha256:` and 64 lowercase hex digits, nothing before or after. Its own check; the
/// digest check above is not loosened to admit it.
fn check_image_id(image: &str) -> Result<(), PolicyRefusal> {
    let ok = image.strip_prefix("sha256:").is_some_and(|hex| {
        hex.len() == 64
            && hex
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    });
    if ok {
        Ok(())
    } else {
        refuse("image id is not sha256: and 64 lowercase hex digits".to_string())
    }
}

/// The ONLY command form: the argument list after `docker`. Every flag is written here and nowhere else; a caller supplies
/// values, never flags, and each value is checked against a closed form first.
pub fn build_argv(spec: &LaunchSpec) -> Result<Vec<String>, PolicyRefusal> {
    use std::os::unix::fs::MetadataExt;
    check_name(&spec.name)?;
    match spec.image_kind {
        ImageKind::Digest => check_image(&spec.image)?,
        ImageKind::Id => check_image_id(&spec.image)?,
    }
    match spec.cache_volume.strip_prefix("glassbox-") {
        Some(rest) if in_alphabet(rest, "_.-") => {}
        _ => {
            return refuse(format!(
                "cache volume {:?} must be a glassbox- named volume",
                spec.cache_volume
            ))
        }
    }
    if !spec.library_dir.starts_with('/')
        || !in_alphabet(&spec.library_dir[1..], "_./-")
        || spec.library_dir.split('/').any(|s| s == "..")
    {
        return refuse(format!(
            "library dir {:?} must be an absolute path in a closed alphabet",
            spec.library_dir
        ));
    }
    if !spec.executable.starts_with('/')
        || !in_alphabet(&spec.executable[1..], "_./-")
        || spec.executable.split('/').any(|s| s == "..")
    {
        return refuse(format!(
            "executable {:?} must be an absolute path in a closed alphabet",
            spec.executable
        ));
    }
    // LEAN_PATH: absolute directories joined by ':' (a closed alphabet; no ',' or whitespace)
    if spec.lean_path.is_empty()
        || !in_alphabet(&spec.lean_path, "_./:*-")
        || spec.lean_path.split(':').any(|p| !p.starts_with('/'))
        || spec.lean_path.split('/').any(|s| s == "..")
    {
        return refuse(format!(
            "LEAN_PATH {:?} must be absolute directories in a closed alphabet",
            spec.lean_path
        ));
    }
    check_declaration(&spec.declaration)?;
    check_limits(&spec.limits)?;
    check_cpus(&spec.cpus)?;

    let claim = check_host_path(&spec.claim_file, "claim file")?;
    let out = check_host_path(&spec.out_dir, "output directory")?;
    let cm = std::fs::symlink_metadata(&spec.claim_file)
        .map_err(|e| PolicyRefusal(format!("claim file: {e}")))?;
    if !cm.file_type().is_file() {
        return refuse(format!(
            "claim file {claim:?} is not a regular file (a directory, socket, device or pipe)"
        ));
    }
    if cm.nlink() != 1 {
        return refuse(format!("claim file {claim:?} has another hard link"));
    }
    let om = std::fs::symlink_metadata(&spec.out_dir)
        .map_err(|e| PolicyRefusal(format!("output directory: {e}")))?;
    if !om.file_type().is_dir() {
        return refuse(format!("output {out:?} is not a directory"));
    }
    if spec.claim_file.starts_with(&spec.out_dir) {
        return refuse("the claim file lies inside the one writable output directory");
    }

    let mut a: Vec<String> = Vec::new();
    let mut put = |items: &[&str]| a.extend(items.iter().map(|s| s.to_string()));
    put(&["run", "--rm", "--pull", "never", "--name", &spec.name]);
    put(&[
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--user",
        USER,
    ]);
    put(&["--pids-limit", &spec.limits.pids.to_string()]);
    let mem = format!("{}m", spec.limits.memory_mib);
    put(&[
        "--memory",
        &mem,
        "--memory-swap",
        &mem,
        "--cpus",
        &spec.cpus,
    ]);
    put(&["--tmpfs", "/tmp:rw,nosuid,nodev,size=64m"]);
    put(&[
        "--mount",
        &format!("type=bind,src={claim},dst={CLAIM_TARGET},readonly"),
    ]);
    put(&[
        "--mount",
        &format!(
            "type=volume,src={},dst={CACHE_TARGET},readonly",
            spec.cache_volume
        ),
    ]);
    match spec.stage {
        Stage::Elaborate => {
            put(&["--mount", &format!("type=bind,src={out},dst={OUT_TARGET}")]);
        }
        Stage::Judge => {
            put(&[
                "--mount",
                &format!("type=bind,src={out},dst={IN_TARGET},readonly"),
            ]);
        }
    }
    put(&["-e", &format!("LEAN_PATH={}", spec.lean_path)]);
    match spec.stage {
        Stage::Elaborate => put(&["-e", "GLASSBOX_STATUS_SCRATCH=/out"]),
        Stage::Judge => put(&[
            "-e",
            "GLASSBOX_STATUS_HANDOFF=/in/handoff",
            "-e",
            "GLASSBOX_STATUS_SCRATCH=/tmp",
        ]),
    }
    put(&["--workdir", &spec.library_dir, &spec.image]);
    match spec.stage {
        Stage::Elaborate => put(&[
            &spec.executable,
            "elaborate",
            CLAIM_TARGET,
            &spec.declaration,
        ]),
        Stage::Judge => put(&[&spec.executable, "judge", &spec.declaration, CLAIM_TARGET]),
    }
    Ok(a)
}

/// The expected list, written out flat and separately from `build_argv`; the host compares the two before any start.
/// It assumes a spec `build_argv` accepted, and reads paths as given.
pub fn expected_argv(spec: &LaunchSpec) -> Vec<String> {
    let l = &spec.limits;
    let handoff_mount = match spec.stage {
        Stage::Elaborate => format!("type=bind,src={},dst=/out", spec.out_dir.display()),
        Stage::Judge => format!("type=bind,src={},dst=/in,readonly", spec.out_dir.display()),
    };
    let command: Vec<String> = match spec.stage {
        Stage::Elaborate => vec![
            spec.executable.clone(),
            "elaborate".into(),
            "/claim/claim.lean".into(),
            spec.declaration.clone(),
        ],
        Stage::Judge => vec![
            spec.executable.clone(),
            "judge".into(),
            spec.declaration.clone(),
            "/claim/claim.lean".into(),
        ],
    };
    let mut v: Vec<String> = [
        "run".to_string(),
        "--rm".into(),
        "--pull".into(),
        "never".into(),
        "--name".into(),
        spec.name.clone(),
        "--network".into(),
        "none".into(),
        "--read-only".into(),
        "--cap-drop".into(),
        "ALL".into(),
        "--security-opt".into(),
        "no-new-privileges".into(),
        "--user".into(),
        "65532:65532".into(),
        "--pids-limit".into(),
        format!("{}", l.pids),
        "--memory".into(),
        format!("{}m", l.memory_mib),
        "--memory-swap".into(),
        format!("{}m", l.memory_mib),
        "--cpus".into(),
        spec.cpus.clone(),
        "--tmpfs".into(),
        "/tmp:rw,nosuid,nodev,size=64m".into(),
        "--mount".into(),
        format!(
            "type=bind,src={},dst=/claim/claim.lean,readonly",
            spec.claim_file.display()
        ),
        "--mount".into(),
        format!("type=volume,src={},dst=/cache,readonly", spec.cache_volume),
        "--mount".into(),
        handoff_mount,
        "-e".into(),
        format!("LEAN_PATH={}", spec.lean_path),
    ]
    .to_vec();
    let stage_env: &[&str] = match spec.stage {
        Stage::Elaborate => &["-e", "GLASSBOX_STATUS_SCRATCH=/out"],
        Stage::Judge => &[
            "-e",
            "GLASSBOX_STATUS_HANDOFF=/in/handoff",
            "-e",
            "GLASSBOX_STATUS_SCRATCH=/tmp",
        ],
    };
    v.extend(stage_env.iter().map(|x| x.to_string()));
    v.extend([
        "--workdir".to_string(),
        spec.library_dir.clone(),
        spec.image.clone(),
    ]);
    v.extend(command);
    v
}

/// Exact comparison of the argv about to be started with the expected list.
pub fn assert_exact(actual: &[String], expected: &[String]) -> Result<(), ArgvMismatch> {
    if let Some(i) = (0..actual.len().min(expected.len())).find(|&i| actual[i] != expected[i]) {
        return Err(ArgvMismatch {
            index: Some(i),
            detail: format!(
                "argv element {i} is {:?}, expected {:?}",
                actual[i], expected[i]
            ),
        });
    }
    if actual.len() != expected.len() {
        return Err(ArgvMismatch {
            index: Some(actual.len().min(expected.len())),
            detail: format!(
                "argv has {} elements, expected {}",
                actual.len(),
                expected.len()
            ),
        });
    }
    Ok(())
}

/// The argument list that removes a container by name (the process-group kill stops only the client).
pub fn kill_argv(name: &str) -> Result<Vec<String>, PolicyRefusal> {
    check_name(name)?;
    Ok(vec!["kill".to_string(), name.to_string()])
}
