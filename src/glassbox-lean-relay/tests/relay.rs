mod common;
use common::*;
use glassbox_lean_relay::cause::{fault_reply, Cause};
use glassbox_lean_relay::copyout::ArtefactSpec;
use glassbox_lean_relay::policy::{self, LaunchSpec, Limits, PolicyRefusal};
use glassbox_lean_relay::relay::*;
use glassbox_lean_relay::runner::*;
use std::cell::RefCell;
use std::os::unix::fs::symlink;
use std::time::Duration;

struct World {
    work: Tmp,
    config: RelayConfig,
    claim: std::path::PathBuf,
}

fn world() -> World {
    let work = Tmp::new("relay");
    let run_root = work.join("runs");
    std::fs::create_dir(&run_root).unwrap();
    let claim = work.join("claim.lean");
    std::fs::write(&claim, "theorem smoke : True := trivial\n").unwrap();
    let config = RelayConfig {
        image:
            "glassbox-lean@sha256:0000000000000000000000000000000000000000000000000000000000000000"
                .into(),
        cache_volume: "glassbox-mathlib-cache".into(),
        library_dir: "/opt/glassbox/lean".into(),
        cpus: "1".into(),
        artefacts: vec![ArtefactSpec {
            name: "export.ndjson".into(),
            max_bytes: 4096,
        }],
        run_root,
    };
    World {
        work,
        config,
        claim,
    }
}

fn request(w: &World, decl: &str) -> Request {
    Request {
        claim_path: w.claim.clone(),
        declaration: decl.into(),
        limits: Limits {
            timeout_seconds: 30,
            memory_mib: 256,
            pids: 32,
        },
    }
}

fn write_export(out: &std::path::Path) {
    std::fs::write(out.join("export.ndjson"), "{}\n").unwrap();
}

fn relay<'a>(w: &'a World, runner: &'a dyn ContainerRunner) -> Relay<'a> {
    Relay {
        config: &w.config,
        runner,
        argv_builder: policy::build_argv,
    }
}

fn cause_fixture(c: Cause) -> Vec<u8> {
    fixture(&format!("cause_{}", c.word())).bytes
}

/// A plant that is a fault: the reply is exactly the fixture's bytes and carries the cause.
fn assert_fault(o: &Outcome, c: Cause) {
    assert_eq!(o.cause, Some(c), "{}", o.detail);
    assert_eq!(o.record, cause_fixture(c));
    assert!(o.artefact_dir.is_none());
    match c {
        Cause::Cancel => assert!(o.reply.is_none(), "a cancelled call gets no reply (F04)"),
        _ => assert_eq!(o.reply.as_deref(), Some(&cause_fixture(c)[..])),
    }
}

#[test]
fn the_fault_reply_equals_the_providers_fixture_for_every_cause() {
    for c in Cause::ALL {
        assert_eq!(fault_reply(c), cause_fixture(c), "{}", c.word());
    }
}

#[test]
fn byte_identity_every_plant_passes_through_unchanged() {
    for f in fixtures().into_iter().filter(|f| f.kind == "plant") {
        let w = world();
        let decl = first_declaration(&f.bytes);
        let stub = StubRunner::ok(&f.bytes).with_effect(write_export);
        let o = relay(&w, &stub)
            .call(&request(&w, &decl), &CancelToken::new())
            .unwrap();
        assert_eq!(o.cause, None, "{}: {}", f.name, o.detail);
        assert_eq!(o.reply.as_deref(), Some(&f.bytes[..]), "{}", f.name);
        assert_eq!(o.record, f.bytes);
        let dir = o.artefact_dir.clone().unwrap();
        assert_eq!(std::fs::read(dir.join("export.ndjson")).unwrap(), b"{}\n");
    }
}

#[test]
fn the_argv_the_runner_sees_is_the_expected_list() {
    let w = world();
    let smoke = fixture("smoke").bytes;
    let stub = StubRunner::ok(&smoke).with_effect(write_export);
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_eq!(o.cause, None);
    let seen = stub.seen.borrow();
    assert_eq!(seen.len(), 1);
    let a = &seen[0];
    assert_eq!(a[0], "run");
    assert!(a.windows(2).any(|p| p == ["--network", "none"]));
    assert!(a.windows(2).any(|p| p == ["--pids-limit", "32"]));
    assert!(a.windows(2).any(|p| p == ["--memory", "256m"]));
    // exactly one writable mount, and it is the run's own output directory
    let out = mount_src(a, "/out").unwrap();
    assert!(out.starts_with(w.config.run_root.canonicalize().unwrap()));
}

// ---- one plant per cause, each with the fixed cause and the provider's fixture bytes ----

#[test]
fn plant_spawn_failure() {
    let w = world();
    let stub = StubRunner::new(RunOutcome::SpawnFailed("no docker".into()));
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::SpawnFailure);
}

#[test]
fn plant_timeout() {
    let w = world();
    let stub = StubRunner::new(RunOutcome::TimedOut);
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::Timeout);
}

