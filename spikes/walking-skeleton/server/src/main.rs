//! THROWAWAY SPIKE (S0/WP7-U2): the server's command line. MCP over stdio, newline-delimited JSON-RPC.
//!
//! Flags (all optional): `--repl-program P` and repeated `--repl-arg A` (default: the image's pinned Lean REPL through `lake env`
//! in $GLASSBOX_POOL_CWD or /cache/project), `--worker-program P` and repeated `--worker-arg A` (default: no worker),
//! `--max-uses N` (REPL recycling, default 50), `--repl-timeout-ms N`, `--worker-timeout-ms N`, `--default-header TEXT`.
//! Events go to stderr as `EVENT<TAB>rid<TAB>kind<TAB>detail`.

use glassbox_pool::Config as PoolConfig;
use glassbox_server::events::Events;
use glassbox_server::server::{serve, Config};
use glassbox_server::transport::WorkerConfig;
use std::io;
use std::path::PathBuf;
use std::time::Duration;

fn usage(msg: &str) -> ! {
    eprintln!("glassbox-server: {msg}");
    std::process::exit(2);
}

fn main() {
    let mut repl_program: Option<String> = None;
    let mut repl_args: Vec<String> = Vec::new();
    let mut worker_program: Option<String> = None;
    let mut worker_args: Vec<String> = Vec::new();
    let mut max_uses: u32 = 50;
    let mut repl_timeout = Duration::from_secs(120);
    let mut worker_timeout = Duration::from_secs(120);
    let mut default_header = "import Mathlib.Tactic".to_string();

    let mut it = std::env::args().skip(1);
    while let Some(flag) = it.next() {
        let mut val = |name: &str| it.next().unwrap_or_else(|| usage(&format!("{name} needs a value")));
        match flag.as_str() {
            "--repl-program" => repl_program = Some(val("--repl-program")),
            "--repl-arg" => repl_args.push(val("--repl-arg")),
            "--worker-program" => worker_program = Some(val("--worker-program")),
            "--worker-arg" => worker_args.push(val("--worker-arg")),
            "--max-uses" => max_uses = val("--max-uses").parse().unwrap_or_else(|_| usage("--max-uses is a number")),
            "--repl-timeout-ms" => {
                repl_timeout = Duration::from_millis(val("--repl-timeout-ms").parse().unwrap_or_else(|_| usage("a number")))
            }
            "--worker-timeout-ms" => {
                worker_timeout = Duration::from_millis(val("--worker-timeout-ms").parse().unwrap_or_else(|_| usage("a number")))
            }
            "--default-header" => default_header = val("--default-header"),
            other => usage(&format!("no such flag {other}")),
        }
    }

    let repl = match repl_program {
        Some(program) => PoolConfig {
            program,
            args: repl_args,
            cwd: None,
            max_uses,
            startup_timeout: Duration::from_secs(300),
        },
        None => {
            let cwd = std::env::var("GLASSBOX_POOL_CWD").unwrap_or_else(|_| "/cache/project".into());
            PoolConfig::lean_repl(PathBuf::from(cwd), max_uses)
        }
    };
    let cfg = Config {
        repl,
        worker: worker_program.map(|program| WorkerConfig { program, args: worker_args }),
        repl_timeout,
        worker_timeout,
        default_header,
    };
    let stdin = io::stdin();
    match serve(cfg, Events::new(true), stdin.lock(), Box::new(io::stdout())) {
        Ok(()) => {}
        Err(e) => {
            eprintln!("glassbox-server: {e}");
            std::process::exit(3);
        }
    }
}
