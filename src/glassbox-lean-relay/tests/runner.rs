mod common;
use common::Tmp;
use glassbox_lean_relay::runner::*;
use std::time::{Duration, Instant};

fn sh() -> ProcessRunner {
    ProcessRunner {
        program: "sh".into(),
        stop_program: "true".into(),
        max_stdout_bytes: 1024,
    }
}

fn args(script: &str) -> Vec<String> {
    vec!["-c".into(), script.into()]
}

fn alive(pid: i32) -> bool {
    std::process::Command::new("kill")
        .args(["-0", &pid.to_string()])
        .stderr(std::process::Stdio::null())
        .status()
        .unwrap()
        .success()
}

fn wait_dead(pid: i32) -> bool {
    let t = Instant::now();
    while t.elapsed() < Duration::from_secs(5) {
        if !alive(pid) {
            return true;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    false
}

#[test]
fn stdout_and_exit_code_come_back() {
    match sh().run(
        &args("printf hello; exit 3"),
        "glassbox-t",
        Duration::from_secs(10),
        &CancelToken::new(),
    ) {
        RunOutcome::Exited {
            code,
            stdout,
            stdout_truncated,
        } => {
            assert_eq!(code, Some(3));
            assert_eq!(stdout, b"hello");
            assert!(!stdout_truncated);
        }
        other => panic!("{other:?}"),
    }
}

#[test]
fn a_program_that_cannot_start_is_a_spawn_failure() {
    let r = ProcessRunner {
        program: "u2-no-such-program".into(),
        stop_program: "true".into(),
        max_stdout_bytes: 16,
    };
    assert!(matches!(
        r.run(
            &[],
            "glassbox-t",
            Duration::from_secs(1),
            &CancelToken::new()
        ),
        RunOutcome::SpawnFailed(_)
    ));
}

#[test]
fn an_unbounded_loop_hits_the_wall_clock_and_the_whole_group_dies() {
    let t = Tmp::new("runner-timeout");
    let pidfile = t.join("pid");
    // a background grandchild in the same group, then a busy loop in the foreground
    let script = format!(
        "sleep 60 & echo $! > '{}'; while :; do :; done",
        pidfile.display()
    );
    let start = Instant::now();
    let out = sh().run(
        &args(&script),
        "glassbox-t",
        Duration::from_millis(600),
        &CancelToken::new(),
    );
    assert!(
        matches!(out, RunOutcome::TimedOut { stop_error: None }),
        "{out:?}"
    );
    assert!(start.elapsed() < Duration::from_secs(10));
    let pid: i32 = std::fs::read_to_string(&pidfile)
        .unwrap()
        .trim()
        .parse()
        .unwrap();
    assert!(
        wait_dead(pid),
        "the grandchild {pid} outlived the process-group kill"
    );
}

#[test]
fn a_cancel_kills_the_group_and_reads_cancelled() {
    let t = Tmp::new("runner-cancel");
    let pidfile = t.join("pid");
    let script = format!("sleep 60 & echo $! > '{}'; wait", pidfile.display());
    let cancel = CancelToken::new();
    let c2 = cancel.clone();
    let h = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(400));
        c2.cancel();
    });
    let start = Instant::now();
    let out = sh().run(
        &args(&script),
        "glassbox-t",
        Duration::from_secs(30),
        &cancel,
    );
    h.join().unwrap();
    assert!(
        matches!(out, RunOutcome::Cancelled { stop_error: None }),
        "{out:?}"
    );
    assert!(start.elapsed() < Duration::from_secs(10));
    let pid: i32 = std::fs::read_to_string(&pidfile)
        .unwrap()
        .trim()
        .parse()
        .unwrap();
    assert!(wait_dead(pid));
}

