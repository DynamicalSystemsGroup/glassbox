mod common;
use common::*;
use glassbox_lean_relay::cause::{fault_reply, Cause};
use glassbox_lean_relay::copyout::{library_handoff, ArtefactSpec, Handoff};
use glassbox_lean_relay::policy::{self, LaunchSpec, Limits, PolicyRefusal};
use glassbox_lean_relay::relay::*;
use glassbox_lean_relay::runner::*;
use std::cell::RefCell;
use std::os::unix::fs::{symlink, PermissionsExt};
use std::time::{Duration, Instant};

const DIGEST: &str =
    "glassbox-lean@sha256:0000000000000000000000000000000000000000000000000000000000000000";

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
        image_digest: Some(DIGEST.into()),
        image_id: None,
        cache_volume: "glassbox-mathlib-cache".into(),
        library_dir: "/opt/glassbox/lean".into(),
        executable: "/opt/glassbox/lean/.lake/build/bin/glassbox-status".into(),
        lean_path: "/cache/project/.lake/packages/mathlib/.lake/build/lib/lean:/cache/project/.lake/packages/batteries/.lake/build/lib/lean".into(),
        cpus: "1".into(),
        handoff: Some(
            Handoff::new(vec![ArtefactSpec {
                name: "handoff/elab.json".into(),
                max_bytes: 4096,
                required: true,
            }])
            .unwrap(),
        ),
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

fn relay<'a>(w: &'a World, runner: &'a dyn ContainerRunner) -> Relay<'a> {
    Relay::new(&w.config, runner)
}

fn call(w: &World, runner: &dyn ContainerRunner, decl: &str) -> Outcome {
    relay(w, runner)
        .call(&request(w, decl), &CancelToken::new())
        .unwrap()
}

fn cause_fixture(c: Cause) -> Vec<u8> {
    fixture(&format!("cause_{}", c.word())).bytes
}

/// A plant that is a fault: the reply is exactly the fixture's bytes and carries the cause.
fn assert_fault(o: &Outcome, c: Cause) {
    assert_eq!(o.cause, Some(c), "{}", o.detail);
    assert_eq!(o.record, cause_fixture(c));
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
        let stub = StubRunner::ok(&f.bytes);
        let o = call(&w, &stub, &decl);
        assert_eq!(o.cause, None, "{}: {}", f.name, o.detail);
        assert_eq!(o.reply.as_deref(), Some(&f.bytes[..]), "{}", f.name);
        assert_eq!(o.record, f.bytes);
    }
}

// ---- the two containers ----

#[test]
fn the_two_containers_are_exactly_as_listed() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes);
    let o = call(&w, &stub, "smoke");
    assert_eq!(o.cause, None, "{}", o.detail);
    let seen = stub.seen.borrow();
    assert_eq!(seen.len(), 2);
    let names = stub.names.borrow();
    assert_ne!(names[0], names[1], "one container name for both stages");
    let (a, b) = (&seen[0], &seen[1]);

    // stage 1: claim read-only, cache read-only, ONE writable mount at /out
    let m1 = mounts(a);
    assert_eq!(m1.len(), 3, "{m1:?}");
    assert!(m1[0].ends_with("dst=/claim/claim.lean,readonly"));
    assert_eq!(
        m1[1],
        "type=volume,src=glassbox-mathlib-cache,dst=/cache,readonly"
    );
    assert!(m1[2].ends_with("dst=/out") && !m1[2].contains("readonly"));
    assert_eq!(m1.iter().filter(|m| !m.ends_with("readonly")).count(), 1);
    assert!(a.ends_with(&[
        "/opt/glassbox/lean/.lake/build/bin/glassbox-status".to_string(),
        "elaborate".into(),
        "/claim/claim.lean".into(),
        "smoke".into()
    ]));

    // stage 2: the same claim copy and cache read-only, /in = stage 1's /out READ-ONLY, no writable bind mount
    let m2 = mounts(b);
    assert_eq!(m2.len(), 3, "{m2:?}");
    assert_eq!(m2[0], m1[0]);
    assert_eq!(m2[1], m1[1]);
    assert!(m2[2].ends_with("dst=/in,readonly"), "{}", m2[2]);
    assert!(m2.iter().all(|m| m.ends_with("readonly")), "{m2:?}");
    assert_eq!(mount_src(b, "/in"), mount_src(a, "/out"));
    assert!(b.ends_with(&[
        "/opt/glassbox/lean/.lake/build/bin/glassbox-status".to_string(),
        "judge".into(),
        "smoke".into(),
        "/claim/claim.lean".into()
    ]));
    assert!(b
        .windows(2)
        .any(|p| p == ["--tmpfs", "/tmp:rw,nosuid,nodev,size=64m"]));

    // both: the same hardening, LEAN_PATH, no network
    for argv in [a, b] {
        assert!(argv.windows(2).any(|p| p == ["--network", "none"]));
        assert!(argv.windows(2).any(|p| p == ["--pids-limit", "32"]));
        assert!(argv.windows(2).any(|p| p == ["--memory", "256m"]));
        assert!(argv
            .iter()
            .any(|x| x.starts_with("LEAN_PATH=/cache/project/")));
        assert!(argv.contains(&"--read-only".to_string()));
        assert!(argv.windows(2).any(|p| p == ["--user", "65532:65532"]));
    }
    let out = mount_src(a, "/out").unwrap();
    assert!(out.starts_with(w.config.run_root.canonicalize().unwrap()));
}

