//! THROWAWAY SPIKE (S0/WP7-U3): measures the pool on the pinned REPL with the Mathlib header, inside the container.
//! Usage: measure <results.json>. One host, a few runs: a measurement, not a benchmark.

use glassbox_pool::{Cancel, Config, Pool, PoolError};
use std::process::Command;
use std::time::{Duration, Instant};

const HEADER: &str = "import Mathlib.Tactic";
const TRIVIAL: &str = "example : 1 + 1 = 2 := rfl";
const SLEEP: &str = "#eval show IO Unit from do IO.sleep 600000; IO.println \"x\"";

fn cwd() -> String {
    std::env::var("GLASSBOX_POOL_CWD").unwrap_or_else(|_| "/cache/project".into())
}

/// Pids in the process group led by `pgid`, from `ps`.
fn group_pids(pgid: u32) -> Vec<u32> {
    let out = Command::new("ps").args(["-e", "-o", "pid=,pgid=,stat="]).output().expect("ps");
    String::from_utf8_lossy(&out.stdout)
        .lines()
        .filter_map(|l| {
            let mut f = l.split_whitespace();
            let (p, g): (u32, u32) = (f.next()?.parse().ok()?, f.next()?.parse().ok()?);
            // a zombie is not a live process; SIGKILL is asynchronous, so callers that count orphans wait a moment first
            (g == pgid && !f.next()?.starts_with('Z')).then_some(p)
        })
        .collect()
}

fn settled_group(pgid: u32) -> Vec<u32> {
    std::thread::sleep(Duration::from_millis(500));
    group_pids(pgid)
}

/// (RSS kB, PSS kB) summed over the group, from /proc/<pid>/smaps_rollup.
fn rss_pss(pgid: u32) -> (u64, u64) {
    let (mut rss, mut pss) = (0, 0);
    for p in group_pids(pgid) {
        if let Ok(s) = std::fs::read_to_string(format!("/proc/{p}/smaps_rollup")) {
            for l in s.lines() {
                let kb = |l: &str| l.split_whitespace().nth(1).and_then(|v| v.parse::<u64>().ok()).unwrap_or(0);
                if l.starts_with("Rss:") {
                    rss += kb(l);
                } else if l.starts_with("Pss:") {
                    pss += kb(l);
                }
            }
        }
    }
    (rss, pss)
}

fn ms(d: Duration) -> f64 {
    (d.as_secs_f64() * 1000.0 * 10.0).round() / 10.0
}

fn pool() -> Pool {
    Pool::new(Config::lean_repl(cwd(), 1_000_000))
}

fn main() {
    let path = std::env::args().nth(1).expect("usage: measure <results.json>");
    let mut j: Vec<String> = Vec::new();

    // 1. first start in this container (the page cache may or may not hold Mathlib's files: "cold" is the first of this run).
    let mut p = pool();
    let cold = p.prewarm(HEADER).expect("cold start");
    let pid = p.pid(HEADER).unwrap();
    j.push(format!("\"header\": \"{HEADER}\""));
    j.push(format!("\"repl_cold_start_ms\": {}", ms(cold)));

    // 2. a trivial command's latency on the warm REPL.
    let mut lat = Vec::new();
    for _ in 0..30 {
        let t = Instant::now();
        p.call(HEADER, TRIVIAL, Duration::from_secs(60)).expect("trivial");
        lat.push(t.elapsed());
    }
    lat.sort();
    j.push(format!("\"trivial_latency_ms_median\": {}", ms(lat[lat.len() / 2])));
    j.push(format!("\"trivial_latency_ms_min\": {}", ms(lat[0])));
    j.push(format!("\"trivial_latency_ms_max\": {}", ms(*lat.last().unwrap())));

    // 3. memory of one REPL (its process group).
    let (rss, pss) = rss_pss(pid);
    j.push(format!("\"one_repl_rss_kb\": {rss}"));
    j.push(format!("\"one_repl_pss_kb\": {pss}"));

    // 4. timeout kill to respawn (kill to the new REPL ready with its header imported).
    let t = Instant::now();
    let r = p.call(HEADER, SLEEP, Duration::from_millis(500));
    assert!(matches!(r, Err(PoolError::Timeout)));
    let whole = t.elapsed();
    j.push(format!("\"timeout_kill_to_respawn_ms\": {}", ms(p.last_respawn().unwrap())));
    j.push(format!("\"timeout_call_total_ms\": {}", ms(whole)));
    j.push(format!("\"old_group_left_after_timeout\": {}", !settled_group(pid).is_empty()));

    // 5. cancelled call in flight: no orphan by ps.
    let pid2 = p.pid(HEADER).unwrap();
    let cancel = Cancel::new();
    let c2 = cancel.clone();
    let h = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(500));
        c2.cancel();
    });
    let r = p.call_with(HEADER, SLEEP, Duration::from_secs(60), &cancel, &mut |_| {});
    h.join().unwrap();
    assert!(matches!(r, Err(PoolError::Cancelled)));
    j.push(format!("\"cancel_kill_to_respawn_ms\": {}", ms(p.last_respawn().unwrap())));
    j.push(format!("\"orphans_after_cancel\": {}", settled_group(pid2).len()));

    // 6. a warm start: the REPL is gone, the page cache holds the files.
    p.shutdown();
    let warm = p.prewarm(HEADER).expect("warm start");
    j.push(format!("\"repl_warm_start_ms\": {}", ms(warm)));
    p.shutdown();

    // 7. three REPLs on one header (three pools of one REPL each, as the pool keys by header): memory and start times.
    let mut three: Vec<Pool> = (0..3).map(|_| pool()).collect();
    let mut starts = Vec::new();
    for q in three.iter_mut() {
        starts.push(ms(q.prewarm(HEADER).expect("start")));
    }
    let (mut rss3, mut pss3) = (0, 0);
    let mut per = Vec::new();
    for q in three.iter() {
        let (r, s) = rss_pss(q.pid(HEADER).unwrap());
        rss3 += r;
        pss3 += s;
        per.push(format!("{{\"rss_kb\": {r}, \"pss_kb\": {s}}}"));
    }
    j.push(format!("\"three_repls_start_ms\": {starts:?}"));
    j.push(format!("\"three_repls_each\": [{}]", per.join(", ")));
    j.push(format!("\"three_repls_rss_kb_sum\": {rss3}"));
    j.push(format!("\"three_repls_pss_kb_sum\": {pss3}"));
    for q in three.iter_mut() {
        q.shutdown();
    }

    let body = format!("{{\n  {}\n}}\n", j.join(",\n  "));
    std::fs::write(&path, &body).expect("write results");
    print!("{body}");
}