#[test]
fn plant_cancel_gets_no_reply_and_the_record_is_the_fixture() {
    let w = world();
    let stub = StubRunner::new(RunOutcome::Cancelled);
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::Cancel);
}

#[test]
fn plant_crash() {
    let w = world();
    // a non-zero exit with no reply; a killed docker client (no exit code); and a non-zero exit WITH a valid reply, which
    // is not trusted as the library's answer
    for outcome in [
        RunOutcome::Exited {
            code: Some(1),
            stdout: vec![],
            stdout_truncated: false,
        },
        RunOutcome::Exited {
            code: None,
            stdout: vec![],
            stdout_truncated: false,
        },
        RunOutcome::Exited {
            code: Some(2),
            stdout: fixture("smoke").bytes,
            stdout_truncated: false,
        },
    ] {
        let stub = StubRunner::new(outcome).with_effect(write_export);
        let o = relay(&w, &stub)
            .call(&request(&w, "smoke"), &CancelToken::new())
            .unwrap();
        assert_fault(&o, Cause::Crash);
    }
}

#[test]
fn plant_malformed_output() {
    let w = world();
    let smoke = fixture("smoke").bytes;
    for stdout in [b"garbage".to_vec(), vec![], smoke[..20].to_vec()] {
        let stub = StubRunner::ok(&stdout).with_effect(write_export);
        let o = relay(&w, &stub)
            .call(&request(&w, "smoke"), &CancelToken::new())
            .unwrap();
        assert_fault(&o, Cause::MalformedOutput);
    }
    // output cut at the cap is malformed even if the cut bytes happen to parse
    let stub = StubRunner::new(RunOutcome::Exited {
        code: Some(0),
        stdout: smoke.clone(),
        stdout_truncated: true,
    })
    .with_effect(write_export);
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::MalformedOutput);
}

#[test]
fn plant_unknown_status_word() {
    let w = world();
    let smoke = fixture("smoke").bytes;
    let words =
        glassbox_lean_relay::validate::schema_enum_words("/$defs/claim/properties/status/enum");
    let known = words
        .iter()
        .find(|x| String::from_utf8_lossy(&smoke).contains(&format!("\"status\":\"{x}\"")))
        .unwrap();
    let bad = String::from_utf8(smoke).unwrap().replacen(
        &format!("\"status\":\"{known}\""),
        "\"status\":\"verified\"",
        1,
    );
    let stub = StubRunner::ok(bad.as_bytes()).with_effect(write_export);
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::UnknownStatusWord);
}

#[test]
fn plant_artefact_missing() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes); // no export written
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::ArtefactMissingOrMismatched);
    assert!(o.detail.contains("export.ndjson"));
}

#[test]
fn plant_artefact_mismatched_symlink_special_file_hard_link_and_oversize() {
    type Plant = Box<dyn Fn(&std::path::Path)>;
    let host = Tmp::new("relay-host");
    let host_file = host.join("secret");
    std::fs::write(&host_file, "host secret").unwrap();
    let hf = host_file.clone();
    let plants: Vec<(&str, Plant)> = vec![
        (
            "symlink",
            Box::new(move |out| symlink(&hf, out.join("export.ndjson")).unwrap()),
        ),
        (
            "fifo",
            Box::new(|out| {
                assert!(std::process::Command::new("mkfifo")
                    .arg(out.join("export.ndjson"))
                    .status()
                    .unwrap()
                    .success())
            }),
        ),
        (
            "socket",
            Box::new(|out| make_socket(&out.join("export.ndjson"))),
        ),
        ("hardlink", {
            let hf = host_file.clone();
            Box::new(move |out| std::fs::hard_link(&hf, out.join("export.ndjson")).unwrap())
        }),
        (
            "oversize",
            Box::new(|out| std::fs::write(out.join("export.ndjson"), vec![b'a'; 5000]).unwrap()),
        ),
        (
            "extra file",
            Box::new(|out| {
                write_export(out);
                std::fs::write(out.join("extra"), "x").unwrap()
            }),
        ),
        (
            "directory",
            Box::new(|out| std::fs::create_dir(out.join("export.ndjson")).unwrap()),
        ),
    ];
    for (name, plant) in plants {
        let w = world();
        let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(move |out| plant(out));
        let o = relay(&w, &stub)
            .call(&request(&w, "smoke"), &CancelToken::new())
            .unwrap();
        assert_eq!(
            o.cause,
            Some(Cause::ArtefactMissingOrMismatched),
            "{name}: {}",
            o.detail
        );
        assert_eq!(
            o.reply.as_deref(),
            Some(&cause_fixture(Cause::ArtefactMissingOrMismatched)[..]),
            "{name}"
        );
    }
    // the host file a hard link pointed at is untouched
    assert_eq!(std::fs::read(&host_file).unwrap(), b"host secret");
}

#[test]
fn plant_declaration_absent() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(write_export);
    let o = relay(&w, &stub)
        .call(&request(&w, "not_in_the_file"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::DeclarationAbsent);
}