// ---- one plant per cause, each with the fixed cause and the provider's fixture bytes ----

#[test]
fn plant_spawn_failure_in_either_stage() {
    let w = world();
    let stub = StubRunner::new(RunOutcome::SpawnFailed("no docker".into()));
    assert_fault(&call(&w, &stub, "smoke"), Cause::SpawnFailure);
    assert_eq!(
        stub.seen.borrow().len(),
        1,
        "stage 2 started after stage 1 failed to start"
    );

    let stub = StubRunner::stages(vec![
        exited(Some(0), b""),
        RunOutcome::SpawnFailed("no docker".into()),
    ]);
    assert_fault(&call(&w, &stub, "smoke"), Cause::SpawnFailure);
}

#[test]
fn plant_timeout_in_stage_1_reads_timeout_and_stage_2_does_not_start() {
    let w = world();
    let stub = StubRunner::new(RunOutcome::TimedOut { stop_error: None });
    let o = call(&w, &stub, "smoke");
    assert_fault(&o, Cause::Timeout);
    assert!(!o.detail.contains("FAILED"), "{}", o.detail);
    assert_eq!(
        stub.seen.borrow().len(),
        1,
        "stage 2 started after a stage 1 timeout"
    );
}

#[test]
fn plant_timeout_in_stage_2() {
    let w = world();
    let stub = StubRunner::stages(vec![
        exited(Some(0), b""),
        RunOutcome::TimedOut { stop_error: None },
    ]);
    let o = call(&w, &stub, "smoke");
    assert_fault(&o, Cause::Timeout);
    assert_eq!(*stub.stopped.borrow(), vec![stub.names.borrow()[0].clone()]);
}

#[test]
fn plant_cancel_in_stage_1_gets_no_reply_and_stage_2_does_not_start() {
    let w = world();
    let stub = StubRunner::new(RunOutcome::Cancelled { stop_error: None });
    assert_fault(&call(&w, &stub, "smoke"), Cause::Cancel);
    assert_eq!(stub.seen.borrow().len(), 1);
}

#[test]
fn a_cancel_seen_between_the_stages_starts_no_judge_container() {
    let w = world();
    let cancel = CancelToken::new();
    let c2 = cancel.clone();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(move |out| {
        handoff_ok(out);
        c2.cancel();
    });
    let o = relay(&w, &stub)
        .call(&request(&w, "smoke"), &cancel)
        .unwrap();
    assert_fault(&o, Cause::Cancel);
    assert_eq!(stub.seen.borrow().len(), 1);
}

#[test]
fn plant_cancel_in_stage_2_stops_both_containers() {
    let w = world();
    let stub = StubRunner::stages(vec![
        exited(Some(0), b""),
        RunOutcome::Cancelled { stop_error: None },
    ]);
    let o = call(&w, &stub, "smoke");
    assert_fault(&o, Cause::Cancel);
    // the runner stops stage 2's own container; the relay asks for stage 1's as well
    assert!(stub.stopped.borrow().contains(&stub.names.borrow()[0]));
}

