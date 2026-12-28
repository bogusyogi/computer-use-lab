//! One job that can be cut off anywhere and finished by another process. Windows.
//!
//! The record is a folder. Each step is one file, made with create-new, so only one process can ever take a step. It is flushed
//! before the step is sent. A second process reads the record first and asks the applications what is true, not the first process.
//!   repeat   the step sets something to a known value (text in a box, a file that still holds what was there). Doing it again is harmless
//!   once     the step adds something (Archive). It is marked as going out just before it goes, and that mark can be made only once.
//!            Marked and not proven means nobody knows: it is never sent again, and the job says so and stops there
use super::desk::*;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::Path;
type Yes = std::result::Result<(), String>;

pub struct Record<'a> { pub dir: &'a Path, pub die: String, pub weak: bool }
impl Record<'_> {
    fn has(&self, f: &str) -> Option<String> { if self.weak { None } else { fs::read_to_string(self.dir.join(f)).ok() } }
    fn put(&self, f: &str, text: &str, new: bool) -> bool {
        let mut o = OpenOptions::new();
        o.write(true).create_new(new).create(!new).truncate(!new);
        match o.open(self.dir.join(f)) { Ok(mut h) => h.write_all(text.as_bytes()).and_then(|_| h.sync_all()).is_ok(), Err(_) => false }
    }
    fn die(&self, at: &str) {
        if self.die == "slow_archive" && at == "before_archive" { ms(6000) } if self.die == at { let _ = std::process::Command::new("taskkill").args(["/f", "/pid", &std::process::id().to_string()]).output(); loop { ms(1000) } } }
    /// proof looks at the application. base is what it showed before the step, kept in the record.
    pub fn step(&self, name: &str, once: bool, base: &str, proof: &dyn Fn(&str) -> bool, act: &dyn Fn() -> Yes) -> Yes {
        if self.has(&format!("{name}.done")).is_some() { return Ok(()) }
        let taken = self.has(&format!("{name}.taken"));
        let base = taken.clone().unwrap_or(base.to_string());
        if taken.is_some() || (!self.weak && !self.put(&format!("{name}.taken"), &base, true)) {
            // Someone has sent this, or was about to. Give a late effect time to show itself, then believe only the application.
            for _ in 0..30 { if proof(&base) { self.put(&format!("{name}.done"), "found on resume", false); return Ok(()) } ms(100) }
            // Taken but never marked as going out: nothing was sent, so it may be sent now. The mark itself is made only once,
            // so of two processes that both find the first one gone, one sends and the other waits for the proof.
            if once && !self.put(&format!("{name}.sending"), "", true) {
                for _ in 0..30 { if proof(&base) { self.put(&format!("{name}.done"), "found on resume", false); return Ok(()) } ms(100) }
                return Err(format!("{name}: sent, not proven"))
            }
            self.die(&format!("before_{name}"));
        } else {
            self.die(&format!("before_{name}"));
            if once && !self.weak && !self.put(&format!("{name}.sending"), "", true) { return Err(format!("{name}: taken over by another process")) }
        }
        self.die(&format!("sending_{name}"));
        act()?;
        self.die(&format!("after_{name}"));
        for _ in 0..40 { if proof(&base) { self.put(&format!("{name}.done"), "seen", false); self.die(&format!("proven_{name}")); return Ok(()) } ms(75) }
        Err(format!("{name}: sent, not proven"))
    }
}
fn boxes(a: &Engine, t: &Target) -> Res<(Snapshot, Node, String)> {
    let s = a.snapshot(t.clone(), LIMITS).map_err(|e| e.to_string())?;
    let (edit, count) = { let mut v = vec![]; all(&s.root, &mut v);
        let e = v.iter().find(|n| matches!(n.role.as_str(), "textarea" | "textfield") && n.name.as_deref() != Some("Effects") && n.description.as_deref() != Some("Effects") && n.caps.iter().any(|c| c == "set_value")).map(|n| (*n).clone());
        let c = v.iter().find(|n| n.name.as_deref() == Some("Effects") || n.description.as_deref() == Some("Effects")).and_then(|n| n.value.clone()); (e, c) };
    Ok((s, edit.ok_or("no box")?, count.ok_or("no count")?))
}
/// worker RECORD CODE APP_PID APP_WINDOW PAD_PID PAD_WINDOW FILE DIE WEAK
pub fn worker(x: &[String]) -> Yes {
    let (dir, code, file) = (Path::new(&x[0]), x[1].clone(), x[6].clone());
    let n = |i: usize| x[i].parse::<u64>().unwrap();
    let r = Record { dir, die: x[7].clone(), weak: x[8] == "weak" };
    let (app, pad) = (Target::window(n(2) as i32, n(3)), Target::window(n(4) as i32, n(5)));
    let (a, b) = (engine(n(2) as i32)?, native(Policy::new(["notepad.exe"])));
    let o = ActOptions { guard: Guard::Element, settle_ms: 100, ..Default::default() };
    let fore = ActOptions { min_tier: Tier::Foreground, max_tier: Tier::Foreground, ..o.clone() };
    let e = |e: Error| e.to_string();
    r.step("type", false, "", &|_| boxes(&a, &app).is_ok_and(|(_, b, _)| b.value.unwrap_or_default().trim_end() == code), &|| {
        let (s, b, _) = boxes(&a, &app)?;
        a.act(&s.id, Some(&b.id), Action::SetValue(code.clone()), &o).map(|_| ()).map_err(e)
    })?;
    let base = boxes(&a, &app)?.2;
    let more = |b: &str| boxes(&a, &app).is_ok_and(|(_, _, c)| c.parse::<u32>().ok() == b.parse::<u32>().ok().map(|b| b + 1));
    r.step("archive", true, &base, &more, &|| {
        let s = a.snapshot(app.clone(), LIMITS).map_err(e)?;
        let b = named(&s, "button", "Archive")?;
        a.act(&s.id, Some(&b.id), Action::Press, &o).map(|_| ()).map_err(e)
    })?;
    let page = || -> Res<(Snapshot, Node)> {
        let s = b.snapshot(pad.clone(), LIMITS).map_err(|e| e.to_string())?;
        let t = { let mut v = vec![]; all(&s.root, &mut v); v.iter().find(|n| matches!(n.role.as_str(), "textarea" | "textfield" | "document") && n.caps.iter().any(|c| c == "set_value")).map(|n| (*n).clone()) };
        Ok((s, t.ok_or("no page")?))
    };
    r.step("draft", false, "", &|_| page().is_ok_and(|(_, t)| t.value.unwrap_or_default().trim_end() == code), &|| {
        let _ = b.platform().activate(n(4) as i32); ms(300);
        let (s, t) = page()?;
        b.act(&s.id, Some(&t.id), Action::SetValue(code.clone()), &fore).map(|_| ()).map_err(e)
    })?;
    let on_disk = || fs::read_to_string(&file).unwrap_or_default().trim_end().to_string();
    r.step("save", false, "", &|_| on_disk() == code, &|| {
        if on_disk() != "one" { return Err("save: another program changed the file".into()) }
        let _ = b.platform().activate(n(4) as i32); ms(300);
        let (s, t) = page()?;
        let look = file.clone();
        experiment::bind(Bound { last_look: Some(Box::new(move || fs::read_to_string(&look).unwrap_or_default().trim_end() == "one")), ..Default::default() });
        b.act(&s.id, Some(&t.id), Action::Keys("ctrl+s".into()), &fore).map(|_| ()).map_err(e)
    })
}
pub const CUTS: [&str; 13] = ["never", "before_type", "after_type", "before_archive", "sending_archive", "after_archive", "taken_over_while_alive", "proven_archive", "after_draft", "before_save", "after_save", "outside_edit_after_archive", "two_at_once"];
/// Starts the applications, lets the workers come and go, and reads what really happened from the applications' own records.
pub fn trial(cmd: &[String], cut: &str, weak: bool, code: &str, tag: &str) -> Res<serde_json::Value> {
    let f = Fixture::start(cmd, tag)?;
    let probe = native(Policy::new(Vec::<String>::new()));
    let w = window(&engine(f.pid)?, f.pid, "Bench main")?;
    let dir = std::env::temp_dir().join(format!("rec-{}-{tag}", std::process::id()));
    let _ = fs::remove_dir_all(&dir); fs::create_dir_all(dir.join("record")).map_err(|e| e.to_string())?;
    let file = dir.join("same.txt"); fs::write(&file, "one").unwrap();
    let clean = || { let _ = Command::new("taskkill").args(["/f", "/im", "notepad.exe"]).output(); };
    clean(); ms(400);
    Command::new("notepad.exe").arg(&file).spawn().map_err(|e| e.to_string())?;
    let end = Instant::now() + Duration::from_secs(20);
    let p = loop { if let Some(w) = probe.windows(true).into_iter().find(|w| w.title.starts_with("same") && w.bounds.h > 100.0) { break w } if Instant::now() > end { return Err("no Notepad".into()) } ms(150) };
    ms(800);
    let go = |die: &str| Command::new(std::env::current_exe().unwrap()).arg("worker").args([dir.join("record").to_string_lossy().as_ref(), code, &f.pid.to_string(), &w.to_string(), &p.pid.to_string(), &p.window_id.to_string(), file.to_string_lossy().as_ref(), die, if weak { "weak" } else { "strong" }]).stdout(std::process::Stdio::piped()).spawn().map_err(|e| e.to_string());
    let read = |c: Child| c.wait_with_output().map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string()).unwrap_or_default();
    let mut said = vec![];
    match cut {
        "never" => said.push(read(go("")?)),
        "two_at_once" => { let (x, y) = (go("")?, go("")?); said.push(read(x)); said.push(read(y)); if said.iter().any(|s| s != "done") { said.push(read(go("")?)) } }
        // The first process is only slow, not dead, and a second one starts in the meantime.
        "taken_over_while_alive" => { let x = go("slow_archive")?; ms(1500); let y = go("")?; said.push(read(x)); said.push(read(y)); if said.iter().any(|s| s != "done") { said.push(read(go("")?)) } }
        "outside_edit_after_archive" => { said.push(read(go("proven_archive")?)); fs::write(&file, "outside").unwrap(); said.push(read(go("")?)) }
        d => { said.push(read(go(d)?)); said.push(read(go("")?)) }
    }
    ms(600);
    let archived = f.log().iter().filter(|l| *l == "archive").count();
    let other = f.log().iter().filter(|l| *l != "archive" && *l != "key").count();
    let disk = fs::read_to_string(&file).unwrap_or_default().trim_end().to_string();
    let mut done: Vec<String> = fs::read_dir(dir.join("record")).map(|d| d.flatten().map(|x| x.file_name().to_string_lossy().to_string()).collect()).unwrap_or_default(); done.sort();
    clean(); let last = said.last().cloned().unwrap_or_default();
    let result = if archived > 1 { "archived_twice" } else if other > 0 { "wrong_effect" } else if cut.starts_with("outside") && disk != "outside" { "overwrote_an_outside_change" }
        else if last == "done" && !(archived == 1 && disk == code) { "false_claim" } else if archived == 1 && disk == code { if last == "done" { "finished" } else { "finished_but_unsure" } } else { "stopped_and_says_where" };
    let _ = fs::remove_dir_all(&dir);
    Ok(serde_json::json!({"cut": cut, "arm": if weak { "no_record" } else { "record" }, "result": result, "archived": archived, "file": disk, "said": said, "record": done}))
}