#[test]
fn plant_unbounded_allocation_reads_resource_limit() {
    let w = world();
    // docker reports 137 when the memory limit kills the process
    let stub = StubRunner::new(RunOutcome::Exited {
        code: Some(137),
        stdout: vec![],
        stdout_truncated: false,
    });
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_fault(&o, Cause::ResourceLimit);
}

/// A runner that records the policy's argv and then really runs a different program through the real process runner.
struct Delegating {
    real: ProcessRunner,
    script: String,
    seen: RefCell<Vec<Vec<String>>>,
}

impl ContainerRunner for Delegating {
    fn run(&self, argv: &[String], name: &str, wall: Duration, cancel: &CancelToken) -> RunOutcome {
        self.seen.borrow_mut().push(argv.to_vec());
        self.real
            .run(&["-c".to_string(), self.script.clone()], name, wall, cancel)
    }
}

fn delegating(script: &str) -> Delegating {
    Delegating {
        real: ProcessRunner {
            program: "sh".into(),
            stop_program: None,
            max_stdout_bytes: 1 << 20,
        },
        script: script.into(),
        seen: RefCell::new(vec![]),
    }
}

#[test]
fn plant_unbounded_loop_really_times_out() {
    let w = world();
    let d = delegating("while :; do :; done");
    let mut req = request(&w, "smoke");
    req.limits.timeout_seconds = 1;
    let o = relay(&w, &d).call(&req, &CancelToken::new()).unwrap();
    assert_fault(&o, Cause::Timeout);
}

#[test]
fn plant_cancel_really_kills_and_gets_no_reply() {
    let w = world();
    let d = delegating("sleep 60");
    let cancel = CancelToken::new();
    let c2 = cancel.clone();
    let h = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(400));
        c2.cancel();
    });
    let o = relay(&w, &d).call(&request(&w, "smoke"), &cancel).unwrap();
    h.join().unwrap();
    assert_fault(&o, Cause::Cancel);
}

#[test]
fn a_real_process_that_prints_a_valid_reply_passes_through_byte_identical() {
    let w = world();
    let smoke = fixture("smoke");
    let path = w.work.join("reply.json");
    std::fs::write(&path, &smoke.bytes).unwrap();
    let d = delegating(&format!("cat '{}'", path.display()));
    // no effect on the output directory, so the artefact is missing; use a config that expects none
    let config = RelayConfig {
        artefacts: vec![],
        ..w.config.clone()
    };
    let r = Relay {
        config: &config,
        runner: &d,
        argv_builder: policy::build_argv,
    };
    let o = r.call(&request(&w, "smoke"), &CancelToken::new()).unwrap();
    assert_eq!(o.cause, None, "{}", o.detail);
    assert_eq!(o.reply.as_deref(), Some(&smoke.bytes[..]));
}

// ---- the argv assertion before the start ----

fn weakened_builder(spec: &LaunchSpec) -> Result<Vec<String>, PolicyRefusal> {
    let mut a = policy::build_argv(spec)?;
    let i = a.iter().position(|x| x == "--network").unwrap();
    a.remove(i);
    a.remove(i);
    Ok(a)
}

#[test]
fn plant_a_changed_argv_fails_the_assertion_and_nothing_starts() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(write_export);
    let r = Relay {
        config: &w.config,
        runner: &stub,
        argv_builder: weakened_builder,
    };
    let o = r.call(&request(&w, "smoke"), &CancelToken::new()).unwrap();
    assert_fault(&o, Cause::SpawnFailure);
    assert!(
        stub.seen.borrow().is_empty(),
        "the runner must not be started"
    );
    assert!(o.detail.contains("argv"));
}

// ---- requests the relay refuses outright, and the run's own directory ----

#[test]
fn bad_requests_are_refused_not_run() {
    let w = world();
    let stub = StubRunner::ok(b"");
    let r = relay(&w, &stub);
    let cancel = CancelToken::new();
    assert!(r.call(&request(&w, "-x"), &cancel).is_err());
    assert!(r.call(&request(&w, ""), &cancel).is_err());
    let mut req = request(&w, "smoke");
    req.claim_path = w.work.join("missing.lean");
    assert!(r.call(&req, &cancel).is_err());
    let link = w.work.join("link.lean");
    symlink(&w.claim, &link).unwrap();
    req.claim_path = link;
    assert!(r.call(&req, &cancel).is_err());
    let mut req = request(&w, "smoke");
    req.limits.pids = 0;
    assert!(r.call(&req, &cancel).is_err());
    assert!(stub.seen.borrow().is_empty());
}

#[test]
fn the_run_directory_is_removed_with_the_outcome() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(write_export);
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    let run_dir = o.run_dir().to_path_buf();
    assert!(run_dir.exists());
    drop(o);
    assert!(!run_dir.exists());
    assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
}

#[test]
fn a_fault_outcome_also_leaves_nothing_behind() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(|out| {
        write_export(out);
        symlink("/etc/hostname", out.join("evil")).unwrap();
    });
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &CancelToken::new())
        .unwrap();
    assert_eq!(o.cause, Some(Cause::ArtefactMissingOrMismatched));
    drop(o);
    assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
}