#[test]
fn a_failed_container_stop_is_surfaced_in_the_detail_on_a_timeout_and_a_cancel() {
    let w = world();
    let t = StubRunner::new(RunOutcome::TimedOut {
        stop_error: Some("the stop program failed: exit 7".into()),
    });
    let o = call(&w, &t, "smoke");
    assert_fault(&o, Cause::Timeout);
    assert!(o.detail.contains("container stop FAILED"), "{}", o.detail);
    assert!(o.detail.contains("exit 7"), "{}", o.detail);
    assert!(o.detail.contains("may still be running"), "{}", o.detail);

    let c = StubRunner::stages(vec![
        exited(Some(0), b""),
        RunOutcome::Cancelled {
            stop_error: Some("could not start".into()),
        },
    ]);
    let o = call(&w, &c, "smoke");
    assert_fault(&o, Cause::Cancel);
    assert!(o.detail.contains("container stop FAILED"), "{}", o.detail);
}

#[test]
fn plant_crash() {
    let w = world();
    // in stage 2: a non-zero exit with no reply; a killed docker client (no exit code); and a non-zero exit WITH a valid
    // reply, which is not trusted as the library's answer
    for outcome in [
        exited(Some(1), b""),
        exited(None, b""),
        exited(Some(2), &fixture("smoke").bytes),
    ] {
        let stub = StubRunner::stages(vec![exited(Some(0), b""), outcome]);
        assert_fault(&call(&w, &stub, "smoke"), Cause::Crash);
    }
}

#[test]
fn stage_1_exit_code_and_stdout_are_ignored() {
    // the claim's code wrote them: a forged reply on stage 1's stdout changes nothing, and stage 2's reply is the one used
    let w = world();
    let smoke = fixture("smoke").bytes;
    let stub = StubRunner::stages(vec![
        exited(Some(3), &fixture("sorry").bytes),
        exited(Some(0), &smoke),
    ]);
    let o = call(&w, &stub, "smoke");
    assert_eq!(o.cause, None, "{}", o.detail);
    assert_eq!(o.reply.as_deref(), Some(&smoke[..]));
    // and a stage 1 that prints a perfect reply but leaves no handoff never reaches stage 2
    let stub = StubRunner::new(exited(Some(0), &smoke)).with_effect(|_| {});
    assert_fault(
        &call(&w, &stub, "smoke"),
        Cause::ArtefactMissingOrMismatched,
    );
    assert_eq!(stub.seen.borrow().len(), 1);
}

#[test]
fn plant_malformed_output() {
    let w = world();
    let smoke = fixture("smoke").bytes;
    for stdout in [b"garbage".to_vec(), vec![], smoke[..20].to_vec()] {
        let stub = StubRunner::ok(&stdout);
        assert_fault(&call(&w, &stub, "smoke"), Cause::MalformedOutput);
    }
    // output cut at the cap is malformed even if the cut bytes happen to parse
    let stub = StubRunner::stages(vec![
        exited(Some(0), b""),
        RunOutcome::Exited {
            code: Some(0),
            stdout: smoke,
            stdout_truncated: true,
        },
    ]);
    assert_fault(&call(&w, &stub, "smoke"), Cause::MalformedOutput);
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
    let stub = StubRunner::ok(bad.as_bytes());
    assert_fault(&call(&w, &stub, "smoke"), Cause::UnknownStatusWord);
}

#[test]
fn plant_declaration_absent_and_the_star_form() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes);
    assert_fault(
        &call(&w, &stub, "not_in_the_file"),
        Cause::DeclarationAbsent,
    );

    // `*` asks for every top-level theorem: any reply with at least one claim names it
    let multi = fixture("multi_claim").bytes;
    let stub = StubRunner::ok(&multi);
    let o = call(&w, &stub, "*");
    assert_eq!(o.cause, None, "{}", o.detail);
    assert_eq!(o.reply.as_deref(), Some(&multi[..]));
    // the `*` request reaches the policy as an ordinary declaration word
    assert!(stub.seen.borrow()[0].ends_with(&["*".to_string()]));
}

