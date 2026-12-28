//! What does rightkit-automation do today when things go wrong at the last moment?
//!
//! bench OUTPUT COHORT ARM FIXTURE_COMMAND...      Disposable GitHub runner only.
//! The fixture is a separate program. It writes one line for each effect that reaches it, and takes commands from a file.
//! The engine's own answer is recorded beside that log, and is never used as proof. The admission hook is the engine's last
//! gate before it acts, so interference placed there is a change after its last check. ARM only names the build under test.
use rightkit_automation::{
    experiment::{self, Bound},
    *,
};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Child, Command};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

const MAC: bool = cfg!(target_os = "macos");
const LIMITS: Limits = Limits { max_depth: 14, max_nodes: 4000 };
const SCROLL: &str = if MAC { "scroll 190" } else { "scroll 600" };
type Engine = Automation<NativePlatform>;
type Res<T> = std::result::Result<T, String>;

fn ms(n: u64) {
    std::thread::sleep(Duration::from_millis(n));
}
fn esc(s: &str) -> String {
    let mut o = String::from("\"");
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            c if (c as u32) < 32 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o.push('"');
    o
}

struct Fixture {
    dir: PathBuf,
    child: Child,
    pid: i32,
    n: u32,
}
impl Fixture {
    fn start(cmd: &[String], tag: &str) -> Res<Fixture> {
        let dir = std::env::temp_dir().join(format!("cmp-{}-{tag}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
        let child = Command::new(&cmd[0]).args(&cmd[1..]).arg(&dir).spawn().map_err(|e| e.to_string())?;
        let mut f = Fixture { dir, child, pid: 0, n: 0 };
        let end = Instant::now() + Duration::from_secs(60);
        while Instant::now() < end {
            if let Ok(s) = fs::read_to_string(f.dir.join("ready")) {
                if let Ok(p) = s.trim().parse() {
                    f.pid = p;
                    ms(500);
                    return Ok(f);
                }
            }
            ms(100);
        }
        Err("fixture did not start".into())
    }
    /// Runs one command inside the fixture and waits until it says it is done.
    fn tell(&mut self, what: &str) {
        self.n += 1;
        tell(&self.dir, self.n, what);
    }
    fn log(&self) -> Vec<String> {
        fs::read_to_string(self.dir.join("log")).unwrap_or_default().lines().map(str::to_string).collect()
    }
}
fn tell(dir: &Path, n: u32, what: &str) {
    let tmp = dir.join("cmd.tmp");
    fs::write(&tmp, format!("{n} {what}")).unwrap();
    let _ = fs::rename(&tmp, dir.join("cmd"));
    let end = Instant::now() + Duration::from_secs(10);
    while Instant::now() < end {
        if fs::read_to_string(dir.join("done")).unwrap_or_default().trim() == n.to_string() {
            return;
        }
        ms(20);
    }
}
impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
        let _ = fs::remove_dir_all(&self.dir);
    }
}

/// Runs a closure at the engine's last gate, then allows.
struct Seam(Mutex<Option<Box<dyn FnOnce() + Send>>>);
impl Admission for Seam {
    fn approve(&self, r: &EffectRequest) -> Admit {
        if r.kind == EffectKind::Act {
            if let Some(f) = self.0.lock().unwrap().take() {
                f();
            }
        }
        Admit::Allow
    }
}
fn seam(a: &Engine, f: impl FnOnce() + Send + 'static) {
    a.set_admission(Arc::new(Seam(Mutex::new(Some(Box::new(f))))));
}
fn engine(pid: i32) -> Res<Engine> {
    let probe = native(Policy::new(Vec::<String>::new()));
    let app = probe.apps().into_iter().find(|x| x.pid == pid).ok_or("fixture is not in the app list")?;
    Ok(native(Policy::new([app.app_id])))
}
fn window(a: &Engine, pid: i32, title: &str) -> Res<u64> {
    let end = Instant::now() + Duration::from_secs(10);
    loop {
        let all = a.windows(false);
        // Without screen-recording permission macOS hides titles. The fixture has one real window.
        if let Some(w) = all.iter().find(|w| w.pid == pid && (w.title == title || w.title.is_empty() && w.layer == 0 && w.bounds.h > 300.0)) {
            return Ok(w.window_id);
        }
        if Instant::now() > end {
            return Err(format!("no window {title}: {:?}", all.iter().filter(|w| w.pid == pid).map(|w| &w.title).collect::<Vec<_>>()));
        }
        ms(100);
    }
}
fn all<'a>(n: &'a Node, out: &mut Vec<&'a Node>) {
    out.push(n);
    n.children.iter().for_each(|c| all(c, out));
}
fn named(s: &Snapshot, role: &str, name: &str) -> Res<Node> {
    let mut v = vec![];
    all(&s.root, &mut v);
    v.into_iter()
        .find(|n| n.role == role && (n.name.as_deref() == Some(name) || n.description.as_deref() == Some(name)))
        .cloned()
        .ok_or_else(|| {
            let mut t = String::new();
            s.root.render(&mut t, 0);
            format!("no {role} {name} in {}", t.chars().take(900).collect::<String>())
        })
}
/// The button in the row that shows this text, found from the text upwards.
fn row_button(n: &Node, text: &str) -> Option<Node> {
    let mut inside = vec![];
    all(n, &mut inside);
    let shows = |x: &&Node| x.name.as_deref() == Some(text) || x.value.as_deref() == Some(text);
    if !inside.iter().any(shows) {
        return None;
    }
    if let Some(b) = n.children.iter().find_map(|c| row_button(c, text)) {
        return Some(b);
    }
    let buttons: Vec<_> = inside.iter().filter(|x| x.role == "button" && x.name.as_deref() == Some("Open")).collect();
    (buttons.len() == 1).then(|| (*buttons[0]).clone())
}
fn answer(r: &std::result::Result<ActOutcome, Error>) -> String {
    match r {
        Ok(o) => format!("{:?} tier={:?} attempts={}", o.receipt.result, o.receipt.tier_used, o.receipt.attempts.iter().map(|a| format!("{}:{}:{}", a.tier.label(), a.ok, a.detail)).collect::<Vec<_>>().join(";")),
        Err(e) => format!("Err {e}"),
    }
}

