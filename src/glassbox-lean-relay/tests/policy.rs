mod common;
use common::Tmp;
use glassbox_lean_relay::policy::*;
use std::os::unix::fs::symlink;

const EXE: &str = "/opt/glassbox/lean/.lake/build/bin/glassbox-status";
const LEAN_PATH: &str = "/cache/project/.lake/packages/mathlib/.lake/build/lib/lean:/cache/project/.lake/packages/batteries/.lake/build/lib/lean";

struct Env {
    _tmp: Tmp,
    spec: LaunchSpec,
}

fn env() -> Env {
    let tmp = Tmp::new("policy");
    let claim = tmp.join("claim.lean");
    std::fs::write(&claim, "theorem t : True := trivial\n").unwrap();
    let out = tmp.join("out");
    std::fs::create_dir(&out).unwrap();
    let spec = LaunchSpec {
        name: "glassbox-relay-1-1".into(),
        image:
            "glassbox-lean@sha256:0000000000000000000000000000000000000000000000000000000000000000"
                .into(),
        image_kind: ImageKind::Digest,
        claim_file: claim,
        out_dir: out,
        stage: Stage::Elaborate,
        cache_volume: "glassbox-mathlib-cache".into(),
        library_dir: "/opt/glassbox/lean".into(),
        executable: EXE.into(),
        lean_path: LEAN_PATH.into(),
        declaration: "smoke".into(),
        limits: Limits {
            timeout_seconds: 30,
            memory_mib: 512,
            pids: 64,
        },
        cpus: "1".into(),
    };
    Env { _tmp: tmp, spec }
}

fn s(v: &[&str]) -> Vec<String> {
    v.iter().map(|x| x.to_string()).collect()
}

#[test]
fn the_only_command_form_is_exactly_this_list() {
    let e = env();
    let claim = e.spec.claim_file.display().to_string();
    let out = e.spec.out_dir.display().to_string();
    let want = s(&[
        "run",
        "--rm",
        "--pull",
        "never",
        "--name",
        "glassbox-relay-1-1",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--user",
        "65532:65532",
        "--pids-limit",
        "64",
        "--memory",
        "512m",
        "--memory-swap",
        "512m",
        "--cpus",
        "1",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,size=64m",
    ]);
    let mut want = want;
    want.extend(s(&[
        "--mount",
        &format!("type=bind,src={claim},dst=/claim/claim.lean,readonly"),
    ]));
    want.extend(s(&[
        "--mount",
        "type=volume,src=glassbox-mathlib-cache,dst=/cache,readonly",
    ]));
    let mut stage2 = want.clone();
    want.extend(s(&["--mount", &format!("type=bind,src={out},dst=/out")]));
    want.extend(s(&["-e", &format!("LEAN_PATH={LEAN_PATH}")]));
    want.extend(s(&["-e", "GLASSBOX_STATUS_SCRATCH=/out"]));
    want.extend(s(&["--workdir", "/opt/glassbox/lean"]));
    want.push(e.spec.image.clone());
    want.extend(s(&[EXE, "elaborate", "/claim/claim.lean", "smoke"]));
    assert_eq!(build_argv(&e.spec).unwrap(), want);
    assert_eq!(expected_argv(&e.spec), want);

    // the judging container: the same hardening, /in read-only, no writable bind mount, and a different command
    let mut j = e.spec.clone();
    j.stage = Stage::Judge;
    j.name = "glassbox-relay-1-2".into();
    let at = stage2
        .iter()
        .position(|x| x == "glassbox-relay-1-1")
        .unwrap();
    stage2[at] = "glassbox-relay-1-2".into();
    stage2.extend(s(&[
        "--mount",
        &format!("type=bind,src={out},dst=/in,readonly"),
    ]));
    stage2.extend(s(&["-e", &format!("LEAN_PATH={LEAN_PATH}")]));
    stage2.extend(s(&["-e", "GLASSBOX_STATUS_HANDOFF=/in/handoff"]));
    stage2.extend(s(&["-e", "GLASSBOX_STATUS_SCRATCH=/tmp"]));
    stage2.extend(s(&["--workdir", "/opt/glassbox/lean"]));
    stage2.push(e.spec.image.clone());
    // the claim path is the SECOND argument of judge: the mounted claim, read as data
    stage2.extend(s(&[EXE, "judge", "smoke", "/claim/claim.lean"]));
    assert_eq!(build_argv(&j).unwrap(), stage2);
    assert_eq!(expected_argv(&j), stage2);
}