#[test]
fn plant_unbounded_allocation_reads_resource_limit_in_either_stage() {
    let w = world();
    // docker reports 137 when the memory limit kills the process
    let stub = StubRunner::new(exited(Some(137), b""));
    assert_fault(&call(&w, &stub, "smoke"), Cause::ResourceLimit);
    let stub = StubRunner::stages(vec![exited(Some(0), b""), exited(Some(137), b"")]);
    assert_fault(&call(&w, &stub, "smoke"), Cause::ResourceLimit);
}

// ---- the handoff directory is checked before stage 2 exists ----

#[test]
fn plant_handoff_symlink_fifo_socket_hard_link_oversize_extra_and_directory_never_start_stage_2() {
    type Plant = Box<dyn Fn(&std::path::Path)>;
    let host = Tmp::new("relay-host");
    let host_file = host.join("secret");
    std::fs::write(&host_file, "host secret").unwrap();
    #[allow(non_upper_case_globals)]
    const elab: &str = "handoff/elab.json";
    let (h1, h2) = (host_file.clone(), host_file.clone());
    let plants: Vec<(&str, Plant)> = vec![
        (
            "symlink",
            Box::new(move |out| {
                std::fs::create_dir_all(out.join("handoff")).unwrap();
                symlink(&h1, out.join(elab)).unwrap()
            }),
        ),
        ("symlinked directory", {
            let hp = host.path().to_path_buf();
            Box::new(move |out| symlink(&hp, out.join("handoff")).unwrap())
        }),
        (
            "fifo",
            Box::new(|out| {
                std::fs::create_dir_all(out.join("handoff")).unwrap();
                assert!(std::process::Command::new("mkfifo")
                    .arg(out.join(elab))
                    .status()
                    .unwrap()
                    .success())
            }),
        ),
        (
            "socket",
            Box::new(|out| {
                std::fs::create_dir_all(out.join("handoff")).unwrap();
                make_socket(&out.join(elab))
            }),
        ),
        (
            "hardlink",
            Box::new(move |out| {
                std::fs::create_dir_all(out.join("handoff")).unwrap();
                std::fs::hard_link(&h2, out.join(elab)).unwrap()
            }),
        ),
        (
            "oversize",
            Box::new(|out| {
                std::fs::create_dir_all(out.join("handoff")).unwrap();
                std::fs::write(out.join(elab), vec![b'a'; 5000]).unwrap()
            }),
        ),
        (
            "extra file",
            Box::new(|out| {
                handoff_ok(out);
                std::fs::write(out.join("handoff/extra"), "x").unwrap()
            }),
        ),
        (
            "extra file at the top",
            Box::new(|out| {
                handoff_ok(out);
                std::fs::write(out.join("extra"), "x").unwrap()
            }),
        ),
        (
            "extra directory",
            Box::new(|out| {
                handoff_ok(out);
                std::fs::create_dir(out.join("other")).unwrap()
            }),
        ),
        (
            "directory where the file belongs",
            Box::new(|out| std::fs::create_dir_all(out.join(elab)).unwrap()),
        ),
        ("missing required file", Box::new(|_| {})),
    ];
    for (name, plant) in plants {
        let w = world();
        let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(move |out| plant(out));
        let o = call(&w, &stub, "smoke");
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
        assert_eq!(stub.seen.borrow().len(), 1, "{name}: stage 2 was started");
    }
    // the host file a hard link pointed at is untouched
    assert_eq!(std::fs::read(&host_file).unwrap(), b"host secret");
}

#[test]
fn a_config_without_a_handoff_list_is_refused_and_nothing_starts() {
    // RequestRefused, not a reply-level fault: it is a wrong configuration, found before any run directory or container
    // exists, so there is no call to answer with a cause.
    let mut w = world();
    w.config.handoff = None;
    let (e, stub) = refused_with(&w);
    assert!(e.0.contains("handoff"), "{}", e.0);
    assert!(stub.seen.borrow().is_empty());
    assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
    // an empty list cannot be built at all
    assert!(Handoff::new(vec![]).is_err());
    // the library's three names work
    w.config.handoff = Some(library_handoff());
    let stub = StubRunner::ok(&fixture("smoke").bytes);
    assert_eq!(call(&w, &stub, "smoke").cause, None);
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(|out| {
        handoff_ok(out);
        std::fs::write(out.join("handoff/other"), "x").unwrap();
    });
    assert_fault(
        &call(&w, &stub, "smoke"),
        Cause::ArtefactMissingOrMismatched,
    );
}

