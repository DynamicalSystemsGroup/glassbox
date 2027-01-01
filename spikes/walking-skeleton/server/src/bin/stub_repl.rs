//! THROWAWAY SPIKE (S0/WP7-U2): a stand-in REPL for the server's tests and steps. It speaks the pinned REPL's framing (a JSON
//! request, then a blank line; a reply of lines, then a blank line) and stands in for the Lean side. It is NOT the Lean-side
//! status emitter (`lean-status/` is not on dev yet): with `--emit LINE` (repeated) it replies with exactly those fixed lines to
//! every command after the header, and the tests put into them values no component has seen.
//!
//! The first command is the import header and gets `{"env": 0}`. After it, by command text:
//!   `crash`        exit at once, no reply
//!   `hang`         never reply
//!   `sleep:MS`     reply `slept MS` after MS milliseconds
//!   `stream:N:MS`  N reply lines, MS milliseconds apart, each flushed when written
//!   anything else  the `--emit` lines, or `REPL-REPLY <command>`

use glassbox_server::json::Json;
use std::io::{self, BufRead, Write};
use std::thread::sleep;
use std::time::Duration;

fn reply(lines: &[String]) {
    let mut o = io::stdout().lock();
    for l in lines {
        writeln!(o, "{l}").unwrap();
    }
    writeln!(o).unwrap();
    o.flush().unwrap();
}

fn main() {
    let mut emit: Vec<String> = Vec::new();
    let mut args = std::env::args().skip(1);
    while let Some(a) = args.next() {
        if a == "--emit" {
            emit.push(args.next().expect("--emit needs a line"));
        }
    }
    let mut first = true;
    let mut buf = String::new();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        if !line.is_empty() {
            buf.push_str(&line);
            continue;
        }
        if buf.is_empty() {
            continue;
        }
        let req = Json::parse(&buf).expect("the pool sends JSON");
        buf.clear();
        let cmd = req.get("cmd").and_then(Json::as_str).unwrap_or("").to_string();
        if first {
            first = false;
            reply(&["{\"env\": 0}".to_string()]);
            continue;
        }
        if cmd == "crash" {
            std::process::exit(1);
        } else if cmd == "hang" {
            loop {
                sleep(Duration::from_secs(3600));
            }
        } else if let Some(ms) = cmd.strip_prefix("sleep:") {
            let ms: u64 = ms.parse().unwrap();
            sleep(Duration::from_millis(ms));
            reply(&[format!("slept {ms}")]);
        } else if let Some(rest) = cmd.strip_prefix("stream:") {
            let mut p = rest.split(':');
            let n: u32 = p.next().unwrap().parse().unwrap();
            let ms: u64 = p.next().unwrap().parse().unwrap();
            for k in 1..=n {
                let mut o = io::stdout().lock();
                writeln!(o, "stream line {k}").unwrap();
                o.flush().unwrap();
                drop(o);
                if k < n {
                    sleep(Duration::from_millis(ms));
                }
            }
            reply(&[]);
        } else if !emit.is_empty() {
            reply(&emit);
        } else {
            reply(&[format!("REPL-REPLY {cmd}")]);
        }
    }
}
