//! THROWAWAY SPIKE (S0/WP7-U2): a stand-in worker for the server's tests and steps (the real worker is U5's, in Python). It
//! speaks the transport's frames, one JSON object per line. From the server: `{"type":"request","id":N,"artefact":TEXT}` and
//! `{"type":"cancel","id":N}`. To the server: `{"type":"chunk","id":N,"text":TEXT}`, `{"type":"reply","id":N,"body":TEXT}` and
//! `{"type":"error","id":N,"cause":TEXT}`. Each request is served on its own thread, so one can be answered while another
//! waits. What it does is chosen by a keyword in the artefact text:
//!   CRASH      exit at once            MALFORMED  write a line that is not JSON
//!   WRONGSHAPE write JSON of the wrong shape (no `type`, no `id`) that holds a valid status word
//!   HANG       never reply             LATE       reply after 2 s and ignore a cancel: the planted late reply
//!   SLOW       reply after 3 s unless cancelled (stops silently if cancelled)
//!   DUP        reply, then again 1 s later with the same id (a duplicate for a finished request)
//!   STREAM     three chunks 200 ms apart, then the reply
//!   otherwise  reply at once
//! The reply body is `REFLECTION[marker-7f3a] artefact-bytes=N` (plus the request id for LATE and SLOW), or with `--echo-body`
//! the artefact itself.

use glassbox_server::json::{quote, Json};
use std::collections::HashSet;
use std::io::{self, BufRead, Write};
use std::sync::{Arc, Mutex};
use std::thread::{self, sleep};
use std::time::Duration;

type Out = Arc<Mutex<io::Stdout>>;

fn send(out: &Out, line: &str) {
    let mut o = out.lock().unwrap();
    writeln!(o, "{line}").unwrap();
    o.flush().unwrap();
}

fn reply(id: u64, body: &str) -> String {
    format!("{{\"type\":\"reply\",\"id\":{id},\"body\":{}}}", quote(body))
}

fn serve_one(id: u64, art: String, echo: bool, shape_word: String, out: Out, cancelled: Arc<Mutex<HashSet<u64>>>) {
    let body = if echo { art.clone() } else { format!("REFLECTION[marker-7f3a] artefact-bytes={}", art.len()) };
    if art.contains("FORGE") {
        // a worker writing a line that looks like one of the server's events, on its own stderr
        eprintln!("EVENT\t99\tforged\tby the worker");
    }
    if art.contains("CRASH") {
        std::process::exit(7);
    } else if art.contains("MALFORMED") {
        send(&out, "this is not json {");
    } else if art.contains("WRONGSHAPE") {
        send(&out, &format!("{{\"result\":{{\"status\":{}}}}}", quote(&shape_word)));
    } else if art.contains("HANG") {
        loop {
            sleep(Duration::from_secs(3600));
        }
    } else if art.contains("LATE") {
        sleep(Duration::from_millis(2000));
        send(&out, &reply(id, &format!("{body} LATE-ANSWER-FOR-{id}")));
    } else if art.contains("SLOW") {
        for _ in 0..60 {
            sleep(Duration::from_millis(50));
            if cancelled.lock().unwrap().contains(&id) {
                return;
            }
        }
        send(&out, &reply(id, &format!("{body} OWN-ANSWER-FOR-{id}")));
    } else if art.contains("DUP") {
        send(&out, &reply(id, &body));
        sleep(Duration::from_millis(1000));
        send(&out, &reply(id, "DUP-AGAIN"));
    } else if art.contains("STREAM") {
        for k in 1..=3 {
            send(&out, &format!("{{\"type\":\"chunk\",\"id\":{id},\"text\":\"chunk {k}\"}}"));
            sleep(Duration::from_millis(200));
        }
        send(&out, &reply(id, &body));
    } else {
        send(&out, &reply(id, &body));
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let echo = args.iter().any(|a| a == "--echo-body");
    // the word the WRONGSHAPE reply carries (given by the test, so no status word is written in this file)
    let shape_word = args.iter().position(|a| a == "--shape-word").and_then(|i| args.get(i + 1)).cloned().unwrap_or_default();
    let out: Out = Arc::new(Mutex::new(io::stdout()));
    let cancelled = Arc::new(Mutex::new(HashSet::new()));
    for line in io::stdin().lock().lines() {
        let v = Json::parse(&line.unwrap()).expect("the server sends JSON");
        let id = v.get("id").and_then(Json::as_u64).expect("every frame has an id");
        match v.get("type").and_then(Json::as_str) {
            Some("cancel") => {
                cancelled.lock().unwrap().insert(id);
            }
            Some("request") => {
                let art = v.get("artefact").and_then(Json::as_str).unwrap_or("").to_string();
                let (out, cancelled) = (out.clone(), cancelled.clone());
                let shape_word = shape_word.clone();
                thread::spawn(move || serve_one(id, art, echo, shape_word, out, cancelled));
            }
            _ => {}
        }
    }
}
