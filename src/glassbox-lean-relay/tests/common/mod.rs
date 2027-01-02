//! Shared test helpers: the provider's fixtures (read by the index, never copied), throwaway directories, a stub runner.
#![allow(dead_code)]

use glassbox_lean_relay::runner::{CancelToken, ContainerRunner, RunOutcome};
use std::cell::RefCell;
use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

pub fn fake_dir() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../../docs/design/contracts/lean-status-fake")
}

pub struct Fixture {
    pub name: String,
    pub kind: String,
    pub cause: Option<String>,
    pub bytes: Vec<u8>,
}

/// Every fixture of the provider's fake, by its index.
pub fn fixtures() -> Vec<Fixture> {
    let dir = fake_dir();
    let index: serde_json::Value =
        serde_json::from_slice(&std::fs::read(dir.join("index.json")).unwrap()).unwrap();
    index["fixtures"]
        .as_array()
        .unwrap()
        .iter()
        .map(|f| Fixture {
            name: f["name"].as_str().unwrap().to_string(),
            kind: f["kind"].as_str().unwrap().to_string(),
            cause: f.get("cause").map(|c| c.as_str().unwrap().to_string()),
            bytes: std::fs::read(dir.join(f["file"].as_str().unwrap())).unwrap(),
        })
        .collect()
}

pub fn fixture(name: &str) -> Fixture {
    fixtures()
        .into_iter()
        .find(|f| f.name == name)
        .unwrap_or_else(|| panic!("no fixture {name}"))
}

/// The declaration of the first claim of a file reply fixture.
pub fn first_declaration(bytes: &[u8]) -> String {
    let v: serde_json::Value = serde_json::from_slice(bytes).unwrap();
    v["claims"][0]["declaration"].as_str().unwrap().to_string()
}

static COUNTER: AtomicU64 = AtomicU64::new(0);

/// A throwaway directory under cargo's test tmp dir, removed (by its exact path) when dropped.
pub struct Tmp(pub PathBuf);

impl Tmp {
    pub fn new(tag: &str) -> Tmp {
        let n = COUNTER.fetch_add(1, Ordering::SeqCst);
        let p = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!(
            "u2-{}-{}-{}",
            tag,
            std::process::id(),
            n
        ));
        assert!(!p.exists(), "scratch {} already exists", p.display());
        std::fs::create_dir_all(&p).unwrap();
        Tmp(p.canonicalize().unwrap())
    }
    pub fn path(&self) -> &Path {
        &self.0
    }
    pub fn join(&self, s: &str) -> PathBuf {
        self.0.join(s)
    }
}

impl Drop for Tmp {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

/// Make a unix socket file at `at`. A socket's path is limited to about a hundred bytes, so it is bound under a short
/// name in the system temp area and renamed into place (the rename moves the inode; nothing is left behind there).
pub fn make_socket(at: &Path) {
    let n = COUNTER.fetch_add(1, Ordering::SeqCst);
    let short = PathBuf::from(format!("/tmp/u2s-{}-{}", std::process::id(), n));
    assert!(!short.exists());
    drop(std::os::unix::net::UnixListener::bind(&short).unwrap());
    std::fs::rename(&short, at).unwrap();
}

/// The host path a `--mount` in `argv` maps to `dst` (how the stub finds a directory from the argv alone).
pub fn mount_src(argv: &[String], dst: &str) -> Option<PathBuf> {
    let want = format!("dst={}", dst);
    argv.iter()
        .find(|a| a.starts_with("type=bind") && a.split(',').any(|p| p == want))
        .and_then(|a| {
            a.split(',')
                .find_map(|p| p.strip_prefix("src="))
                .map(PathBuf::from)
        })
}

/// The `--mount` values of an argv, in order.
pub fn mounts(argv: &[String]) -> Vec<String> {
    argv.windows(2)
        .filter(|w| w[0] == "--mount")
        .map(|w| w[1].clone())
        .collect()
}

/// What a well-behaved stage 1 leaves: the handoff file the test configuration expects.
pub fn handoff_ok(out: &Path) {
    std::fs::create_dir_all(out.join("handoff")).unwrap();
    std::fs::write(out.join("handoff/elab.json"), "{}\n").unwrap();
}

pub fn exited(code: Option<i32>, stdout: &[u8]) -> RunOutcome {
    RunOutcome::Exited {
        code,
        stdout: stdout.to_vec(),
        stdout_truncated: false,
    }
}

/// A stub container runner behind the trait. It answers each start with the next outcome of its queue (stage 1 first) and
/// runs `effect` on the handoff directory during stage 1 (an argv holding `elaborate`). A start with an empty queue
/// panics: that container was never meant to start.
pub struct StubRunner {
    pub outcomes: RefCell<VecDeque<RunOutcome>>,
    pub effect: Box<dyn Fn(&Path)>,
    pub seen: RefCell<Vec<Vec<String>>>,
    pub names: RefCell<Vec<String>>,
    pub stopped: RefCell<Vec<String>>,
    /// Containers a start left running: a stage-1 start leaves its container "running" until `stop` names it.
    pub live: RefCell<Vec<String>>,
    /// Set when a judge start found a container still running: the fault the relay must never cause.
    pub overlap: RefCell<bool>,
}

impl StubRunner {
    /// Only stage 1 may start, and it ends as `outcome`.
    pub fn new(outcome: RunOutcome) -> StubRunner {
        StubRunner::stages(vec![outcome])
    }
    pub fn stages(outcomes: Vec<RunOutcome>) -> StubRunner {
        StubRunner {
            outcomes: RefCell::new(outcomes.into()),
            effect: Box::new(handoff_ok),
            seen: RefCell::new(vec![]),
            names: RefCell::new(vec![]),
            stopped: RefCell::new(vec![]),
            live: RefCell::new(vec![]),
            overlap: RefCell::new(false),
        }
    }
    pub fn with_effect(mut self, f: impl Fn(&Path) + 'static) -> StubRunner {
        self.effect = Box::new(f);
        self
    }
    /// Stage 1 exits cleanly; stage 2 prints `stdout` and exits 0.
    pub fn ok(stdout: &[u8]) -> StubRunner {
        StubRunner::stages(vec![exited(Some(0), b""), exited(Some(0), stdout)])
    }
}

impl ContainerRunner for StubRunner {
    fn run(
        &self,
        argv: &[String],
        name: &str,
        _wall: Duration,
        _cancel: &CancelToken,
    ) -> RunOutcome {
        self.seen.borrow_mut().push(argv.to_vec());
        self.names.borrow_mut().push(name.to_string());
        if argv.iter().any(|a| a == "elaborate") {
            if let Some(out) = mount_src(argv, "/out") {
                (self.effect)(&out);
            }
            self.live.borrow_mut().push(name.to_string());
        } else if !self.live.borrow().is_empty() {
            *self.overlap.borrow_mut() = true;
        }
        self.outcomes
            .borrow_mut()
            .pop_front()
            .expect("a container was started that should not have been")
    }

    fn stop(&self, name: &str) -> Result<(), String> {
        self.stopped.borrow_mut().push(name.to_string());
        self.live.borrow_mut().retain(|n| n != name);
        Ok(())
    }
}