#[test]
fn the_judging_container_has_no_writable_mount_at_all() {
    let mut e = env();
    e.spec.stage = Stage::Judge;
    let a = build_argv(&e.spec).unwrap();
    let mounts: Vec<&String> = a
        .windows(2)
        .filter(|w| w[0] == "--mount")
        .map(|w| &w[1])
        .collect();
    assert_eq!(mounts.len(), 3);
    assert!(
        mounts.iter().all(|m| m.ends_with(",readonly")),
        "{mounts:?}"
    );
    assert!(!a.iter().any(|x| x.ends_with("dst=/out")));
}

#[test]
fn the_executable_and_lean_path_are_checked() {
    for (exe, lp) in [
        ("relative/bin", LEAN_PATH),
        ("/opt/x y/bin", LEAN_PATH),
        ("/opt/../bin", LEAN_PATH),
        (EXE, ""),
        (EXE, "relative/lib"),
        (EXE, "/a/lib,/b/lib"),
        (EXE, "/a/lib /b/lib"),
        (EXE, "/a/../lib"),
    ] {
        let mut e = env();
        e.spec.executable = exe.into();
        e.spec.lean_path = lp.into();
        assert!(refused(&e), "accepted {exe:?} {lp:?}");
    }
    // `*` is an ordinary declaration word to the policy
    let mut e = env();
    e.spec.declaration = "*".into();
    assert!(build_argv(&e.spec).is_ok());
}

#[test]
fn limits_come_from_the_request() {
    let mut e = env();
    e.spec.limits = Limits {
        timeout_seconds: 5,
        memory_mib: 128,
        pids: 7,
    };
    let a = build_argv(&e.spec).unwrap();
    let at = |flag: &str| a[a.iter().position(|x| x == flag).unwrap() + 1].clone();
    assert_eq!(at("--pids-limit"), "7");
    assert_eq!(at("--memory"), "128m");
    assert_eq!(at("--memory-swap"), "128m");
}

#[test]
fn exactly_one_writable_mount_and_nothing_dangerous() {
    let e = env();
    let a = build_argv(&e.spec).unwrap();
    let mounts: Vec<&String> = a
        .iter()
        .enumerate()
        .filter(|(i, _)| *i > 0 && a[i - 1] == "--mount")
        .map(|(_, m)| m)
        .collect();
    assert_eq!(mounts.len(), 3);
    let writable: Vec<_> = mounts
        .iter()
        .filter(|m| !m.ends_with(",readonly"))
        .collect();
    assert_eq!(writable.len(), 1);
    assert!(writable[0].ends_with("dst=/out"));
    for bad in [
        "--privileged",
        "-v",
        "--volume",
        "--device",
        "--pid",
        "--ipc",
        "--userns",
        "--cap-add",
        "--net",
        "--network=host",
        "-u",
        "--user=0",
    ] {
        assert!(!a.iter().any(|x| x == bad), "{bad}");
    }
    assert!(!a.iter().any(|x| x.contains("docker.sock")));
    // no mount target is a home directory and no environment is passed
    for m in &mounts {
        let dst = m.split(',').find_map(|p| p.strip_prefix("dst=")).unwrap();
        assert!(
            ["/claim/claim.lean", "/cache", "/out"].contains(&dst),
            "{dst}"
        );
    }
    // the one environment variable is LEAN_PATH
    assert!(!a.iter().any(|x| x == "--env" || x == "--env-file"));
    let envs: Vec<&String> = a
        .windows(2)
        .filter(|w| w[0] == "-e")
        .map(|w| &w[1])
        .collect();
    assert_eq!(envs.len(), 2);
    assert!(envs[0].starts_with("LEAN_PATH=/cache/"));
    assert_eq!(envs[1], "GLASSBOX_STATUS_SCRATCH=/out");
    assert!(a.windows(2).any(|w| w == ["--network", "none"]));
    assert!(a.contains(&"--read-only".to_string()));
    assert!(a
        .windows(2)
        .any(|w| w == ["--security-opt", "no-new-privileges"]));
    assert!(a.windows(2).any(|w| w == ["--user", "65532:65532"]));
}