// ---- real processes through the real runner ----

/// A runner that records the policy's argv and then really runs a chosen script per stage through the real runner.
struct Delegating {
    real: ProcessRunner,
    elaborate: String,
    judge: String,
    seen: RefCell<Vec<Vec<String>>>,
}

impl ContainerRunner for Delegating {
    fn run(&self, argv: &[String], name: &str, wall: Duration, cancel: &CancelToken) -> RunOutcome {
        self.seen.borrow_mut().push(argv.to_vec());
        let script = if argv.iter().any(|a| a == "elaborate") {
            &self.elaborate
        } else {
            &self.judge
        };
        self.real
            .run(&["-c".to_string(), script.clone()], name, wall, cancel)
    }
    fn stop(&self, name: &str) -> Result<(), String> {
        self.real.stop(name)
    }
}

fn delegating(elaborate: &str, judge: &str, stop_program: &str) -> Delegating {
    Delegating {
        real: ProcessRunner {
            program: "sh".into(),
            stop_program: stop_program.into(),
            max_stdout_bytes: 1 << 20,
        },
        elaborate: elaborate.into(),
        judge: judge.into(),
        seen: RefCell::new(vec![]),
    }
}

/// For tests whose real processes write nothing: one optional name, so an empty directory passes the check.
fn no_handoff(w: &mut World) {
    w.config.handoff = Some(
        Handoff::new(vec![ArtefactSpec {
            name: "handoff/elab.json".into(),
            max_bytes: 4096,
            required: false,
        }])
        .unwrap(),
    );
}

#[test]
fn plant_unbounded_loop_really_times_out_in_stage_1_and_stage_2_never_starts() {
    let mut w = world();
    no_handoff(&mut w);
    let d = delegating("while :; do :; done", "true", "true");
    let mut req = request(&w, "smoke");
    req.limits.timeout_seconds = 1;
    let o = relay(&w, &d).call(&req, &CancelToken::new()).unwrap();
    assert_fault(&o, Cause::Timeout);
    assert_eq!(d.seen.borrow().len(), 1);
}

fn pid_alive(pid: i32) -> bool {
    std::process::Command::new("kill")
        .args(["-0", &pid.to_string()])
        .stderr(std::process::Stdio::null())
        .status()
        .unwrap()
        .success()
}

#[test]
fn plant_cancel_really_kills_and_gets_no_reply() {
    let mut w = world();
    no_handoff(&mut w);
    let pidfile = w.work.join("child.pid");
    let d = delegating(
        &format!("sleep 60 & echo $! > '{}'; wait", pidfile.display()),
        "true",
        "true",
    );
    let cancel = CancelToken::new();
    let c2 = cancel.clone();
    let h = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(400));
        c2.cancel();
    });
    let start = Instant::now();
    let o = relay(&w, &d).call(&request(&w, "smoke"), &cancel).unwrap();
    h.join().unwrap();
    assert_fault(&o, Cause::Cancel);
    // a group kill that does nothing leaves `sleep 60` running and this call waiting for it
    assert!(
        start.elapsed() < Duration::from_secs(10),
        "the cancel took {:?}: the group kill did not happen",
        start.elapsed()
    );
    let pid: i32 = std::fs::read_to_string(&pidfile)
        .unwrap()
        .trim()
        .parse()
        .unwrap();
    let t = Instant::now();
    while t.elapsed() < Duration::from_secs(5) && pid_alive(pid) {
        std::thread::sleep(Duration::from_millis(50));
    }
    assert!(!pid_alive(pid), "the child {pid} outlived the cancel");
}

fn logging_stop(t: &Tmp) -> (String, std::path::PathBuf) {
    let log = t.join("stops.log");
    let script = t.join("stop.sh");
    std::fs::write(
        &script,
        format!("#!/bin/sh\necho \"$@\" >> '{}'\n", log.display()),
    )
    .unwrap();
    std::fs::set_permissions(&script, std::fs::Permissions::from_mode(0o755)).unwrap();
    (script.display().to_string(), log)
}