#[test]
fn oversize_stdout_is_cut_and_flagged_without_blocking_the_child() {
    let out = sh().run(
        &args("head -c 100000 /dev/zero"),
        "glassbox-t",
        Duration::from_secs(10),
        &CancelToken::new(),
    );
    match out {
        RunOutcome::Exited {
            code,
            stdout,
            stdout_truncated,
        } => {
            assert_eq!(code, Some(0));
            assert!(stdout_truncated);
            assert!(stdout.len() <= 1024);
        }
        other => panic!("{other:?}"),
    }
}

#[test]
fn the_stop_program_gets_the_kill_argv_on_a_timeout() {
    let t = Tmp::new("runner-stop");
    let marker = t.join("stopped");
    let script = t.join("stop.sh");
    std::fs::write(
        &script,
        format!("#!/bin/sh\necho \"$@\" > '{}'\n", marker.display()),
    )
    .unwrap();
    std::fs::set_permissions(&script, std::os::unix::fs::PermissionsExt::from_mode(0o755)).unwrap();
    let r = ProcessRunner {
        program: "sh".into(),
        stop_program: script.display().to_string(),
        max_stdout_bytes: 16,
    };
    let out = r.run(
        &args("sleep 60"),
        "glassbox-t-stop",
        Duration::from_millis(300),
        &CancelToken::new(),
    );
    assert!(matches!(out, RunOutcome::TimedOut { stop_error: None }));
    assert_eq!(
        std::fs::read_to_string(&marker).unwrap().trim(),
        "kill glassbox-t-stop"
    );
}

fn stopper(t: &Tmp, body: &str) -> ProcessRunner {
    let script = t.join("stop.sh");
    std::fs::write(&script, format!("#!/bin/sh\n{body}\n")).unwrap();
    std::fs::set_permissions(&script, std::os::unix::fs::PermissionsExt::from_mode(0o755)).unwrap();
    ProcessRunner {
        program: "sh".into(),
        stop_program: script.display().to_string(),
        max_stdout_bytes: 16,
    }
}

#[test]
fn the_stop_program_is_called_on_a_cancel_too() {
    let t = Tmp::new("runner-stop-cancel");
    let marker = t.join("stopped");
    let r = stopper(&t, &format!("echo \"$@\" > '{}'", marker.display()));
    let cancel = CancelToken::new();
    cancel.cancel();
    let out = r.run(
        &args("sleep 60"),
        "glassbox-t-c",
        Duration::from_secs(30),
        &cancel,
    );
    assert!(matches!(out, RunOutcome::Cancelled { stop_error: None }));
    assert_eq!(
        std::fs::read_to_string(&marker).unwrap().trim(),
        "kill glassbox-t-c"
    );
}

#[test]
fn a_failing_stop_is_reported_on_a_timeout_and_on_a_cancel() {
    let t = Tmp::new("runner-stop-fail");
    let r = stopper(&t, "exit 7");
    let out = r.run(
        &args("sleep 60"),
        "glassbox-t-f",
        Duration::from_millis(200),
        &CancelToken::new(),
    );
    match out {
        RunOutcome::TimedOut {
            stop_error: Some(e),
        } => assert!(e.contains("stop program"), "{e}"),
        other => panic!("{other:?}"),
    }
    let cancel = CancelToken::new();
    cancel.cancel();
    match r.run(
        &args("sleep 60"),
        "glassbox-t-f",
        Duration::from_secs(30),
        &cancel,
    ) {
        RunOutcome::Cancelled {
            stop_error: Some(e),
        } => assert!(e.contains("stop program"), "{e}"),
        other => panic!("{other:?}"),
    }
}

#[test]
fn a_stop_program_that_cannot_start_is_reported() {
    let r = ProcessRunner {
        program: "sh".into(),
        stop_program: "u2-no-such-stop-program".into(),
        max_stdout_bytes: 16,
    };
    match r.run(
        &args("sleep 60"),
        "glassbox-t-n",
        Duration::from_millis(200),
        &CancelToken::new(),
    ) {
        RunOutcome::TimedOut {
            stop_error: Some(e),
        } => assert!(e.contains("could not start"), "{e}"),
        other => panic!("{other:?}"),
    }
}