fn refused(e: &Env) -> bool {
    build_argv(&e.spec).is_err()
}

#[test]
fn refusals() {
    // a declaration or name that would read as a flag, a path that would add mount options, a weak limit
    let mut e = env();
    e.spec.declaration = "-x".into();
    assert!(refused(&e), "leading dash declaration");
    let mut e = env();
    e.spec.declaration = "a b".into();
    assert!(refused(&e), "space in declaration");
    let mut e = env();
    e.spec.name = "relay-1".into();
    assert!(refused(&e), "name without the glassbox- prefix");
    let mut e = env();
    e.spec.image = "img --privileged".into();
    assert!(refused(&e), "image with a space");
    let mut e = env();
    e.spec.cache_volume = "/var/run/docker.sock".into();
    assert!(refused(&e), "a path as the cache volume");
    let mut e = env();
    e.spec.cache_volume = "other-volume".into();
    assert!(refused(&e), "a volume that is not glassbox-");
    let mut e = env();
    e.spec.limits.pids = 0;
    assert!(refused(&e), "zero pids");
    let mut e = env();
    e.spec.limits.memory_mib = 0;
    assert!(refused(&e), "zero memory");
    let mut e = env();
    e.spec.limits.timeout_seconds = 0;
    assert!(refused(&e), "zero timeout");
    let mut e = env();
    e.spec.cpus = "1 --privileged".into();
    assert!(refused(&e), "cpus outside the decimal form");
    let mut e = env();
    e.spec.library_dir = "relative/dir".into();
    assert!(refused(&e), "relative library dir");
}

fn hex64() -> String {
    "0123456789abcdef".repeat(4)
}

#[test]
fn a_local_image_id_is_accepted_only_as_a_full_lowercase_sha256_id() {
    let mut e = env();
    e.spec.image_kind = ImageKind::Id;
    e.spec.image = format!("sha256:{}", hex64());
    assert!(build_argv(&e.spec).is_ok());
    for bad in [
        "glassbox-lean:v4.37.0".to_string(),
        "alpine".to_string(),
        format!("sha256:{}", &hex64()[..12]),
        format!("sha256:{}", hex64().to_uppercase()),
        format!("sha256:{}0", hex64()),
        format!("sha256:{}", &hex64()[..63]),
        hex64(),
        format!("name@sha256:{}", hex64()),
        format!("sha256:{} --privileged", hex64()),
        format!("sha256:{} ", hex64()),
        format!("sha256:{}\n", hex64()),
        format!(" sha256:{}", hex64()),
        format!("sha512:{}", hex64()),
        String::new(),
    ] {
        e.spec.image = bad.clone();
        assert!(build_argv(&e.spec).is_err(), "image id accepted {bad:?}");
    }
}