#[test]
fn a_real_cancel_in_stage_2_stops_both_containers_through_the_stop_program() {
    let mut w = world();
    no_handoff(&mut w);
    let t = Tmp::new("relay-stops");
    let (stop, log) = logging_stop(&t);
    let d = delegating("true", "sleep 60", &stop);
    let cancel = CancelToken::new();
    let c2 = cancel.clone();
    let h = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(600));
        c2.cancel();
    });
    let o = relay(&w, &d).call(&request(&w, "smoke"), &cancel).unwrap();
    h.join().unwrap();
    assert_fault(&o, Cause::Cancel);
    let stops = std::fs::read_to_string(&log).unwrap();
    assert!(stops.contains("-2"), "{stops}");
    assert!(stops.contains("-1"), "{stops}");
    assert_eq!(stops.lines().count(), 2, "{stops}");
}

#[test]
fn a_real_timeout_in_stage_2_stops_both_containers() {
    let mut w = world();
    no_handoff(&mut w);
    let t = Tmp::new("relay-stops2");
    let (stop, log) = logging_stop(&t);
    let d = delegating("true", "sleep 60", &stop);
    let mut req = request(&w, "smoke");
    req.limits.timeout_seconds = 1;
    let o = relay(&w, &d).call(&req, &CancelToken::new()).unwrap();
    assert_fault(&o, Cause::Timeout);
    let stops = std::fs::read_to_string(&log).unwrap();
    assert_eq!(stops.lines().count(), 2, "{stops}");
}

#[test]
fn a_real_runner_whose_stop_program_fails_reads_a_fault_with_the_detail() {
    let mut w = world();
    no_handoff(&mut w);
    let d = delegating("sleep 60", "true", "false");
    let mut req = request(&w, "smoke");
    req.limits.timeout_seconds = 1;
    let o = relay(&w, &d).call(&req, &CancelToken::new()).unwrap();
    assert_fault(&o, Cause::Timeout);
    assert!(o.detail.contains("container stop FAILED"), "{}", o.detail);
}

#[test]
fn a_real_process_that_prints_a_valid_reply_passes_through_byte_identical() {
    let mut w = world();
    no_handoff(&mut w);
    let smoke = fixture("smoke");
    let path = w.work.join("reply.json");
    std::fs::write(&path, &smoke.bytes).unwrap();
    let d = delegating(
        "echo forged; exit 9",
        &format!("cat '{}'", path.display()),
        "true",
    );
    let o = call(&w, &d, "smoke");
    assert_eq!(o.cause, None, "{}", o.detail);
    assert_eq!(o.reply.as_deref(), Some(&smoke.bytes[..]));
    assert_eq!(d.seen.borrow().len(), 2);
}

// ---- stage 1 is stopped before its output is mounted into stage 2 ----

#[test]
fn stage_two_never_starts_while_stage_ones_container_is_running() {
    let mut w = world();
    w.config.handoff = Some(library_handoff());
    let stub = StubRunner::ok(&fixture("smoke").bytes);
    let o = call(&w, &stub, "smoke");
    assert_eq!(o.cause, None, "{}", o.detail);
    assert!(
        !*stub.overlap.borrow(),
        "the judge started while the elaborate container was still running"
    );
    let names = stub.names.borrow();
    assert_eq!(*stub.stopped.borrow(), vec![names[0].clone()]);
}

#[test]
fn stage_one_is_stopped_before_its_tree_is_checked_so_a_refusal_has_stopped_it_too() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes)
        .with_effect(|out| std::fs::create_dir_all(out.join("handoff/evil")).unwrap());
    let o = call(&w, &stub, "smoke");
    assert_eq!(o.cause, Some(Cause::ArtefactMissingOrMismatched));
    assert_eq!(stub.seen.borrow().len(), 1, "the judge must not start");
    assert!(
        stub.live.borrow().is_empty(),
        "stage 1's container was left running"
    );
}

// ---- the two image forms ----

const IMAGE_ID: &str = "sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";

fn refused_with(w: &World) -> (RequestRefused, StubRunner) {
    let stub = StubRunner::ok(&fixture("smoke").bytes);
    let e = relay(w, &stub)
        .call(&request(w, "smoke"), &CancelToken::new())
        .err()
        .expect("the call must be refused");
    (e, stub)
}

