//! The `glassbox` binary: `glassbox status <file>` and `glassbox mcp` (the MCP tool `status` over stdio).

use std::sync::Arc;

use glassbox_mcp::cli::{parse_options, root_from, run, USAGE};
use glassbox_mcp::mcp::StatusServer;
use glassbox_mcp::relay::UnwiredRelay;
use glassbox_mcp::reply::{EXIT_FAULT, EXIT_REFUSED, EXIT_USAGE};
use rmcp::ServiceExt;

fn serve(rest: &[String], cwd: &std::path::Path) -> i32 {
    let options = match parse_options(rest, false, false) {
        Ok(o) => o,
        Err(why) => {
            eprintln!("glassbox: {why}\n{USAGE}");
            return EXIT_USAGE;
        }
    };
    let root = match root_from(&options.root, cwd) {
        Ok(r) => r,
        Err(refusal) => {
            eprintln!("glassbox: {refusal}");
            return EXIT_REFUSED;
        }
    };
    let runtime = match tokio::runtime::Builder::new_multi_thread()
        .enable_all()
        .build()
    {
        Ok(r) => r,
        Err(e) => {
            eprintln!("glassbox: cannot start the runtime: {e}");
            return EXIT_FAULT;
        }
    };
    // The relay is U2's (`glassbox-lean-relay`); until it is linked, every call is a fault and never a status.
    let server = StatusServer::new(Arc::new(UnwiredRelay), root);
    let served = runtime.block_on(async {
        let running = server
            .serve(rmcp::transport::stdio())
            .await
            .map_err(|e| e.to_string())?;
        running
            .waiting()
            .await
            .map(|_| ())
            .map_err(|e| e.to_string())
    });
    match served {
        Ok(()) => 0,
        Err(e) => {
            eprintln!("glassbox: the MCP server stopped: {e}");
            EXIT_FAULT
        }
    }
}

fn main() {
    let mut args = Vec::new();
    for arg in std::env::args_os().skip(1) {
        match arg.into_string() {
            Ok(a) => args.push(a),
            Err(_) => {
                eprintln!("glassbox: an argument is not valid UTF-8\n{USAGE}");
                std::process::exit(EXIT_USAGE);
            }
        }
    }
    let cwd = match std::env::current_dir() {
        Ok(d) => d,
        Err(e) => {
            eprintln!("glassbox: no working directory: {e}");
            std::process::exit(EXIT_FAULT);
        }
    };
    let code = match args.split_first() {
        Some((command, rest)) if command == "mcp" => serve(rest, &cwd),
        _ => run(
            &args,
            &UnwiredRelay,
            &cwd,
            &mut std::io::stdout(),
            &mut std::io::stderr(),
        ),
    };
    std::process::exit(code);
}