#[test]
fn the_two_image_forms_are_not_interchangeable() {
    let mut e = env();
    // an id in the digest form
    e.spec.image_kind = ImageKind::Digest;
    e.spec.image = format!("sha256:{}", hex64());
    assert!(build_argv(&e.spec).is_err());
    // a digest in the id form
    e.spec.image_kind = ImageKind::Id;
    e.spec.image = format!("glassbox-lean@sha256:{}", hex64());
    assert!(build_argv(&e.spec).is_err());
    // a trailing newline or space on a digest
    e.spec.image_kind = ImageKind::Digest;
    for bad in [
        format!("glassbox-lean@sha256:{}\n", hex64()),
        format!("glassbox-lean@sha256:{} ", hex64()),
    ] {
        e.spec.image = bad.clone();
        assert!(build_argv(&e.spec).is_err(), "{bad:?}");
    }
}

#[test]
fn both_stages_carry_the_chosen_reference_verbatim_and_the_tripwire_covers_it() {
    for (kind, image) in [
        (
            ImageKind::Digest,
            format!("glassbox-lean@sha256:{}", hex64()),
        ),
        (ImageKind::Id, format!("sha256:{}", hex64())),
    ] {
        for stage in [Stage::Elaborate, Stage::Judge] {
            let mut e = env();
            e.spec.image_kind = kind;
            e.spec.image = image.clone();
            e.spec.stage = stage;
            let a = build_argv(&e.spec).unwrap();
            let i = a.iter().position(|x| x == "/opt/glassbox/lean").unwrap() + 1;
            assert_eq!(
                a[i], image,
                "the reference is the element after --workdir's value"
            );
            assert_eq!(a.iter().filter(|x| **x == image).count(), 1);
            assert!(assert_exact(&a, &expected_argv(&e.spec)).is_ok());
            // a changed reference fails the assertion
            let mut other = a.clone();
            other[i] = format!("sha256:{}", "f".repeat(64));
            assert!(assert_exact(&other, &expected_argv(&e.spec)).is_err() || image == other[i]);
        }
    }
}

#[test]
fn the_image_must_be_pinned_by_a_full_sha256_digest() {
    let hex64 = "0123456789abcdef".repeat(4);
    let mut e = env();
    for bad in [
        "glassbox-lean:latest",
        "alpine",
        "evil.example.com/x/y:1",
        "glassbox-lean@sha256:abc",
        "glassbox-lean@sha256:",
        "@sha256:0000000000000000000000000000000000000000000000000000000000000000",
        "glassbox-lean@sha512:0000000000000000000000000000000000000000000000000000000000000000",
        "glassbox-lean@sha256:0000000000000000000000000000000000000000000000000000000000000000x",
        "glassbox-lean@sha256:000000000000000000000000000000000000000000000000000000000000000",
        "glassbox-lean@sha256:00000000000000000000000000000000000000000000000000000000000000000",
        "glassbox-lean@sha256:ABCDEF0000000000000000000000000000000000000000000000000000000000",
        "glassbox-lean:1@sha256:gggggggggggggggggggggggggggggggggggggggggggggggggggggggggggggggg",
        "glassbox-lean@sha256:0000000000000000000000000000000000000000000000000000000000000000 --privileged",
    ] {
        e.spec.image = bad.to_string();
        assert!(build_argv(&e.spec).is_err(), "accepted {bad:?}");
    }
    for good in [
        format!("glassbox-lean@sha256:{hex64}"),
        format!("registry.example.org:5000/glassbox/lean:1.2@sha256:{hex64}"),
    ] {
        e.spec.image = good.clone();
        assert!(build_argv(&e.spec).is_ok(), "refused {good:?}");
    }
}