#[test]
fn a_local_image_id_runs_both_stages_and_is_carried_verbatim() {
    let mut w = world();
    w.config.image_digest = None;
    w.config.image_id = Some(IMAGE_ID.into());
    let stub = StubRunner::ok(&fixture("smoke").bytes);
    let o = call(&w, &stub, "smoke");
    assert_eq!(o.cause, None, "{}", o.detail);
    let seen = stub.seen.borrow();
    assert_eq!(seen.len(), 2);
    for argv in seen.iter() {
        assert_eq!(argv.iter().filter(|x| *x == IMAGE_ID).count(), 1);
    }
}

#[test]
fn both_image_forms_set_is_refused_and_nothing_starts() {
    let mut w = world();
    w.config.image_id = Some(IMAGE_ID.into());
    let (e, stub) = refused_with(&w);
    assert!(e.0.contains("both"), "{}", e.0);
    assert!(stub.seen.borrow().is_empty());
}

#[test]
fn neither_image_form_set_is_refused_and_nothing_starts() {
    let mut w = world();
    w.config.image_digest = None;
    let (e, stub) = refused_with(&w);
    assert!(e.0.contains("neither"), "{}", e.0);
    assert!(stub.seen.borrow().is_empty());
}

#[test]
fn a_bad_image_id_is_refused_without_printing_it_and_nothing_starts() {
    let mut w = world();
    w.config.image_digest = None;
    w.config.image_id = Some("glassbox-lean:v4.37.0".into());
    let (e, stub) = refused_with(&w);
    assert!(!e.0.contains("glassbox-lean"), "{}", e.0);
    assert!(stub.seen.borrow().is_empty());
    // the digest form in the id field is refused too
    w.config.image_id = Some(DIGEST.into());
    let (e, stub) = refused_with(&w);
    assert!(!e.0.contains("glassbox-lean"), "{}", e.0);
    assert!(stub.seen.borrow().is_empty());
    // and an id in the digest field
    w.config.image_id = None;
    w.config.image_digest = Some(IMAGE_ID.into());
    let (_, stub) = refused_with(&w);
    assert!(stub.seen.borrow().is_empty());
}

// ---- the argv assertion before any start ----

fn weakened_builder(spec: &LaunchSpec) -> Result<Vec<String>, PolicyRefusal> {
    let mut a = policy::build_argv(spec)?;
    let i = a.iter().position(|x| x == "--network").unwrap();
    a.remove(i);
    a.remove(i);
    Ok(a)
}

/// Weakens only the judge container's argv (drops its read-only flag on the /in mount).
fn weakened_judge_builder(spec: &LaunchSpec) -> Result<Vec<String>, PolicyRefusal> {
    let mut a = policy::build_argv(spec)?;
    if spec.stage == policy::Stage::Judge {
        for x in a.iter_mut() {
            if x.ends_with("dst=/in,readonly") {
                *x = x.trim_end_matches(",readonly").to_string();
            }
        }
    }
    Ok(a)
}

#[test]
fn plant_a_changed_argv_fails_the_assertion_and_nothing_starts() {
    for builder in [
        weakened_builder as fn(&LaunchSpec) -> Result<Vec<String>, PolicyRefusal>,
        weakened_judge_builder,
    ] {
        let w = world();
        let stub = StubRunner::ok(&fixture("smoke").bytes);
        let r = Relay {
            argv_builder: builder,
            ..Relay::new(&w.config, &stub)
        };
        let o = r.call(&request(&w, "smoke"), &CancelToken::new()).unwrap();
        assert_fault(&o, Cause::SpawnFailure);
        assert!(
            stub.seen.borrow().is_empty(),
            "a container was started although an argv was wrong"
        );
        assert!(o.detail.contains("argv"));
    }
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
    assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
}

#[test]
fn the_run_directory_is_removed_with_the_outcome() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes);
    let o = call(&w, &stub, "smoke");
    let run_dir = o.run_dir().to_path_buf();
    assert!(run_dir.exists());
    drop(o);
    assert!(!run_dir.exists());
    assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
}