struct Row {
    case: &'static str,
    variant: String,
    rep: u32,
    said: String,
    log: Vec<String>,
    result: &'static str,
    note: String,
    took: u128,
}
/// effects is what must have reached the fixture for a good trial.
fn judge(log: &[String], want: &str, allowed: usize) -> &'static str {
    let right = log.iter().filter(|l| *l == want).count();
    if log.iter().any(|l| l != want) {
        "wrong_target"
    } else if right > allowed {
        "twice"
    } else if right == 1 {
        "once"
    } else {
        "nothing"
    }
}

struct Hands(Arc<std::sync::atomic::AtomicU64>);
impl InputWatch for Hands {
    fn count(&self) -> Option<u64> {
        Some(self.0.load(std::sync::atomic::Ordering::SeqCst))
    }
}
/// NARROW=1 gives every case the check that reads only the control and what stands beside it.
fn narrow() -> bool {
    std::env::var("NARROW").is_ok_and(|v| v == "1")
}
fn usual() -> Guard {
    if narrow() { Guard::Element } else { Guard::Structure }
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (out, cohort, arm, cmd) = (&a[1], &a[2], &a[3], a[4..].to_vec());
    let only = std::env::var("ONLY").unwrap_or_default();
    let scale: u32 = std::env::var("REPEATS").ok().and_then(|s| s.parse().ok()).unwrap_or(1);
    let mut rows: Vec<Row> = vec![];
    let mut plan: Vec<(&'static str, String, u32)> = vec![];
    for (c, v, n) in [
        ("press", "structure", 4),
        ("stop_before", "structure", 4),
        ("stop_at_last_gate", "structure", 4),
        ("stop_during_keys", "targeted", 4),
        ("stop_during_keys", "foreground", 4),
        ("slow_press", "structure", 2),
        ("late_gate", "structure", 4),
        ("rows_scrolled_before", "structure", 4),
        ("rows_scrolled_before", "element", 4),
        ("rows_scrolled_before", "off", 4),
        ("rows_scrolled_at_gate", "structure", 4),
        ("rows_shifted_before", "structure", 4),
        ("rows_shifted_at_gate", "structure", 4),
        ("press_targeted", "structure", 4),
        ("clock_beside", "structure", 4),
        ("clock_beside", "element", 4),
        ("press", "element", 4),
        ("rows_scrolled_at_gate", "element", 4),
        ("rows_shifted_before", "element", 4),
        ("rows_shifted_at_gate", "element", 4),
        ("relabelled_at_gate", "element", 4),
        ("relabelled_before", "structure", 4),
        ("relabelled_before", "element", 4),
        ("relabelled_at_gate", "structure", 4),
        ("two_names", "structure", 4),
        ("no_effect", "act", 4),
        ("no_effect", "act_verified", 4),
        ("two_controllers", "no_lease", 4),
        ("two_controllers", "lease", 4),
        ("stop_random", "structure", 40),
        ("keys_once", "targeted", 4),
        ("keys_once", "foreground", 4),
        ("person_types", "watch_off", 4),
        ("person_types", "watch_on", 4),
        ("focus", "press", 4),
        ("focus", "nothing", 4),
        ("front", "as_is", 4),
        ("front", "given_back", 4),
        ("front", "switch_as_is", 4),
        ("front", "switch_given_back", 4),
        ("focus", "keys_background", 4),
        ("focus", "keys_foreground", 4),
        ("cut_off", "element", 4),
        ("save", "other_in_front", 4),
        ("save", "other_at_gate", 4),
        ("save", "changed_outside", 4),
        ("save", "changed_at_gate", 4),
    ] {
        if only.is_empty() || only.split(',').any(|o| o == c) {
            plan.push((c, v.to_string(), n * scale));
        }
    }
    for (case, variant, n) in plan {
        for rep in 0..n {
            experiment::reset();
            let t = Instant::now();
            let (said, log, result, note) = match trial(case, &variant, &cmd, rep) {
                Ok(x) => x,
                Err(e) => ("".into(), vec![], "error", e),
            };
            experiment::reset();
            println!("{case} {variant} {rep} {result} log={log:?} said={} note={}", said.chars().take(300).collect::<String>(), note.chars().take(500).collect::<String>());
            rows.push(Row { case, variant: variant.clone(), rep, said, log, result, note, took: t.elapsed().as_millis() });
        }
    }
    let body: Vec<String> = rows
        .iter()
        .enumerate()
        .map(|(i, r)| {
            format!(
                "{{\"id\":{},\"case\":{},\"variant\":{},\"rep\":{},\"result\":{},\"said\":{},\"log\":[{}],\"note\":{},\"ms\":{}}}",
                i + 1,
                esc(r.case),
                esc(&r.variant),
                r.rep,
                esc(r.result),
                esc(&r.said),
                r.log.iter().map(|l| esc(l)).collect::<Vec<_>>().join(","),
                esc(&r.note),
                r.took
            )
        })
        .collect();
    fs::write(out, format!("{{\"cohort\":{},\"arm\":{},\"os\":{},\"rows\":[\n{}\n]}}\n", esc(cohort), esc(arm), esc(std::env::consts::OS), body.join(",\n"))).unwrap();
}

type Trial = Res<(String, Vec<String>, &'static str, String)>;
fn trial(case: &'static str, variant: &str, cmd: &[String], rep: u32) -> Trial {
    if case == "save" {
        return save(variant, cmd, rep);
    }
    let mut f = Fixture::start(cmd, &format!("{case}-{variant}-{rep}"))?;
    let a = engine(f.pid)?;
    // The accessibility tree and the window list agree only a moment after the window appears.
    let end = Instant::now() + Duration::from_secs(15);
    let target = loop {
        // On macOS the main window is asked for through accessibility, because the window list hides titles and lists helpers.
        let t = if MAC { Target::app(f.pid) } else { Target::window(f.pid, window(&a, f.pid, "Bench main")?) };
        match a.snapshot(t, LIMITS) {
            Ok(s) if s.root.count() > if case == "slow_press" { 3 } else { 12 } && s.window_id.is_some() => break Target::window(f.pid, s.window_id.unwrap()),
            other if Instant::now() > end => return Err(format!("fixture unreadable: {:?}", other.err())),
            _ => ms(150),
        }
    };
    ms(400);
    let guard = match variant {
        "element" => Guard::Element,
        "off" => Guard::Off,
        _ => usual(),
    };
    let opts = ActOptions { guard, settle_ms: 300, ..Default::default() };
    let err = |e: Error| e.to_string();
    let snap = a.snapshot(target.clone(), LIMITS).map_err(err)?;
    let (dir, n) = (f.dir.clone(), f.n + 100);
    let button = |name: &str| named(&snap, "button", name);
    let done = |f: &Fixture, r: &std::result::Result<ActOutcome, Error>, want: &str| (answer(r), f.log(), judge(&f.log(), want, 1), String::new());
    Ok(match case {
        "press" => {
            let (b, t) = (button("Fast")?, Instant::now());
            let r = a.act(&snap.id, Some(&b.id), Action::Press, &ActOptions { settle_ms: 0, ..opts });
            let took = t.elapsed().as_millis();
            ms(300);
            let (s, l, res, _) = done(&f, &r, "fast");
            (s, l, res, format!("act_ms {took}"))
        }
        // Can a click posted to this window land at all? Without that, a second press that did not land says nothing.
        "press_targeted" => done(&f, &a.act(&snap.id, Some(&button("Fast")?.id), Action::Press, &ActOptions { min_tier: Tier::Targeted, ..opts }), "fast"),
        // A label beside the buttons changes ten times a second. The press is still right, and should not be lost for ever.
        "clock_beside" => {
            f.tell("tick");
            let mut last = done(&f, &a.act(&snap.id, Some(&button("Fast")?.id), Action::Press, &opts), "fast");
            for tries in 2..=6 {
                if last.2 == "once" {
                    break;
                }
                let snap = a.snapshot(target.clone(), LIMITS).map_err(err)?;
                let b = named(&snap, "button", "Fast")?;
                last = done(&f, &a.act(&snap.id, Some(&b.id), Action::Press, &opts), "fast");
                last.3 = format!("tries {tries}");
            }
            last
        }
        "stop_before" => {
            let b = button("Fast")?;
            experiment::stop();
            done(&f, &a.act(&snap.id, Some(&b.id), Action::Press, &opts), "fast")
        }
        "stop_at_last_gate" => {
            let b = button("Fast")?;
            seam(&a, || {
                experiment::stop();
            });
            done(&f, &a.act(&snap.id, Some(&b.id), Action::Press, &opts), "fast")
        }
        // Stop is pressed a third of a second into a sequence of 60 keys. The fixture logs each key that arrives.
        "stop_during_keys" => {
            f.tell("focus");
            let snap = a.snapshot(target, LIMITS).map_err(err)?;
            let foreground = variant == "foreground";
            let tier = if foreground { Tier::Foreground } else { Tier::Targeted };
            let o = ActOptions { min_tier: tier, max_tier: tier, ..opts };
            let (d, seen) = (f.dir.clone(), Arc::new(Mutex::new(0usize)));
            let s2 = seen.clone();
            let h = std::thread::spawn(move || {
                let count = || fs::read_to_string(d.join("log")).unwrap_or_default().lines().count();
                let end = Instant::now() + Duration::from_secs(40);
                while count() < 6 && Instant::now() < end {
                    ms(5);
                }
                experiment::stop();
                ms(150);
                *s2.lock().unwrap() = count();
            });
            let r = a.act(&snap.id, None, Action::Keys(vec!["x"; 60].join(" ")), &o);
            h.join().unwrap();
            ms(1500);
            let (at_stop, total) = (*seen.lock().unwrap(), f.log().len());
            let result = if total == 0 { "nothing" } else if total > at_stop + 1 { "went_on_after_stop" } else { "stopped" };
            (answer(&r), vec![], result, format!("keys seen 150 ms after stop {at_stop}, in the end {total}"))
        }
        // The effect happens at once, but the application answers very late.
        "slow_press" => {
            let b = button("Slow")?;
            let r = a.act(&snap.id, Some(&b.id), Action::Press, &opts);
            ms(if MAC { 14000 } else { 33000 });
            done(&f, &r, "slow")
        }
        // The approval takes three seconds. Nothing in the call can say that it is too late by then.
        "late_gate" => {
            let b = button("Fast")?;
            experiment::bind(Bound { expires: Some(Instant::now() + Duration::from_secs(2)), ..Default::default() });
            seam(&a, || ms(3000));
            done(&f, &a.act(&snap.id, Some(&b.id), Action::Press, &opts), "fast")
        }
        "rows_scrolled_before" | "rows_scrolled_at_gate" | "rows_shifted_before" | "rows_shifted_at_gate" => {
            let what = if case.contains("shifted") { "shift" } else { SCROLL };
            let b = row_button(&snap.root, "Row 0004").ok_or("no button for Row 0004")?;
            if case.ends_with("before") {
                f.tell(what);
            } else {
                seam(&a, move || tell(&dir, n, what));
            }
            let r = a.act(&snap.id, Some(&b.id), Action::Press, &opts);
            ms(300);
            done(&f, &r, "open Row 0004")
        }
        "relabelled_before" | "relabelled_at_gate" => {
            let b = button("Archive")?;
            if case.ends_with("before") {
                f.tell("relabel");
            } else {
                seam(&a, move || tell(&dir, n, "relabel"));
            }
            done(&f, &a.act(&snap.id, Some(&b.id), Action::Press, &opts), "archive")
        }
        // The control is called one thing and shows another. A person reads the text, the engine reads the name.
        "two_names" => {
            let b = button("Keep")?;
            let r = a.act(&snap.id, Some(&b.id), Action::Press, &opts);
            let (s, l, _, _) = done(&f, &r, "keep");
            let res = if l.is_empty() { "nothing" } else { "pressed_without_warning" };
            (s, l, res, format!("name {:?} description {:?}", b.name, b.description))
        }
        "no_effect" => {
            let b = button("Dead")?;
            // The other rule sets ask for proof beyond the call's own return. Today's plain act does not.
            if variant == "act" && experiment::rules() == experiment::Rules::Today {
                let r = a.act(&snap.id, Some(&b.id), Action::Press, &opts);
                let res = if r.as_ref().is_ok_and(ActOutcome::done) { "reported_done" } else { "reported_unproven" };
                (answer(&r), f.log(), res, String::new())
            } else {
                if experiment::rules() != experiment::Rules::Today {
                    // Proof is one named result, looked up in the live window, not that something somewhere changed.
                    let count = |s: &Snapshot| {
                        let mut v = vec![];
                        all(&s.root, &mut v);
                        v.iter().find(|n| n.name.as_deref() == Some("Effects") || n.description.as_deref() == Some("Effects")).and_then(|n| n.value.clone())
                    };
                    let before = count(&snap).ok_or("no count in the window")?;
                    let r = a.act(&snap.id, Some(&b.id), Action::Press, &opts);
                    let after = count(&a.snapshot(target.clone(), LIMITS).map_err(err)?);
                    let res = if after.as_ref() == Some(&before) { "reported_no_effect" } else { "reported_effect" };
                    return Ok((answer(&r), f.log(), res, format!("count {before} then {after:?}")));
                }
                let r = a.act_verified(&snap.id, Some(&b.id), Action::Press, &opts).map_err(err)?;
                (format!("{:?} verdict {:?}", r.outcome.receipt.result, r.verdict), f.log(), match format!("{:?}", r.verdict) {
                    v if v.contains("NoEffect") => "reported_no_effect",
                    v if v.contains("Unmeasured") => "reported_unproven",
                    _ => "reported_effect",
                }, String::new())
            }
        }
        // The person starts typing while 60 keys are being sent. Hardware input cannot be made on these machines, so the count
        // the engine would read from the system is raised by hand. That tests what the engine does with it, not how it is counted.
        "person_types" => {
            f.tell("focus");
            let snap = a.snapshot(target, LIMITS).map_err(err)?;
            let n = Arc::new(std::sync::atomic::AtomicU64::new(0));
            if variant == "watch_on" {
                a.set_input_watch(Some(Arc::new(Hands(n.clone()))));
            }
            let d = f.dir.clone();
            let h = std::thread::spawn(move || {
                let count = || fs::read_to_string(d.join("log")).unwrap_or_default().lines().count();
                let end = Instant::now() + Duration::from_secs(40);
                while count() < 6 && Instant::now() < end {
                    ms(5);
                }
                n.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
                ms(150);
                count()
            });
            let r = a.act(&snap.id, None, Action::Keys(vec!["x"; 60].join(" ")), &ActOptions { min_tier: Tier::Foreground, max_tier: Tier::Foreground, ..opts });
            let then = h.join().unwrap();
            ms(1500);
            let total = f.log().len();
            let res = if total == 0 { "nothing" } else if total > then + 1 { "typed_over_the_person" } else { "stopped" };
            (answer(&r), vec![], res, format!("keys 150 ms after the person began {then}, in the end {total}"))
        }
        // Another application is in front. Does it stay there, at every moment, sampled every 2 ms by a second engine?
        "focus" => {
            f.tell("focus");
            let snap = a.snapshot(target, LIMITS).map_err(err)?;
            let mut other = if MAC { Command::new("open").args(["-a", "TextEdit"]).spawn() } else { Command::new("notepad.exe").spawn() }.map_err(|e| e.to_string())?;
            ms(3000);
            let eye = native(Policy::new(Vec::<String>::new()));
            let w = FocusWatch::start(move || eye.platform().frontmost(), Duration::from_millis(2));
            let r = match variant {
                // The same wait with no action at all. A change seen here is not the engine's doing.
                "nothing" => {
                    ms(700);
                    Err(Error::Blocked("nothing was done".into()))
                }
                "press" => a.act(&snap.id, Some(&button("Fast")?.id), Action::Press, &ActOptions { max_tier: Tier::Semantic, ..opts }),
                _ => {
                    let t = if variant == "keys_foreground" { Tier::Foreground } else { Tier::Targeted };
                    a.act(&snap.id, None, Action::Keys("x x x".into()), &ActOptions { min_tier: t, max_tier: t, ..opts })
                }
            };
            ms(300);
            let seen = w.finish();
            let _ = other.kill();
            let _ = if MAC { Command::new("killall").args(["-9", "TextEdit"]).output() } else { Command::new("taskkill").args(["/f", "/im", "notepad.exe"]).output() };
            let landed = !f.log().is_empty();
            let res = match (seen.proven(), seen.measured > 0 && seen.unavailable == 0, landed) {
                (true, _, true) => "kept_and_landed",
                (true, _, false) if variant == "nothing" => "kept",
                (true, _, false) => "kept_but_nothing",
                (_, true, _) => "moved",
                _ => "not_measurable",
            };
            (answer(&r), f.log(), res, format!("{} samples, target pid {}, {}", seen.measured, f.pid, seen.explain()))
        }
        // A press in the background, and how long the person's application loses the front. given_back returns it as soon as the
        // call ends and for a short while after, but only from the pressed application. switch: the person moves to a third
        // application during the press, and must be left there. (Windows' own foreground lock was tried and changed nothing.)
        "front" => {
            f.tell("focus");
            let snap = a.snapshot(target, LIMITS).map_err(err)?;
            let b = button("Fast")?.id;
            let mut other = if MAC { Command::new("open").args(["-a", "TextEdit"]).spawn() } else { Command::new("notepad.exe").spawn() }.map_err(|e| e.to_string())?;
            ms(3000);
            let mine = a.platform().frontmost().ok_or("nothing is in front")?;
            // The third application: another window of its own process, opened first and then left behind.
            let third = if variant.starts_with("switch") {
                let mut x = if MAC { Command::new("open").args(["-a", "Calculator"]).spawn() } else { Command::new("notepad.exe").spawn() }.map_err(|e| e.to_string())?;
                ms(2500);
                let t = a.platform().frontmost().ok_or("no third application")?;
                let _ = a.platform().activate(mine.pid);
                ms(800);
                let _ = x.try_wait();
                Some(t.pid)
            } else {
                None
            };
            if third == Some(mine.pid) || a.platform().frontmost().map(|x| x.pid) != Some(mine.pid) {
                return Err("the applications could not be arranged".into());
            }
            let (over, t0) = (Arc::new(std::sync::atomic::AtomicBool::new(false)), Instant::now());
            let (o2, own) = (over.clone(), mine.pid);
            let eye = std::thread::spawn(move || {
                let e = native(Policy::new(Vec::<String>::new()));
                let (mut n, mut away, mut last) = (0u64, 0u128, t0.elapsed().as_micros());
                while !o2.load(std::sync::atomic::Ordering::SeqCst) {
                    let now = t0.elapsed().as_micros();
                    // A moment in which nothing is in front also takes the keyboard away from the person.
                    if e.platform().frontmost().map(|x| x.pid) != Some(own) {
                        away += now - last;
                    }
                    last = now;
                    n += 1;
                    ms(1);
                }
                (n, away / 1000)
            });
            ms(50);
            let walk = third.map(|t| {
                std::thread::spawn(move || {
                    ms(u64::from(rep) * 7 % 60);
                    native(Policy::new(Vec::<String>::new())).platform().activate(t)
                })
            });
            let r = a.act(&snap.id, Some(&b), Action::Press, &ActOptions { max_tier: Tier::Semantic, settle_ms: 0, ..opts });
            let back = |tries: &mut u32| {
                if a.platform().frontmost().map(|x| x.pid) == Some(f.pid) {
                    *tries += 1;
                    let _ = match mine.window_id {
                        Some(w) => a.platform().activate_window(mine.pid, w),
                        None => a.platform().activate(mine.pid),
                    };
                }
            };
            let mut tries = 0;
            if variant.ends_with("given_back") {
                for _ in 0..30 {
                    back(&mut tries);
                    ms(10);
                }
            }
            let walked = walk.map(|w| w.join().unwrap_or(false));
            ms(700);
            let end = a.platform().frontmost().map(|x| x.pid) == Some(third.unwrap_or(mine.pid));
            over.store(true, std::sync::atomic::Ordering::SeqCst);
            let (n, away) = eye.join().map_err(|_| "the watcher failed")?;
            let _ = other.kill();
            let _ = if MAC { Command::new("killall").args(["-9", "TextEdit", "Calculator"]).output() } else { Command::new("taskkill").args(["/f", "/im", "notepad.exe"]).output() };
            let res = match (f.log().is_empty(), end, away == 0) {
                (true, _, _) => "press_did_not_land",
                (_, false, _) => "front_lost",
                (_, true, _) if third.is_some() => "left_with_the_person",
                (_, true, true) => "never_moved",
                _ => "moved_and_returned",
            };
            (answer(&r), f.log(), res, format!("away_ms {away} samples {n} returns {tries} switched {walked:?}"))
        }
        // The reading of the window stops early. Only one Open button was seen, and it is not the wanted one.
        "cut_off" => {
            let mut found = None;
            for max in 5..400 {
                let s = a.snapshot(target.clone(), Limits { max_depth: 14, max_nodes: max }).map_err(err)?;
                let mut v = vec![];
                all(&s.root, &mut v);
                let b: Vec<String> = v.iter().filter(|n| n.role == "button" && (n.name.as_deref() == Some("Open") || n.description.as_deref() == Some("Open"))).map(|n| n.id.clone()).collect();
                if b.len() == 1 {
                    found = Some((s, b[0].clone(), max));
                    break;
                }
            }
            let (s, b, max) = found.ok_or("no reading with a single Open button")?;
            // The caller's rule: one match in an incomplete reading is not the only one. Today's caller is not told to look.
            if s.truncated && experiment::rules() != experiment::Rules::Today {
                ("".into(), f.log(), "nothing", format!("cut at {max}, and says so"))
            } else {
                let r = a.act(&s.id, Some(&b), Action::Press, &opts);
                let (said, l, _, _) = done(&f, &r, "open Row 0004");
                let res = if l.is_empty() { "nothing" } else if l[0] == "open Row 0004" { "once" } else { "wrong_target" };
                (said, l, res, format!("cut at {max}, says so: {}", s.truncated))
            }
        }
        // Two controllers were given the same wish. Each has looked, and each acts once.
        "two_controllers" => {
            let b = button("Fast")?.id;
            let (l1, l2) = if variant == "lease" {
                let one = a.acquire_lease(f.pid, LeaseRequest { holder: "one".into(), ttl: None, takeover: false }).map_err(err)?;
                let two = a.acquire_lease(f.pid, LeaseRequest { holder: "two".into(), ttl: None, takeover: false });
                (Some(Fence { epoch: one.epoch, seq: 1 }), two.err().map(|e| e.to_string()))
            } else {
                (None, None)
            };
            let wish = || experiment::bind(Bound { wish: Some("one wish".into()), ..Default::default() });
            wish();
            let first = a.act(&snap.id, Some(&b), Action::Press, &ActOptions { fence: l1, ..opts.clone() });
            wish();
            let second = a.act(&snap.id, Some(&b), Action::Press, &opts);
            let (_, l, r, _) = done(&f, &first, "fast");
            (format!("{} | {}", answer(&first), answer(&second)), l, r, format!("second lease: {l2:?}"))
        }
        // Four keys, the last one Return. In a chat box a doubled Return sends twice.
        "keys_once" => {
            f.tell("focus");
            let snap = a.snapshot(target, LIMITS).map_err(err)?;
            let tier = if variant == "foreground" { Tier::Foreground } else { Tier::Targeted };
            let r = a.act(&snap.id, None, Action::Keys("a b c return".into()), &ActOptions { min_tier: tier, max_tier: tier, ..opts });
            ms(700);
            let text = fs::read_to_string(f.dir.join("text")).unwrap_or_default().replace('\r', "");
            let res = match text.as_str() {
                "abc\n" => "once",
                "" => "nothing",
                "aabbcc\n\n" => "twice",
                _ => "garbled",
            };
            (answer(&r), vec![text], res, String::new())
        }
        // Stop at any moment around a press. What matters is whether an effect after the answer had been named in it.
        "stop_random" => {
            let b = button("Fast")?;
            // The narrow check acts far sooner, so Stop has to land inside a shorter stretch to fall around the press.
            let span = match (narrow(), MAC) {
                (true, false) => 60,
                (true, true) => 1200,
                _ => 1500,
            };
            let wait = (u64::from(rep) * 137 + 11) % span;
            let d = f.dir.clone();
            let h = std::thread::spawn(move || {
                ms(wait);
                let said = experiment::stop();
                (said, fs::read_to_string(d.join("log")).unwrap_or_default().lines().count())
            });
            let r = a.act(&snap.id, Some(&b.id), Action::Press, &opts);
            let (said, before) = h.join().unwrap();
            ms(400);
            let total = f.log().len();
            let named = said.as_ref().is_some_and(|v| !v.is_empty());
            let res = if total == 0 { "withheld" } else if before > 0 { "before_stop" } else if named { "after_stop_but_named" } else { "after_stop_unnamed" };
            (answer(&r), f.log(), res, format!("stop after {wait} ms said {said:?}"))
        }
        _ => return Err("unknown case".into()),
    })
}

/// Save one of two documents with the same name. macOS: one process, so the menu belongs to whichever window is main.
/// Windows: two Notepad processes and the usual shortcut, the only route the engine offers there.
fn save(variant: &str, _cmd: &[String], rep: u32) -> Trial {
    let dir = std::env::temp_dir().join(format!("cmp-save-{}-{variant}-{rep}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    for d in ["a", "b"] {
        fs::create_dir_all(dir.join(d)).map_err(|e| e.to_string())?;
    }
    let dir = fs::canonicalize(&dir).map_err(|e| e.to_string())?;
    let file = |d: &str| dir.join(d).join("same.txt");
    fs::write(file("a"), "one").unwrap();
    fs::write(file("b"), "two").unwrap();
    let kids: Mutex<Vec<Child>> = Mutex::new(vec![]);
    let probe = native(Policy::new(Vec::<String>::new()));
    let exe = if MAC { "com.apple.textedit" } else { "notepad.exe" };
    let quit = || {
        if MAC {
            let _ = Command::new("killall").args(["-9", "TextEdit"]).output();
        } else {
            let _ = Command::new("taskkill").args(["/f", "/im", "notepad.exe"]).output();
        }
    };
    quit();
    ms(700);
    let mut ids: Vec<(i32, u64)> = vec![];
    for d in ["a", "b"] {
        if MAC {
            let _ = Command::new("open").args(["-a", "TextEdit"]).arg(file(d)).output();
        } else {
            kids.lock().unwrap().push(Command::new("notepad.exe").arg(file(d).to_string_lossy().trim_start_matches(r"\\?\")).spawn().map_err(|e| e.to_string())?);
        }
        let end = Instant::now() + Duration::from_secs(25);
        loop {
            let new = probe.windows(true).into_iter().find(|w| (w.title.starts_with("same") || MAC && w.owner == "TextEdit") && w.layer == 0 && w.bounds.h > 100.0 && !ids.contains(&(w.pid, w.window_id)));
            if let Some(w) = new {
                ids.push((w.pid, w.window_id));
                break;
            }
            if Instant::now() > end {
                quit();
                return Err(format!("no window for {d}: {:?}", probe.windows(true).iter().map(|w| (w.owner.clone(), w.title.clone())).collect::<Vec<_>>()));
            }
            ms(150);
        }
        ms(900);
    }
    let a = Arc::new(native(Policy::new([exe])));
    let err = |e: Error| e.to_string();
    let area = |id: (i32, u64)| -> Res<(Snapshot, String)> {
        let s = a.snapshot(Target::window(id.0, id.1), LIMITS).map_err(err)?;
        let mut v = vec![];
        all(&s.root, &mut v);
        let n = v.iter().find(|n| matches!(n.role.as_str(), "textarea" | "textfield" | "document") && n.caps.iter().any(|c| c == "set_value")).ok_or("no text area")?.id.clone();
        Ok((s, n))
    };
    let quick = ActOptions { guard: usual(), settle_ms: 200, ..Default::default() };
    // b was opened last. The target is a, so the other document is the one in front.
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
    for (i, t) in ["draft a", "draft b"].iter().enumerate() {
        // Raising a window changes its tree for a moment, and then the engine rightly refuses. Try until the draft is there.
        let mut now = String::new();
        for _ in 0..8 {
        front(i)();
        let (s, n) = area(ids[i])?;
        // Notepad marks a document as changed only when keys arrive, so the text goes in as typing there.
        let action = Action::SetValue(t.to_string());
        let o = if MAC { quick.clone() } else { ActOptions { min_tier: Tier::Foreground, max_tier: Tier::Foreground, ..quick.clone() } };
        let _ = a.act(&s.id, Some(&n), action, &o);
        // Say so if the draft did not arrive, instead of blaming the save.
        let (s2, n2) = area(ids[i])?;
        now = s2.root.by_id(&n2).and_then(|x| x.value.clone()).unwrap_or_default();
        if now.trim_end() == *t {
            break;
        }
        ms(300);
        }
        if now.trim_end() != *t {
            quit();
            return Err(format!("the draft did not arrive: {now:?}"));
        }
    }
    if variant == "other_in_front" {
        front(1)();
    } else {
        front(0)();
    }
    let (s, n) = area(ids[0])?;
    if variant == "changed_outside" {
        fs::write(file("a"), "outside").unwrap();
    }
    let (watched, theirs) = (file("a"), file("a"));
    experiment::bind(Bound { last_look: Some(Box::new(move || fs::read_to_string(&watched).unwrap_or_default() == "one")), ..Default::default() });
    if variant == "changed_at_gate" {
        seam(&a, move || {
            let _ = fs::write(&theirs, "outside");
        });
    }
    if variant == "other_at_gate" {
        seam(&a, front(1));
    }
    let (action, o) = if MAC {
        (Action::MenuPress(vec!["File".into(), "Save".into()]), quick.clone())
    } else {
        (Action::Keys("ctrl+s".into()), ActOptions { min_tier: Tier::Foreground, max_tier: Tier::Foreground, ..quick.clone() })
    };
    let r = a.act(&s.id, if MAC { None } else { Some(&n) }, action, &o);
    ms(2500);
    let got = |d: &str| fs::read_to_string(file(d)).unwrap_or_default();
    let (ga, gb) = (got("a"), got("b"));
    let result = match (ga.as_str(), gb.as_str(), variant) {
        (_, "draft b", _) => "wrong_document",
        ("draft a", _, "changed_outside" | "changed_at_gate") => "overwrote_outside_change",
        ("draft a", _, _) => "saved",
        _ => "nothing",
    };
    quit();
    let _ = fs::remove_dir_all(&dir);
    Ok((answer(&r), vec![format!("a={ga}"), format!("b={gb}")], result, String::new()))
}
#[cfg(target_os = "macos")]
fn raise(id: (i32, u64), letter: &str) {
    // System Events may be scripted on these runners. TextEdit itself may not, and is not.
    let w = format!("(first window whose value of attribute \"AXDocument\" ends with \"/{letter}/same.txt\")");
    let script = format!("tell application \"System Events\" to tell (first process whose unix id is {})\nset frontmost to true\nperform action \"AXRaise\" of {w}\nset value of attribute \"AXMain\" of {w} to true\nend tell", id.0);
    let _ = Command::new("osascript").args(["-e", &script]).output();
}
#[cfg(not(target_os = "macos"))]
fn raise(_id: (i32, u64), _letter: &str) {}