#[test]
fn path_refusals() {
    // a comma adds a mount option
    let mut e = env();
    let evil = e._tmp.join("a,dst=etc");
    std::fs::write(&evil, "x").unwrap();
    e.spec.claim_file = evil;
    assert!(refused(&e), "comma in the claim path");

    // a symlink as the claim, and a symlink on the path
    let mut e = env();
    let link = e._tmp.join("link.lean");
    symlink(&e.spec.claim_file, &link).unwrap();
    e.spec.claim_file = link;
    assert!(refused(&e), "symlink claim");
    let mut e = env();
    let real = e._tmp.join("dir");
    std::fs::create_dir(&real).unwrap();
    std::fs::write(real.join("c.lean"), "x").unwrap();
    symlink(&real, e._tmp.join("dirlink")).unwrap();
    e.spec.claim_file = e._tmp.join("dirlink").join("c.lean");
    assert!(refused(&e), "symlink on the claim path");

    // a directory, a fifo, a missing file, a relative path
    let mut e = env();
    e.spec.claim_file = e._tmp.join("out");
    assert!(refused(&e), "a directory as the claim");
    let mut e = env();
    let fifo = e._tmp.join("fifo.lean");
    assert!(std::process::Command::new("mkfifo")
        .arg(&fifo)
        .status()
        .unwrap()
        .success());
    e.spec.claim_file = fifo;
    assert!(refused(&e), "a fifo as the claim");
    let mut e = env();
    e.spec.claim_file = e._tmp.join("missing.lean");
    assert!(refused(&e), "a missing claim");
    let mut e = env();
    e.spec.claim_file = "claim.lean".into();
    assert!(refused(&e), "a relative claim path");

    // the output: a symlink, a file, the claim's own directory inside it, the claim inside the output
    let mut e = env();
    let l = e._tmp.join("outlink");
    symlink(&e.spec.out_dir, &l).unwrap();
    e.spec.out_dir = l;
    assert!(refused(&e), "symlink output");
    let mut e = env();
    e.spec.out_dir = e.spec.claim_file.clone();
    assert!(refused(&e), "a file as the output");
    let mut e = env();
    let inside = e.spec.out_dir.join("claim.lean");
    std::fs::write(&inside, "x").unwrap();
    e.spec.claim_file = inside;
    assert!(refused(&e), "the claim inside the writable output");
    let mut e = env();
    e.spec.out_dir = e._tmp.0.clone();
    assert!(refused(&e), "an output that holds the claim");
}

#[test]
fn a_hard_linked_claim_is_refused() {
    let mut e = env();
    let other = e._tmp.join("other.lean");
    std::fs::hard_link(&e.spec.claim_file, &other).unwrap();
    assert!(refused(&e));
    e.spec.claim_file = other;
    assert!(refused(&e));
}

// The plant: a changed argv fails the assertion (brief item 1).
#[test]
fn a_changed_argv_fails_the_assertion() {
    let e = env();
    let good = build_argv(&e.spec).unwrap();
    assert!(assert_exact(&good, &expected_argv(&e.spec)).is_ok());
    // dropping any one element, replacing any one, adding one at the end or the front: each fails
    for i in 0..good.len() {
        let mut dropped = good.clone();
        dropped.remove(i);
        assert!(assert_exact(&dropped, &good).is_err(), "drop {i}");
        let mut changed = good.clone();
        changed[i].push('x');
        assert!(assert_exact(&changed, &good).is_err(), "change {i}");
    }
    let mut more = good.clone();
    more.push("--privileged".into());
    assert!(assert_exact(&more, &good).is_err());
    let mut front = good.clone();
    front.insert(1, "--privileged".into());
    assert!(assert_exact(&front, &good).is_err());
    // the specific weakening plants
    for (flag, val) in [
        ("--network", "none"),
        ("--user", "65532:65532"),
        ("--security-opt", "no-new-privileges"),
    ] {
        let i = good.iter().position(|x| x == flag).unwrap();
        let mut weak = good.clone();
        weak.remove(i);
        if !val.is_empty() {
            weak.remove(i);
        }
        let err = assert_exact(&weak, &good).unwrap_err();
        assert!(err.index.is_some());
    }
}

#[test]
fn kill_argv_is_the_only_stop_form() {
    assert_eq!(
        kill_argv("glassbox-relay-1-1").unwrap(),
        s(&["kill", "glassbox-relay-1-1"])
    );
    assert!(kill_argv("evil; rm").is_err());
    assert!(kill_argv("-a").is_err());
}
