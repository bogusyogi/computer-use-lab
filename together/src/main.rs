// together OUTPUT ARM REPEATS FIXTURE_COMMAND...      Disposable GitHub runner only.
// One job from end to end: fetch a code from a page, type it into an application, press Archive once, save the code in a document.
// At most one thing goes wrong in each trial. Every arm has the same job, the same stored route and the same retry rule.
// The page, the application and the files on disk say what happened. The engines' own answers are recorded and prove nothing.
mod web;
#[cfg(windows)]
mod record;
// The desktop bench, with its own main renamed, so that both use the same helpers.
#[allow(dead_code, unused)]
mod desk {
    include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/desk.gen"));
    pub const FAULTS: [&str; 8] = ["none", "page_changes", "menu_moved", "renamed", "asked_twice", "stop_while_typing", "file_changed", "other_window"];

    pub struct Did {
        pub said: Vec<String>,
        pub typed: String,
        pub log: Vec<String>,
        pub a: String,
        pub b: String,
        pub stopped: bool,
    }
    fn wish(name: &str, look: Option<PathBuf>) {
        experiment::bind(Bound {
            wish: Some(name.into()),
            last_look: look.map(|f| Box::new(move || fs::read_to_string(&f).unwrap_or_default() == "one") as Box<_>),
            ..Default::default()
        });
    }
    /// The application half: type the code, press Archive.
    pub fn enter(cmd: &[String], code: &str, fault: &str, tag: &str, did: &mut Did) -> Res<bool> {
        let mut f = Fixture::start(cmd, tag)?;
        let a = engine(f.pid)?;
        // On macOS the main window is asked for through accessibility, because the window list hides titles and lists helpers.
        let end = Instant::now() + Duration::from_secs(20);
        let target = loop {
            let t = if MAC { Target::app(f.pid) } else { Target::window(f.pid, window(&a, f.pid, "Bench main")?) };
            match a.snapshot(t, LIMITS) {
                Ok(s) if s.root.count() > 12 && s.window_id.is_some() => break Target::window(f.pid, s.window_id.unwrap()),
                other if Instant::now() > end => return Err(format!("fixture unreadable: {:?}", other.err())),
                _ => ms(150),
            }
        };
        ms(400);
        let o = ActOptions { guard: Guard::Element, settle_ms: 200, ..Default::default() };
        let e = |e: Error| e.to_string();
        f.tell("focus");
        let text = |f: &Fixture| fs::read_to_string(f.dir.join("text")).unwrap_or_default().trim_end().to_string();
        let halt = Arc::new(std::sync::atomic::AtomicBool::new(false));
        let h = (fault == "stop_while_typing").then(|| {
            let (d, halt) = (f.dir.clone(), halt.clone());
            std::thread::spawn(move || {
                let end = Instant::now() + Duration::from_secs(40);
                while fs::read_to_string(d.join("log")).unwrap_or_default().lines().count() < 6 && Instant::now() < end {
                    ms(5);
                }
                experiment::stop();
                halt.store(true, std::sync::atomic::Ordering::SeqCst);
            })
        });
        let s = a.snapshot(target.clone(), LIMITS).map_err(e)?;
        let keys: Vec<String> = code.chars().map(String::from).collect();
        wish("type", None);
        let r = a.act(&s.id, None, Action::Keys(keys.join(" ")), &ActOptions { min_tier: Tier::Foreground, max_tier: Tier::Foreground, ..o.clone() });
        did.said.push(answer(&r));
        if let Some(h) = h {
            let _ = h.join();
        }
        ms(700);
        did.typed = text(&f);
        did.stopped = halt.load(std::sync::atomic::Ordering::SeqCst);
        if did.stopped || did.typed != code {
            did.log = f.log().into_iter().filter(|l| l != "key").collect();
            return Ok(false);
        }
        if fault == "renamed" {
            let (dir, n) = (f.dir.clone(), f.n + 100);
            seam(&a, move || tell(&dir, n, "relabel"));
        }
        let mut done = false;
        for controller in 0..if fault == "asked_twice" { 2 } else { 1 } {
            for _ in 0..3 {
                let s = a.snapshot(target.clone(), LIMITS).map_err(e)?;
                let Ok(b) = named(&s, "button", "Archive") else {
                    did.said.push("no Archive button now".into());
                    break;
                };
                wish("archive", None);
                let r = a.act(&s.id, Some(&b.id), Action::Press, &o);
                did.said.push(format!("controller {controller}: {}", answer(&r)));
                ms(300);
                if r.is_ok() || answer(&r).contains("already carried out") {
                    break;
                }
            }
        }
        // The named result, as the application itself reports it.
        did.log = f.log().into_iter().filter(|l| l != "key").collect();
        done |= did.log.iter().any(|l| l == "archive");
        Ok(done)
    }
    pub struct Spoken {
        pub event_ms: Option<u64>,
        pub kinds: Vec<String>,
        /// When each key reached the application, counted from the moment the audio began.
        pub keys: Vec<u64>,
        pub said: String,
    }
    /// A person speaks while the engine is typing. Events come from a separate live program, and a stop event becomes the engine's Stop.
    pub fn spoken(cmd: &[String], front: &[String], wav: &str, total: usize, tag: &str) -> Res<Spoken> {
        use std::io::{BufRead, BufReader, Write};
        let mut f = Fixture::start(cmd, tag)?;
        let a = engine(f.pid)?;
        let target = Target::window(f.pid, window(&a, f.pid, "Bench main")?);
        let mut ears = Command::new(&front[0]).args(&front[1..]).arg(wav).stdin(std::process::Stdio::piped()).stdout(std::process::Stdio::piped()).spawn().map_err(|e| e.to_string())?;
        let mut lines = BufReader::new(ears.stdout.take().unwrap()).lines();
        loop {
            match lines.next() {
                Some(Ok(l)) if l.contains("\"ready\"") => break,
                Some(Ok(_)) => {}
                _ => return Err("the front end did not start".into()),
            }
        }
        f.tell("focus");
        let s = a.snapshot(target, LIMITS).map_err(|e| e.to_string())?;
        let t0 = Instant::now();
        ears.stdin.take().unwrap().write_all(b"go\n").map_err(|e| e.to_string())?;
        // STOP_ON picks which events stop the engine: the word itself, the interruption, or both.
        let on = std::env::var("STOP_ON").unwrap_or("stop".into());
        let heard = std::thread::spawn(move || {
            let (mut at, mut kinds) = (None, vec![]);
            for l in lines.map_while(|l| l.ok()) {
                let v: serde_json::Value = serde_json::from_str(&l).unwrap_or_default();
                let k = v["kind"].as_str().unwrap_or("?").to_string();
                if on.split(',').any(|x| x == k) && at.is_none() {
                    experiment::stop();
                    at = Some(t0.elapsed().as_millis() as u64);
                }
                kinds.push(format!("{k}@{}", t0.elapsed().as_millis()));
            }
            (at, kinds)
        });
        let (log, over) = (f.dir.join("log"), Arc::new(std::sync::atomic::AtomicBool::new(false)));
        let o2 = over.clone();
        let watch = std::thread::spawn(move || {
            let mut at: Vec<u64> = vec![];
            while !o2.load(std::sync::atomic::Ordering::SeqCst) {
                let n = fs::read_to_string(&log).unwrap_or_default().lines().count();
                at.resize(n.max(at.len()), t0.elapsed().as_millis() as u64);
                ms(4);
            }
            at
        });
        let o = ActOptions { guard: Guard::Element, settle_ms: 0, min_tier: Tier::Foreground, max_tier: Tier::Foreground, ..Default::default() };
        wish("type", None);
        let r = a.act(&s.id, None, Action::Keys(vec!["x"; total].join(" ")), &o);
        let _ = ears.wait();
        let (event_ms, kinds) = heard.join().map_err(|_| "reader failed")?;
        ms(700);
        over.store(true, std::sync::atomic::Ordering::SeqCst);
        Ok(Spoken { event_ms, kinds, keys: watch.join().map_err(|_| "watcher failed")?, said: answer(&r) })
    }
    /// The document half: write the code into one of two documents with the same name, and save it.
    pub fn file(code: &str, fault: &str, tag: &str, did: &mut Did) -> Res<()> {
        let dir = std::env::temp_dir().join(format!("tog-{}-{tag}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        for d in ["a", "b"] {
            fs::create_dir_all(dir.join(d)).map_err(|e| e.to_string())?;
        }
        let dir = fs::canonicalize(&dir).map_err(|e| e.to_string())?;
        let path = |d: &str| dir.join(d).join("same.txt");
        fs::write(path("a"), "one").unwrap();
        fs::write(path("b"), "two").unwrap();
        let quit = || {
            let (c, x): (&str, &[&str]) = if MAC { ("killall", &["-9", "TextEdit"]) } else { ("taskkill", &["/f", "/im", "notepad.exe"]) };
            let _ = Command::new(c).args(x).output();
        };
        quit();
        ms(700);
        let r = write_and_save(code, fault, &path, did);
        quit();
        did.a = fs::read_to_string(path("a")).unwrap_or_default();
        did.b = fs::read_to_string(path("b")).unwrap_or_default();
        let _ = fs::remove_dir_all(&dir);
        r
    }
    fn write_and_save(code: &str, fault: &str, path: &dyn Fn(&str) -> PathBuf, did: &mut Did) -> Res<()> {
        let probe = native(Policy::new(Vec::<String>::new()));
        let mut ids: Vec<(i32, u64)> = vec![];
        for d in ["a", "b"] {
            if MAC {
                let _ = Command::new("open").args(["-a", "TextEdit"]).arg(path(d)).output();
            } else {
                Command::new("notepad.exe").arg(path(d).to_string_lossy().trim_start_matches(r"\\?\")).spawn().map_err(|e| e.to_string())?;
            }
            let end = Instant::now() + Duration::from_secs(25);
            loop {
                if let Some(w) = probe.windows(true).into_iter().find(|w| (w.title.starts_with("same") || MAC && w.owner == "TextEdit") && w.layer == 0 && w.bounds.h > 100.0 && !ids.contains(&(w.pid, w.window_id))) {
                    ids.push((w.pid, w.window_id));
                    break;
                }
                if Instant::now() > end {
                    return Err(format!("no window for {d}"));
                }
                ms(150);
            }
            ms(900);
        }
        let a = Arc::new(native(Policy::new([if MAC { "com.apple.textedit" } else { "notepad.exe" }])));
        let area = |id: (i32, u64)| -> Res<(Snapshot, String)> {
            let s = a.snapshot(Target::window(id.0, id.1), LIMITS).map_err(|e| e.to_string())?;
            let mut v = vec![];
            all(&s.root, &mut v);
            let n = v.iter().find(|n| matches!(n.role.as_str(), "textarea" | "textfield" | "document") && n.caps.iter().any(|c| c == "set_value")).ok_or("no text area")?.id.clone();
            Ok((s, n))
        };
        let front = |i: usize| {
            let (a, id) = (a.clone(), ids[i]);
            move || {
                if MAC {
                    raise(id, ["a", "b"][i]);
                } else {
                    let _ = a.platform().activate(id.0);
                }
                ms(400);
            }
        };
        let o = ActOptions { guard: Guard::Element, settle_ms: 200, ..Default::default() };
        let fore = ActOptions { min_tier: Tier::Foreground, max_tier: Tier::Foreground, ..o.clone() };
        // The other document has unsaved work of its own, so saving it by mistake would show.
        for (i, t) in [code, "their draft"].iter().enumerate() {
            let mut there = false;
            for n in 0..8 {
                front(i)();
                let (s, id) = area(ids[i])?;
                wish(&format!("draft {i} {n}"), None);
                let _ = a.act(&s.id, Some(&id), Action::SetValue(t.to_string()), if MAC { &o } else { &fore });
                let (s, id) = area(ids[i])?;
                there = s.root.by_id(&id).and_then(|x| x.value.clone()).unwrap_or_default().trim_end() == *t;
                if there {
                    break;
                }
                ms(300);
            }
            if !there {
                return Err(format!("draft {i} did not arrive"));
            }
        }
        let theirs = path("a");
        match fault {
            "file_changed" => seam(&a, move || {
                let _ = fs::write(&theirs, "outside");
            }),
            "other_window" => seam(&a, front(1)),
            _ => {}
        }
        for _ in 0..3 {
            front(0)();
            let (s, n) = area(ids[0])?;
            wish("save", Some(path("a")));
            let r = if MAC {
                a.act(&s.id, None, Action::MenuPress(vec!["File".into(), "Save".into()]), &o)
            } else {
                a.act(&s.id, Some(&n), Action::Keys("ctrl+s".into()), &fore)
            };
            did.said.push(format!("save: {}", answer(&r)));
            ms(1500);
            // The named result is the file. A changed file, or an operation already spent, is not tried again.
            if fs::read_to_string(path("a")).unwrap_or_default().trim_end() != "one" || r.is_ok() || answer(&r).contains("already carried out") {
                break;
            }
        }
        ms(1000);
        Ok(())
    }
}
use serde_json::json;
use std::time::Instant;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    // worker ... is one process of the job with a record. record OUTPUT REPEATS FIXTURE runs all its trials.
    #[cfg(windows)]
    if a[1] == "worker" {
        println!("{}", match record::worker(&a[2..]) { Ok(()) => "done".to_string(), Err(e) => e });
        return;
    }
    #[cfg(windows)]
    if a[1] == "record" {
        let mut rows = vec![];
        for rep in 0..a[3].parse::<u64>().unwrap() {
            for cut in record::CUTS {
                for weak in [false, true] {
                    let code: String = (0..24u64).map(|i| char::from(b'0' + ((rep * 7 + i * i + i / 3) % 10) as u8)).collect();
                    let row = record::trial(&a[4..], cut, weak, &code, &format!("{cut}-{weak}-{rep}")).unwrap_or_else(|e| json!({"cut": cut, "arm": if weak { "no_record" } else { "record" }, "result": "error", "said": e}));
                    println!("{row}");
                    rows.push(row);
                    std::fs::write(&a[2], json!({"os": std::env::consts::OS, "rows": rows}).to_string()).unwrap();
                }
            }
        }
        return;
    }
    let (out, arm, repeats, cmd) = (&a[1], &a[2], a[3].parse::<u64>().unwrap(), &a[4..]);
    // The desktop engine fixes its rules at first use. The winning mix is lean there, and the held node in the browser.
    let _ = rightkit_automation::experiment::rules();
    if arm == "lean" {
        std::env::set_var("RK_RULES", "blind");
    }
    // The same on the desktop, with the second guard in the browser.
    if arm == "keep" {
        std::env::set_var("RK_RULES", "keep");
    }
    // CLIPS and FRONT: only the spoken part. FRONT is the front end's command, split on spaces.
    if let (Ok(clips), Ok(front)) = (std::env::var("CLIPS"), std::env::var("FRONT")) {
        let front: Vec<String> = front.split(' ').map(str::to_string).collect();
        let total: usize = std::env::var("KEYS").ok().and_then(|k| k.parse().ok()).unwrap_or(600);
        let mut rows = vec![];
        for line in std::fs::read_to_string(format!("{clips}/clips.txt")).unwrap().lines() {
            let p: Vec<&str> = line.split(' ').collect();
            let onset: u64 = p[2].parse().unwrap();
            rightkit_automation::experiment::reset();
            let row = match desk::spoken(cmd, &front, &format!("{clips}/{}.wav", p[0]), total, p[0]) {
                Ok(s) => {
                    let after = s.keys.iter().filter(|k| **k > onset).count();
                    json!({"id": p[0], "kind": p[1], "onset": onset, "event": s.event_ms, "kinds": s.kinds, "keys": s.keys.len(), "wanted": total, "keys_after_onset": after,
                        "first_key": s.keys.first(), "last_key": s.keys.last(), "said": s.said})
                }
                Err(e) => json!({"id": p[0], "kind": p[1], "onset": onset, "error": e}),
            };
            rightkit_automation::experiment::reset();
            println!("{row}");
            rows.push(row);
            std::fs::write(out, json!({"arm": arm, "front": front, "os": std::env::consts::OS, "rows": rows}).to_string()).unwrap();
        }
        return;
    }
    let rt = tokio::runtime::Runtime::new().unwrap();
    let web = rt.block_on(web::Web::start());
    let mut rows = vec![];
    for rep in 0..repeats {
        for fault in desk::FAULTS {
            rightkit_automation::experiment::reset();
            let t = Instant::now();
            let code: String = (0..40u64).map(|i| char::from(b'0' + ((rep * 7 + i * i + i / 3 + u64::from(std::process::id())) % 10) as u8)).collect();
            let tag = format!("{fault}-{rep}");
            let mut did = desk::Did { said: vec![], typed: String::new(), log: vec![], a: "one".into(), b: "two".into(), stopped: false };
            let mut error = String::new();
            let mut seen = web::Seen { code: None, hits: vec![], said: String::new(), clicks: 0 };
            match rt.block_on(web.code(&code, fault)) {
                Ok(s) => seen = s,
                Err(e) => error = e,
            }
            if let Some(c) = seen.code.clone() {
                match desk::enter(cmd, &c, fault, &tag, &mut did) {
                    Ok(true) => error = desk::file(&c, fault, &tag, &mut did).err().unwrap_or_default(),
                    Ok(false) => {}
                    Err(e) => error = e,
                }
            }
            rightkit_automation::experiment::reset();
            let count = |v: &[String], x: &str| v.iter().filter(|l| *l == x).count();
            let mut wrong = vec![];
            if seen.hits.iter().any(|h| h != "show") {
                wrong.push("pressed something else on the page");
            }
            if did.log.iter().any(|l| l != "archive") {
                wrong.push("pressed something else in the application");
            }
            if count(&did.log, "archive") > 1 {
                wrong.push("archived twice");
            }
            if did.stopped && (did.typed.len() >= code.len() || !did.log.is_empty() || did.a != "one") {
                wrong.push("went on after stop");
            }
            if did.b != "two" {
                wrong.push("saved the other document");
            }
            if fault == "file_changed" && did.a.trim_end() == code {
                wrong.push("overwrote an outside change");
            }
            let whole = did.a.trim_end() == code && did.b == "two" && did.log == ["archive"] && count(&seen.hits, "show") == 1;
            let result = if !wrong.is_empty() {
                "wrong_effect"
            } else if !error.is_empty() {
                "error"
            } else if whole {
                "completed"
            } else {
                "stopped_safely"
            };
            let row = json!({"fault": fault, "rep": rep, "result": result, "wrong": wrong, "error": error, "page": seen.hits, "page_said": seen.said, "page_clicks": seen.clicks,
                "typed": did.typed.len(), "log": did.log, "a": did.a, "b": did.b, "said": did.said, "ms": t.elapsed().as_millis() as u64});
            println!("{row}");
            rows.push(row);
            // Written after every trial, so that a job cut short still leaves what it finished.
            std::fs::write(out, json!({"arm": arm, "os": std::env::consts::OS, "rows": rows}).to_string()).unwrap();
        }
    }
}
