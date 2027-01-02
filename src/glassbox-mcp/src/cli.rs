//! The command line: `glassbox status [--json] [--root DIR] [--] <file>`.
//!
//! Exit codes: the reply's `disposition` maps to 0 (all proved, nothing beneath any claim), 10 (proved with floor items),
//! 11, 12 or 13 (the other dispositions, see [`crate::reply::exit_code`]); 2 is a usage error, 3 a refused path, 4 a fault
//! (an unknown shape, a relay that cannot answer). Every fault is non-zero and prints nothing on stdout.

use std::io::Write;
use std::path::Path;

use crate::core::{status_of, Fault};
use crate::path::Root;
use crate::relay::Relay;
use crate::reply::{exit_code, render, EXIT_FAULT, EXIT_REFUSED, EXIT_USAGE};

/// The usage text.
pub const USAGE: &str =
    "usage: glassbox status [--json] [--root DIR] [--] <file>\n       glassbox mcp [--root DIR]\n";

/// The options both commands share.
pub struct Options {
    pub json: bool,
    pub root: Option<String>,
    pub file: Option<String>,
}

/// Parse `[--json] [--root DIR] [--] [FILE]` (after the command word). Anything else is a usage error.
pub fn parse_options(
    args: &[String],
    allow_file: bool,
    allow_json: bool,
) -> Result<Options, String> {
    let mut options = Options {
        json: false,
        root: None,
        file: None,
    };
    let mut iter = args.iter();
    let mut only_positional = false;
    while let Some(arg) = iter.next() {
        if only_positional || !arg.starts_with('-') {
            if !allow_file || options.file.is_some() {
                return Err(format!("unexpected argument {arg:?}"));
            }
            options.file = Some(arg.clone());
        } else if arg == "--" {
            only_positional = true;
        } else if arg == "--json" && allow_json {
            options.json = true;
        } else if arg == "--root" {
            match iter.next() {
                Some(dir) if options.root.is_none() => options.root = Some(dir.clone()),
                _ => return Err("--root takes one directory".to_string()),
            }
        } else {
            return Err(format!("unknown option {arg:?}"));
        }
    }
    Ok(options)
}

/// The allowed root: `--root` if given, else the working directory.
pub fn root_from(option: &Option<String>, cwd: &Path) -> Result<Root, crate::path::Refusal> {
    match option {
        Some(dir) => Root::new(&cwd.join(dir)),
        None => Root::new(cwd),
    }
}

/// Run the command line. `args` are the arguments after the program name; the return value is the process exit code.
pub fn run(
    args: &[String],
    relay: &dyn Relay,
    cwd: &Path,
    out: &mut dyn Write,
    err: &mut dyn Write,
) -> i32 {
    let usage = |err: &mut dyn Write, why: &str| {
        let _ = writeln!(err, "glassbox: {why}");
        let _ = write!(err, "{USAGE}");
        EXIT_USAGE
    };
    let Some((command, rest)) = args.split_first() else {
        return usage(err, "no command");
    };
    if command != "status" {
        return usage(err, &format!("unknown command {command:?}"));
    }
    let options = match parse_options(rest, true, true) {
        Ok(o) => o,
        Err(why) => return usage(err, &why),
    };
    let Some(file) = options.file else {
        return usage(err, "no file given");
    };
    let root = match root_from(&options.root, cwd) {
        Ok(r) => r,
        Err(refusal) => {
            let _ = writeln!(err, "glassbox: {refusal}");
            return EXIT_REFUSED;
        }
    };
    match status_of(relay, &root, &file) {
        Ok(outcome) => {
            let written = if options.json {
                out.write_all(&outcome.bytes)
            } else {
                out.write_all(render(&outcome.parsed).as_bytes())
            };
            if let Err(e) = written.and_then(|()| out.flush()) {
                let _ = writeln!(err, "glassbox: cannot write the result: {e}");
                return EXIT_FAULT;
            }
            exit_code(&outcome.parsed)
        }
        Err(fault) => {
            let _ = writeln!(err, "glassbox: {fault}");
            match fault {
                Fault::Refused(_) => EXIT_REFUSED,
                Fault::Relay(_) | Fault::Shape(_) => EXIT_FAULT,
            }
        }
    }
}