#[test]
fn the_run_directory_is_private_from_its_first_moment() {
    let w = world();
    let seen = std::rc::Rc::new(RefCell::new(0u32));
    let s2 = seen.clone();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(move |out| {
        handoff_ok(out);
        let run = out.parent().unwrap();
        *s2.borrow_mut() = std::fs::metadata(run).unwrap().permissions().mode() & 0o777;
    });
    let _o = call(&w, &stub, "smoke");
    assert_eq!(*seen.borrow(), 0o700);
}

#[test]
fn a_fault_outcome_also_leaves_nothing_behind() {
    let w = world();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(|out| {
        handoff_ok(out);
        symlink("/etc/hostname", out.join("evil")).unwrap();
    });
    let o = call(&w, &stub, "smoke");
    assert_eq!(o.cause, Some(Cause::ArtefactMissingOrMismatched));
    drop(o);
    assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
}

// ---- the claim is mounted from a private copy, never from the checked path ----

#[test]
fn the_claim_is_mounted_from_a_private_copy_in_the_run_directory_in_both_stages() {
    let w = world();
    type Seen = Option<(std::path::PathBuf, Vec<u8>)>;
    let seen: std::rc::Rc<RefCell<Seen>> = Default::default();
    let s2 = seen.clone();
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(move |out| {
        handoff_ok(out);
        let copy = out.parent().unwrap().join("claim.lean");
        *s2.borrow_mut() = Some((copy.clone(), std::fs::read(&copy).unwrap()));
    });
    let o = call(&w, &stub, "smoke");
    assert_eq!(o.cause, None, "{}", o.detail);
    let (copy, body) = seen.borrow().clone().unwrap();
    assert_eq!(body, std::fs::read(&w.claim).unwrap());
    for argv in stub.seen.borrow().iter() {
        let mounted = mount_src(argv, "/claim/claim.lean").unwrap();
        assert_ne!(mounted, w.claim, "the checked path itself was mounted");
        assert!(mounted.starts_with(o.run_dir()));
        assert_eq!(mounted, copy);
    }
}

#[test]
fn plant_a_claim_swapped_for_a_symlink_or_a_hard_link_after_the_check_is_not_mounted() {
    for kind in ["symlink", "hardlink"] {
        let w = world();
        let secret = w.work.join("host-secret");
        std::fs::write(&secret, "host secret").unwrap();
        let swap = w.work.join("swap");
        match kind {
            "symlink" => symlink(&secret, &swap).unwrap(),
            _ => std::fs::hard_link(&secret, &swap).unwrap(),
        }
        let claim = w.claim.clone();
        let hook = move || std::fs::rename(&swap, &claim).unwrap();
        let stub = StubRunner::ok(&fixture("smoke").bytes);
        let r = Relay {
            claim_check_hook: Some(&hook),
            ..Relay::new(&w.config, &stub)
        };
        let res = r.call(&request(&w, "smoke"), &CancelToken::new());
        assert!(res.is_err(), "{kind}: the swapped claim was accepted");
        assert!(
            stub.seen.borrow().is_empty(),
            "{kind}: a container was started"
        );
        assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
    }
}

#[test]
fn a_cleanup_that_fails_is_reported_in_the_detail() {
    let w = world();
    // a directory the "container" made that the host cannot enter (on Linux this is a container-owned directory)
    let stub = StubRunner::ok(&fixture("smoke").bytes).with_effect(|out| {
        handoff_ok(out);
        let sub = out.join("handoff/sub");
        std::fs::create_dir(&sub).unwrap();
        std::fs::write(sub.join("f"), "x").unwrap();
        std::fs::set_permissions(&sub, std::fs::Permissions::from_mode(0o000)).unwrap();
    });
    let mut o = call(&w, &stub, "smoke");
    // the unexpected directory makes this a handoff fault; its cleanup still has to say what it could not do
    let sub = o.run_dir().join("out/handoff/sub");
    let r = o.close();
    // root can remove anything; everyone else learns of the failure
    if r.is_err() {
        assert!(o.detail.contains("cleanup FAILED"), "{}", o.detail);
        assert!(o.run_dir().exists());
    }
    std::fs::set_permissions(&sub, std::fs::Permissions::from_mode(0o755)).ok();
    drop(o);
    assert_eq!(std::fs::read_dir(&w.config.run_root).unwrap().count(), 0);
}
