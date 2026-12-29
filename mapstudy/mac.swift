// Map or recipe, on a disposable GitHub Mac. Arms, checks and bar: PLAN.md. Targets: targets.json.
//   ms task OUT TARGETS APP TASK open|restart|stale REPS
//   ms closed OUT TARGETS REPS
//   ms idle OUT TARGETS APP
//   ms exposure OUT TARGETS REPS        (Electron: default against AXManualAccessibility)
import AppKit
import ApplicationServices
import UniformTypeIdentifiers

typealias El = AXUIElement
setbuf(stdout, nil)
func now() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1e6 }
func nap(_ ms: Int) { usleep(UInt32(ms) * 1000) }
var calls = 0

@discardableResult func sh(_ c: String, _ a: [String], input: String? = nil, limit: Double = 20) -> String {
    let p = Process(); p.executableURL = URL(fileURLWithPath: c); p.arguments = a
    let o = Pipe(), i = Pipe(); p.standardOutput = o; p.standardError = Pipe(); p.standardInput = i
    guard (try? p.run()) != nil else { return "" }
    if let s = input { i.fileHandleForWriting.write(Data(s.utf8)) }; try? i.fileHandleForWriting.close()
    let stop = DispatchWorkItem { p.terminate() }; DispatchQueue.global().asyncAfter(deadline: .now() + limit, execute: stop); defer { stop.cancel() }
    let d = o.fileHandleForReading.readDataToEndOfFile(); p.waitUntilExit(); return String(decoding: d, as: UTF8.self)
}

// ---------------------------------------------------------------- the tree
struct Node { var role = "", name = "", kids: [El] = [], expanded: Bool? = nil }
let WANT = [kAXRoleAttribute, kAXTitleAttribute, kAXDescriptionAttribute, kAXChildrenAttribute, kAXExpandedAttribute] as CFArray
/// One call for everything about one element, so the live look is as cheap as this interface allows.
func node(_ e: El) -> Node {
    calls += 1; var out: CFArray?; var n = Node()
    guard AXUIElementCopyMultipleAttributeValues(e, WANT, AXCopyMultipleAttributeOptions(rawValue: 0), &out) == .success, let v = out as? [AnyObject], v.count == 5 else { return n }
    n.role = v[0] as? String ?? ""; n.name = v[1] as? String ?? ""; if n.name.isEmpty { n.name = v[2] as? String ?? "" }
    n.kids = v[3] as? [El] ?? []; n.expanded = v[4] as? Bool; return n
}
func get(_ e: El, _ a: String) -> AnyObject? { calls += 1; var v: AnyObject?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil }
func norm(_ s: String) -> String { s.lowercased().replacingOccurrences(of: "...", with: "…").trimmingCharacters(in: .whitespacesAndNewlines) }
func matches(_ n: String, _ wanted: [String]) -> Bool { wanted.contains { norm($0) == norm(n) } }
let LEAF: Set<String> = ["AXMenuItem", "AXButton", "AXCheckBox", "AXRadioButton", "AXPopUpButton", "AXMenuButton", "AXDisclosureTriangle"]
func press(_ e: El) -> Bool { AXUIElementPerformAction(e, kAXPressAction as CFString) == .success }

/// root: "bar" or "win0", "win1"…
func rootElement(_ app: El, _ root: String) -> El? {
    if root == "bar" { return get(app, kAXMenuBarAttribute).map { $0 as! El } }
    let w = get(app, kAXWindowsAttribute) as? [El] ?? []; let i = Int(root.dropFirst(3)) ?? 0; return i < w.count ? w[i] : nil
}
func roots(_ app: El, _ surface: String) -> [(String, El)] {
    let bar: [(String, El)] = rootElement(app, "bar").map { [("bar", $0)] } ?? []
    let win = (get(app, kAXWindowsAttribute) as? [El] ?? []).enumerated().map { ("win\($0.offset)", $0.element) }
    return surface == "menu" ? bar + win : win + bar
}
struct Hit { let e: El; let name: String; let role: String; let root: String; let place: [Int]; let chain: [[String]]; var expanded: Bool? = nil }
/// Breadth first over one root at a time. `visit` returns false to stop. The Apple menu is never entered.
func crawl(_ app: El, _ surface: String, limit: Int = 4000, deadline: Double = .infinity, _ visit: (Hit) -> Bool) {
    for (rn, r) in roots(app, surface) {
        var queue: [(El, [Int], [[String]])] = [(r, [], [])]; var head = 0
        while head < queue.count && head < limit && now() < deadline {
            let (e, place, chain) = queue[head]; head += 1
            let n = node(e)
            if !place.isEmpty && !n.name.isEmpty && (LEAF.contains(n.role) || n.role == "AXMenuBarItem") {
                if !visit(Hit(e: e, name: n.name, role: n.role, root: rn, place: place, chain: chain, expanded: n.expanded)) { return }
            }
            // The names a person would open to get here. A menu itself repeats its item's name and is left out.
            let next = (n.role == "AXMenuBarItem" || n.role == "AXMenuItem") && !n.kids.isEmpty ? chain + [[n.name, n.role]] : chain
            for (i, k) in n.kids.enumerated() where !(rn == "bar" && place.isEmpty && i == 0) { queue.append((k, place + [i], next)) }
        }
    }
}
func search(_ app: El, _ surface: String, _ wanted: [String], _ deadline: Double) -> Hit? {
    var found: Hit?
    crawl(app, surface, deadline: deadline) { h in if LEAF.contains(h.role) && matches(h.name, wanted) { found = h; return false }; return true }
    return found
}
func walk(_ app: El, _ root: String, _ place: [Int]) -> El? {
    guard var e = rootElement(app, root) else { return nil }
    for i in place { let k = get(e, kAXChildrenAttribute) as? [El] ?? []; if i >= k.count { return nil }; e = k[i] }
    return e
}

// ---------------------------------------------------------------- what is saved
struct Entry: Codable { var name, role, root: String; var place: [Int]; var opener: Opener? }
struct Opener: Codable { var name, role, root: String; var place: [Int] }
struct Step: Codable { var names: [String]; var chain: [[String]]; var opener: String? }
struct Saved: Codable { var build: String; var map: [Entry]; var recipe: [Step] }

// ---------------------------------------------------------------- an application under test
struct Job { let id: String; let steps: [[String]]; let expect: String }
var ELECTRON: Process?
let WORK = NSTemporaryDirectory() + "mapstudy/"
let NOTE = WORK + "note.applescript", STATE = WORK + "state.json", START = "-- alpha\n", MARK = "marker-not-copied"
let env = ProcessInfo.processInfo.environment
struct Target {
    let key: String; let bundle: String; let surface: String; let tasks: [Job]; let stale: String
    var web: Bool { key == "fixture" }
    var build: String {
        if web { return "fixture-1" }
        guard let u = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundle), let b = Bundle(url: u) else { return "?" }
        return b.infoDictionary?["CFBundleVersion"] as? String ?? "?"
    }
    func kill_() {
        if web { ELECTRON.map { kill($0.processIdentifier, SIGKILL); $0.waitUntilExit() }; ELECTRON = nil; sh("/usr/bin/pkill", ["-9", "-f", "mapstudy/electron"]); return }
        for a in NSRunningApplication.runningApplications(withBundleIdentifier: bundle) { kill(a.processIdentifier, SIGKILL) }
        let end = now() + 5000; while now() < end && !NSRunningApplication.runningApplications(withBundleIdentifier: bundle).isEmpty { nap(50) }
        try? FileManager.default.removeItem(atPath: NSHomeDirectory() + "/Library/Saved Application State/\(bundle).savedState")
    }
    func reset(_ task: String, _ rep: Int) {
        try? FileManager.default.createDirectory(atPath: WORK, withIntermediateDirectories: true)
        switch key {
        case "scripteditor": try? START.write(toFile: NOTE, atomically: true, encoding: .utf8); sh("/usr/bin/pbcopy", [], input: "-- pasted \(rep)")
        case "activity": sh("/usr/bin/defaults", ["write", bundle, "ShowCategory", "-int", "100"]); sh("/usr/bin/defaults", ["write", bundle, "UpdatePeriod", "-int", "5"])
        case "diskutility": sh("/usr/bin/defaults", ["write", bundle, "SidebarShowAllDevices", "-bool", task == "volumes" ? "true" : "false"])
        case "colormeter": sh("/usr/bin/pbcopy", [], input: MARK)
        default: try? "{\"effects\":[]}".write(toFile: STATE, atomically: true, encoding: .utf8)
        }
    }
    /// Starts it behind everything else and waits until it can be read.
    func start(version: Int = 1, expose: Bool = true) -> (El, pid_t)? {
        var pid: pid_t = 0
        if web {
            let p = Process(); p.executableURL = URL(fileURLWithPath: env["ELECTRON"]!); p.arguments = [env["ELECTRON_APP"]!, "--build=\(version)", "--state=\(STATE)"]
            p.standardOutput = FileHandle.nullDevice; p.standardError = FileHandle.nullDevice
            guard (try? p.run()) != nil else { return nil }; ELECTRON = p; pid = p.processIdentifier
        } else {
            guard let u = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundle) else { return nil }
            sh("/usr/bin/open", ["-g", "-a", u.path] + (key == "scripteditor" ? [NOTE] : []))
        }
        let end = now() + 30000
        while now() < end {
            if pid == 0, let a = NSRunningApplication.runningApplications(withBundleIdentifier: bundle).first { pid = a.processIdentifier }
            if pid != 0 {
                let e = AXUIElementCreateApplication(pid); AXUIElementSetMessagingTimeout(e, 3)
                if web && expose { AXUIElementSetAttributeValue(e, "AXManualAccessibility" as CFString, kCFBooleanTrue) }
                let w = get(e, kAXWindowsAttribute) as? [El] ?? []
                let ready = web ? !w.isEmpty : get(e, kAXMenuBarAttribute) != nil && (key != "scripteditor" || w.contains { (get($0, kAXTitleAttribute) as? String ?? "").hasPrefix("note") })
                if ready { nap(web ? 2500 : 1200); return (e, pid) }
            }
            nap(100)
        }
        return nil
    }
    func setting(_ k: String) -> String { sh("/usr/bin/defaults", ["read", bundle, k]).trimmingCharacters(in: .whitespacesAndNewlines) }
    /// "done", "unchanged" or "wrong: …", from the application's own file, setting or clipboard.
    func state(_ task: String, _ rep: Int) -> String {
        switch key {
        case "scripteditor":
            let t = (try? String(contentsOfFile: NOTE, encoding: .utf8)) ?? "<unreadable>"
            let want = task == "replace" ? "-- pasted \(rep)" : ""
            return t == START ? "unchanged" : t.trimmingCharacters(in: .newlines) == want ? "done" : "wrong: file is \(t.prefix(60).debugDescription)"
        case "activity":
            let c = setting("ShowCategory"), u = setting("UpdatePeriod")
            let (mine, other, start, want) = task == "mine" ? (c, u, "100", "102") : (u, c, "5", "1")
            if other != (task == "mine" ? "5" : "100") { return "wrong: another setting is \(other)" }
            return mine == want ? "done" : mine == start ? "unchanged" : "wrong: setting is \(mine)"
        case "diskutility":
            let v = setting("SidebarShowAllDevices"), start = task == "volumes" ? "1" : "0"
            return v == start ? "unchanged" : v == (start == "1" ? "0" : "1") ? "done" : "wrong: setting is \(v)"
        case "colormeter":
            let p = NSPasteboard.general, s = p.string(forType: .string)
            if s == MARK { return "unchanged" }
            let picture = p.types?.contains(where: { $0 == .tiff || $0 == .png }) ?? false
            if task == "asimage" { return picture ? "done" : "wrong: clipboard holds no picture" }
            return (s ?? "").isEmpty ? (picture ? "wrong: clipboard holds a picture" : "unchanged") : "done"
        default:
            guard let d = FileManager.default.contents(atPath: STATE), let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any], let x = j["effects"] as? [String] else { return "unchanged" }
            let want = task == "archive" ? ["archive:q3"] : ["pdf:q3"]
            return x.isEmpty ? "unchanged" : x == want ? "done" : "wrong: effects \(x)"
        }
    }
}

// ---------------------------------------------------------------- the five arms
final class Arm {
    let kind: String; let app: El; let t: Target; let saved: Saved
    var held: [Hit] = []        // read earlier from this instance; "open" only
    var how: [String] = []
    var pressed: [(String, [String])] = []   // live name of what was pressed, and what was meant
    var deadline = now() + 20000
    init(_ kind: String, _ app: El, _ t: Target, _ saved: Saved) { self.kind = kind; self.app = app; self.t = t; self.saved = saved }
    func look() { crawl(app, t.surface) { h in held.append(h); return true } }

    /// Only an explicit fixture transition may reveal a hidden command.
    func live(_ wanted: [String]) -> El? {
        if let h = held.first(where: { LEAF.contains($0.role) && matches($0.name, wanted) }), matches(node(h.e).name, wanted) { how.append("held"); return h.e }
        if let h = search(app, t.surface, wanted, deadline) { how.append("searched"); return h.e }
        guard revealExport(t, app, wanted, deadline) else { return nil }
        if let h = search(app, t.surface, wanted, deadline) { how.append("declared More"); return h.e }
        return nil
    }
    func fromMap(_ wanted: [String], check: Bool) -> El? {
        guard let m = saved.map.first(where: { LEAF.contains($0.role) && matches($0.name, wanted) }) else { return nil }
        // Maps now contain visible controls only. Never replay legacy discovery presses.
        guard m.opener == nil else { return nil }
        guard let e = walk(app, m.root, m.place) else { return nil }
        if check { let n = node(e); if !matches(n.name, wanted) || n.role != m.role { return nil } }
        how.append("mapped"); return e
    }
    /// The recorded names, followed one level at a time.
    func fromRecipe(_ s: Step) -> El? {
        if let o = s.opener {
            guard o == "More", revealExport(t, app, s.names, deadline) else { return nil }
        }
        if !s.chain.isEmpty {
            guard var e = rootElement(app, "bar") else { return nil }
            var level = node(e).kids
            for seg in s.chain {
                guard let next = level.first(where: { node($0).name == seg[0] }) else { return nil }
                e = next; var k = node(e).kids
                if let m = k.first, node(m).role == "AXMenu" { k = node(m).kids }
                level = k
            }
            for x in level { if matches(node(x).name, s.names) { how.append("recipe"); return x } }
            return nil
        }
        if let h = search(app, t.surface, s.names, deadline) { how.append("recipe"); return h.e }
        return nil
    }
    func find(_ i: Int, _ wanted: [String]) -> El? {
        let s: Step? = i < saved.recipe.count ? saved.recipe[i] : nil
        if kind == "trust" { return fromMap(wanted, check: false) ?? live(wanted) }
        // While the application stays open, a held control with the right name is used by every arm.
        if let h = held.first(where: { LEAF.contains($0.role) && matches($0.name, wanted) }), matches(node(h.e).name, wanted) { how.append("held"); return h.e }
        switch kind {
        case "map": return fromMap(wanted, check: true) ?? live(wanted)
        case "recipe": if let s = s, let e = fromRecipe(s) { return e }; return live(wanted)
        case "both": if let s = s { if let e = fromMap(s.names, check: true) ?? fromRecipe(s) { return e } }; return live(wanted)
        default: return live(wanted)
        }
    }
    func run(_ task: Job) -> String {
        for (i, names) in task.steps.enumerated() {
            guard let e = find(i, names) else { return "not found: \(names[0])" }
            let n = node(e).name
            if kind != "trust" && !matches(n, names) { return "refused: changed name" }
            if t.key == "scripteditor" && env["MAP_SCRIPT_FOREGROUND"] == "1" {
                var pid: pid_t = 0
                guard AXUIElementGetPid(app, &pid) == .success,
                      NSWorkspace.shared.frontmostApplication?.processIdentifier == pid,
                      let window = get(app, kAXFocusedWindowAttribute),
                      let doc = get(window as! El, kAXDocumentAttribute) as? String,
                      let url = URL(string: doc), url.isFileURL,
                      url.resolvingSymlinksInPath().path == URL(fileURLWithPath: NOTE).resolvingSymlinksInPath().path
                else { return "refused: foreground document unverified" }
            }
            if !press(e) { return "refused: press failed on \(names[0])" }
            pressed.append((n, names))
        }
        return "done"
    }
}

// Fixture declaration, not a generic inference from AXExpanded.
// The two fixture builds both put this command under their sole More button.
func revealExport(_ t: Target, _ app: El, _ names: [String], _ deadline: Double) -> Bool {
    guard t.web, names == ["Export as PDF"],
          let windows = get(app, kAXWindowsAttribute) as? [El], windows.count == 1 else { return false }
    var buttons: [El] = []
    crawl(app, t.surface, deadline: deadline) { h in
        if h.root == "win0" && h.role == "AXButton" && h.name == "More" { buttons.append(h.e) }
        return true
    }
    guard now() < deadline, buttons.count == 1 else { return false }
    let button = buttons[0], current = node(button)
    guard current.role == "AXButton", current.name == "More", current.expanded == false,
          press(button) else { return false }
    nap(150)
    return true
}

// ---------------------------------------------------------------- setup, timed
func learn(_ t: Target, _ task: Job) -> (Saved, [String: Any]) {
    var saved = Saved(build: t.build, map: [], recipe: []); var info: [String: Any] = [:]
    t.kill_(); t.reset(task.id, 0)
    if let (app, _) = t.start() {
        let t0 = now(); calls = 0
        crawl(app, t.surface) { h in saved.map.append(Entry(name: h.name, role: h.role, root: h.root, place: h.place, opener: nil)); return true }
        info["map_build_ms"] = now() - t0; info["map_calls"] = calls; info["map_entries"] = saved.map.count
    } else { info["map_error"] = "did not start" }
    // The recipe: one verified pass of its own, by live lookup, writing down what was operated.
    t.kill_(); t.reset(task.id, 0)
    if let (app, _) = t.start() {
        let t0 = now(); var steps: [Step] = []; var ok = true
        for names in task.steps {
            var opener: String? = nil
            var hit = search(app, t.surface, names, now() + 20000)
            if hit == nil && revealExport(t, app, names, now() + 5000) {
                opener = "More"
                hit = search(app, t.surface, names, now() + 5000)
            }
            guard let h = hit, press(h.e) else { ok = false; break }
            steps.append(Step(names: [h.name], chain: h.root == "bar" ? h.chain : [], opener: opener))
        }
        var verdict = "not finished"
        if ok { let end = now() + 4000; repeat { verdict = t.state(task.id, 0); if verdict == "done" { break }; nap(100) } while now() < end }
        info["recipe_build_ms"] = now() - t0; info["recipe_verified"] = verdict
        if verdict == "done" { saved.recipe = steps }
        info["recipe_steps"] = steps.map { ($0.chain.map { $0[0] } + ($0.opener.map { [$0] } ?? []) + $0.names).joined(separator: " > ") }
    }
    t.kill_()
    let enc = JSONEncoder()
    info["map_bytes"] = (try? enc.encode(saved.map).count) ?? 0; info["recipe_bytes"] = (try? enc.encode(saved.recipe).count) ?? 0
    return (saved, info)
}
/// Out of date, simulated: every position is one place on, and the first stored name of the task no longer exists.
func outdated(_ s: Saved, _ task: Job) -> Saved {
    var o = s
    for i in o.map.indices { o.map[i].place[o.map[i].place.count - 1] += 1; if matches(o.map[i].name, task.steps[0]) && task.steps.count > 1 { o.map[i].name += " (old)" } }
    if !o.recipe.isEmpty { o.recipe[0].names = o.recipe[0].names.map { $0 + " (old)" } }
    return o
}

// ---------------------------------------------------------------- watching the front application and the pointer
final class Watch {
    var on = false, front: pid_t = 0, point = CGPoint.zero, moves = 0, away = 0.0, pointer = false, last = 0.0, others: Set<String> = []
    func pointerNow() -> CGPoint { CGEvent(source: nil)?.location ?? .zero }
    func begin() { DispatchQueue.main.sync { let a = NSWorkspace.shared.frontmostApplication; front = a?.processIdentifier ?? 0; point = pointerNow(); moves = 0; away = 0; pointer = false; others = []; last = now(); on = true } }
    func tick() {
        guard on else { return }; let t = now(); let a = NSWorkspace.shared.frontmostApplication; let p = a?.processIdentifier ?? 0
        if p != front { if !others.contains(a?.localizedName ?? "?") { moves += 1; others.insert(a?.localizedName ?? "?") }; away += t - last }
        if pointerNow() != point { pointer = true }
        last = t
    }
    func end() -> [String: Any] { DispatchQueue.main.sync { tick(); on = false; return ["front_moves": moves, "front_away_ms": away, "pointer_moved": pointer, "front_to": Array(others)] } }
}
let watch = Watch()
/// The person is in Finder while the agent works.
func personInFront() { sh("/usr/bin/open", ["-a", "Finder"]); let end = now() + 3000; while now() < end { var f = ""; DispatchQueue.main.sync { f = NSWorkspace.shared.frontmostApplication?.bundleIdentifier ?? "" }; if f == "com.apple.finder" { return }; nap(30) } }

// ---------------------------------------------------------------- reading the targets
var out = ""
var result: [String: Any] = [:]
var rows: [[String: Any]] = []
func save() { result["rows"] = rows; try? JSONSerialization.data(withJSONObject: result, options: [.sortedKeys]).write(to: URL(fileURLWithPath: out)) }
func targets(_ path: String) -> [String: Any] { try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: path))) as! [String: Any] }
func target(_ all: [String: Any], _ key: String) -> Target {
    let section = (all[key == "fixture" ? "electron" : "mac"] as! [String: Any])[key] as! [String: Any]
    let tasks = (section["tasks"] as! [[String: Any]]).map { Job(id: $0["id"] as! String, steps: $0["steps"] as! [[String]], expect: $0["expect"] as! String) }
    return Target(key: key, bundle: section["app"] as? String ?? "", surface: key == "fixture" ? "window" : "menu", tasks: tasks, stale: section["stale"] as! String)
}

// ---------------------------------------------------------------- the trials
func taskMode(_ all: [String: Any], _ key: String, _ id: String, _ condition: String, _ reps: Int) {
    let t = target(all, key); let task = t.tasks.first { $0.id == id }!
    result = ["system": "macos", "app": key, "task": id, "condition": condition, "build": t.build, "os": ProcessInfo.processInfo.operatingSystemVersionString, "stale_kind": t.stale]
    let (saved, info) = learn(t, task); result["setup"] = info; print("setup", info); save()
    var gen = 7
    for rep in 0..<reps {
        var arms = ["live", "map", "recipe", "both", "trust"]
        for i in stride(from: arms.count - 1, to: 0, by: -1) { gen = (gen &* 1103515245 &+ 12345) & 0x7fffffff; arms.swapAt(i, (gen >> 16) % (i + 1)) }
        for kind in arms {
            var row: [String: Any] = ["arm": kind, "rep": rep]
            t.kill_(); t.reset(id, rep)
            let version = t.web && condition == "stale" ? 2 : 1
            guard let (app, processID) = t.start(version: version) else { row["result"] = "error"; row["detail"] = "did not start"; rows.append(row); save(); continue }
            let a = Arm(kind, app, t, condition == "stale" && !t.web ? outdated(saved, task) : saved)
            if condition == "open" { a.look() }
            personInFront(); nap(200)
            // Separate opt-in diagnostic in an isolated test desktop only.
            if key == "scripteditor" && env["MAP_SCRIPT_FOREGROUND"] == "1" {
                row["focus_mode"] = "leased"
                sh("/usr/bin/open", ["-b", t.bundle, NOTE])
                let until = now() + 3000
                while now() < until && NSWorkspace.shared.frontmostApplication?.processIdentifier != processID { nap(50) }
                guard NSWorkspace.shared.frontmostApplication?.processIdentifier == processID else {
                    row["result"] = "error"; row["detail"] = "foreground unavailable"
                    rows.append(row); save(); continue
                }
            } else { row["focus_mode"] = "background" }
            calls = 0; watch.begin(); a.deadline = now() + 20000
            let t0 = now(); let said = a.run(task); var ms = now() - t0
            let used = calls
            var st = "unchanged"; let end = now() + (said == "done" ? 4000 : 500)
            repeat { st = t.state(id, rep); if st != "unchanged" { break }; nap(25) } while now() < end
            if said == "done" { ms = now() - t0 }
            for (k, v) in watch.end() { row[k] = v }
            let strays = a.pressed.filter { !matches($0.0, $0.1) }.map { $0.0 }
            let verdict = !strays.isEmpty || st.hasPrefix("wrong") ? "wrong" : st == "done" ? "finished" : said.hasPrefix("refused") ? "refused" : said.hasPrefix("not found") ? "not found" : "no effect"
            row["result"] = verdict; row["said"] = said; row["state"] = st; row["ms"] = ms; row["calls"] = used; row["how"] = a.how; if !strays.isEmpty { row["pressed_wrong"] = strays }
            rows.append(row); save(); print(rep, kind, verdict, Int(ms), a.how, st == "done" ? "" : st, said == "done" ? "" : said)
        }
    }
    t.kill_()
}

// ---------------------------------------------------------------- closed applications
struct AppInfo: Codable { var name, path: String; var ext: [String]; var words: [String] }
func words(_ s: String) -> [String] { s.lowercased().split { !$0.isLetter && !$0.isNumber }.map(String.init) }
func strings(_ u: URL) -> [String] {
    guard let d = try? Data(contentsOf: u), d.count < 4_000_000 else { return [] }
    if let p = try? PropertyListSerialization.propertyList(from: d, format: nil) {
        var out: [String] = []
        func go(_ x: Any) { if let s = x as? String { out.append(s) } else if let a = x as? [Any] { a.forEach(go) } else if let m = x as? [String: Any] { if let en = m["en"], u.pathExtension == "loctable" { go(en) } else { m.values.forEach(go) } } }
        go(p); return out
    }
    // A compiled interface file that is not a property list: its readable runs.
    return d.split { $0 < 32 || $0 == 127 }.compactMap { $0.count > 2 && $0.count < 80 ? String(bytes: $0, encoding: .utf8) : nil }
}
func scan() -> [AppInfo] {
    var out: [AppInfo] = []; let fm = FileManager.default
    for dir in ["/System/Applications", "/System/Applications/Utilities", "/Applications", "/Applications/Utilities"] {
        for n in ((try? fm.contentsOfDirectory(atPath: dir)) ?? []).sorted() where n.hasSuffix(".app") {
            let path = dir + "/" + n, info = NSDictionary(contentsOfFile: path + "/Contents/Info.plist") as? [String: Any] ?? [:]
            var ext: Set<String> = [], w: Set<String> = []
            let name = String(n.dropLast(4)); w.formUnion(words(name))
            for d in info["CFBundleDocumentTypes"] as? [[String: Any]] ?? [] {
                (d["CFBundleTypeExtensions"] as? [String] ?? []).forEach { if $0 != "*" { ext.insert($0.lowercased()) } }
                (d["LSItemContentTypes"] as? [String] ?? []).forEach { ext.insert($0.lowercased()) }
                w.formUnion(words(d["CFBundleTypeName"] as? String ?? ""))
            }
            let res = URL(fileURLWithPath: path + "/Contents/Resources")
            var files: [URL] = []
            for sub in ["", "Base.lproj", "en.lproj", "English.lproj"] {
                for f in (try? fm.contentsOfDirectory(at: sub.isEmpty ? res : res.appendingPathComponent(sub), includingPropertiesForKeys: nil)) ?? [] {
                    if ["strings", "loctable"].contains(f.pathExtension) { files.append(f) }
                    else if f.pathExtension == "nib" { var isDir: ObjCBool = false; _ = fm.fileExists(atPath: f.path, isDirectory: &isDir); files.append(isDir.boolValue ? f.appendingPathComponent("keyedobjects.nib") : f) }
                }
            }
            for f in files.prefix(60) { for s in strings(f) where s.count < 80 { w.formUnion(words(s)) } }
            out.append(AppInfo(name: name, path: path, ext: ext.sorted(), words: w.sorted()))
        }
    }
    return out
}
func choose(_ catalogue: [AppInfo], _ req: [String: Any]) -> (String, AppInfo?, [String]) {
    let ask = req["words"] as! [String]; let e = req["ext"] as? String
    let uti = e.flatMap { UTType(filenameExtension: $0)?.identifier.lowercased() }
    let scored = catalogue.map { a -> (Int, AppInfo) in
        var s = ask.filter { a.words.contains($0) }.count
        if let e = e, a.ext.contains(e) || (uti != nil && a.ext.contains(uti!)) { s += 4 }
        return (s, a)
    }.sorted { $0.0 > $1.0 }
    let top = scored.prefix(3).map { "\($0.1.name)=\($0.0)" }
    if scored.isEmpty || scored[0].0 < 2 { return ("none", nil, top) }
    if scored.count > 1 && scored[1].0 == scored[0].0 { return ("ambiguous", nil, top) }
    return (scored[0].1.name, scored[0].1, top)
}
func closedMode(_ all: [String: Any], _ reps: Int) {
    let reqs = (all["closed"] as! [String: Any])["mac"] as! [[String: Any]]
    let t0 = now(); let catalogue = scan(); let build = now() - t0
    let file = WORK + "catalogue.json"; try? FileManager.default.createDirectory(atPath: WORK, withIntermediateDirectories: true)
    let data = try! JSONEncoder().encode(catalogue); try! data.write(to: URL(fileURLWithPath: file))
    result = ["system": "macos", "mode": "closed", "apps": catalogue.count, "catalogue_build_ms": build, "catalogue_bytes": data.count, "installed": catalogue.map { $0.name }]
    print("catalogue", catalogue.count, "apps", Int(build), "ms", data.count, "bytes")
    for rep in 0..<reps { for (i, req) in reqs.enumerated() { for arm in (rep % 2 == 0 ? ["live", "map"] : ["map", "live"]) {
        let expect = req["expect"] as! String
        watch.begin(); let t = now()
        let cat = arm == "live" ? scan() : (try! JSONDecoder().decode([AppInfo].self, from: Data(contentsOf: URL(fileURLWithPath: file))))
        let (said, app, top) = choose(cat, req); let nameMs = now() - t
        var row: [String: Any] = ["request": i, "arm": arm, "rep": rep, "expected": expect, "named": said, "name_ms": nameMs, "top": top]
        row["naming"] = said == expect ? "right" : said == "none" || said == "ambiguous" ? "refused" : "wrong"
        // Then open what was named and find the live control. Once per request and arm is enough: the finding is the same live look.
        if let a = app, said == expect, let control = req["control"] as? String {
            let bundle = Bundle(path: a.path)?.bundleIdentifier ?? ""
            for r in NSRunningApplication.runningApplications(withBundleIdentifier: bundle) { kill(r.processIdentifier, SIGKILL) }
            nap(300); let t1 = now(); sh("/usr/bin/open", ["-g", "-a", a.path]); var found = false, pid: pid_t = 0; let end = now() + 25000
            while now() < end && !found {
                if pid == 0 { pid = NSRunningApplication.runningApplications(withBundleIdentifier: bundle).first?.processIdentifier ?? 0 }
                if pid != 0 { let el = AXUIElementCreateApplication(pid); AXUIElementSetMessagingTimeout(el, 3); found = search(el, "menu", [control], min(end, now() + 8000)) != nil }
                if !found { nap(200); if pid != 0 && now() - t1 > 10000 { break } }
            }
            row["control"] = control; row["control_found"] = found; row["open_find_ms"] = now() - t1
            for r in NSRunningApplication.runningApplications(withBundleIdentifier: bundle) { kill(r.processIdentifier, SIGKILL) }
        }
        for (k, v) in watch.end() { row[k] = v }
        rows.append(row); save(); print(rep, i, arm, row["naming"]!, said, Int(nameMs), row["control_found"] ?? "")
    } } }
}

// ---------------------------------------------------------------- idle cost
func usage() -> (cpu: Double, bytes: Int) {
    var r = rusage(); getrusage(RUSAGE_SELF, &r)
    let cpu = Double(r.ru_utime.tv_sec + r.ru_stime.tv_sec) * 1000 + Double(r.ru_utime.tv_usec + r.ru_stime.tv_usec) / 1000
    var info = task_vm_info_data_t(); var count = mach_msg_type_number_t(MemoryLayout<task_vm_info_data_t>.size / MemoryLayout<natural_t>.size)
    _ = withUnsafeMutablePointer(to: &info) { $0.withMemoryRebound(to: integer_t.self, capacity: Int(count)) { task_info(mach_task_self_, task_flavor_t(TASK_VM_INFO), $0, &count) } }
    return (cpu, Int(info.phys_footprint))
}
/// A process that holds nothing, the stored map, or a live picture with its element handles, then sits for 20 s.
func holdMode(_ all: [String: Any], _ key: String, _ what: String, _ file: String, _ pid: pid_t) {
    var keep: [Any] = []
    if what == "map" { keep.append(try! JSONDecoder().decode([Entry].self, from: Data(contentsOf: URL(fileURLWithPath: file)))) }
    if what == "picture" { var held: [Hit] = []; crawl(AXUIElementCreateApplication(pid), target(all, key).surface) { h in held.append(h); return true }; keep.append(held) }
    nap(3000); let a = usage(); nap(20000); let b = usage()
    print("HOLD {\"what\":\"\(what)\",\"cpu_ms_in_20s\":\(b.cpu - a.cpu),\"footprint_bytes\":\(b.bytes),\"items\":\(keep.count)}")
}
func idleMode(_ all: [String: Any], _ key: String) {
    let t = target(all, key)
    result = ["system": "macos", "mode": "idle", "app": key]
    let (saved, info) = learn(t, t.tasks[0]); result["setup"] = info
    let file = WORK + "map.json"; try! JSONEncoder().encode(saved.map).write(to: URL(fileURLWithPath: file))
    t.reset(t.tasks[0].id, 0); guard let (_, pid) = t.start() else { return }
    for rep in 0..<3 { for what in ["nothing", "map", "picture"] {
        let o = sh(CommandLine.arguments[0], ["hold", out, CommandLine.arguments[3], key, what, file, String(pid)], limit: 60)
        if let line = o.split(separator: "\n").first(where: { $0.hasPrefix("HOLD ") }), var j = try? JSONSerialization.jsonObject(with: Data(line.dropFirst(5).utf8)) as? [String: Any] {
            j["rep"] = rep; rows.append(j); save(); print(j)
        }
    } }
    t.kill_()
}

// ---------------------------------------------------------------- Electron: default against the documented switch
func exposureMode(_ all: [String: Any], _ reps: Int) {
    let t = target(all, "fixture"); result = ["system": "macos", "mode": "exposure"]
    for rep in 0..<reps { for expose in (rep % 2 == 0 ? [false, true] : [true, false]) {
        t.kill_(); t.reset("archive", rep)
        guard let (app, pid) = t.start(expose: expose) else { rows.append(["rep": rep, "switch": expose, "error": "did not start"]); continue }
        var row: [String: Any] = ["rep": rep, "switch": expose]
        watch.begin(); let t0 = now(); var found = false
        while now() < t0 + 6000 && !found { found = search(app, "window", ["Archive report"], now() + 3000) != nil; if !found { nap(200) } }
        row["found"] = found; row["find_ms"] = now() - t0
        var n = 0; crawl(app, "window") { h in if h.root != "bar" { n += 1 }; return true }; row["named_controls_in_windows"] = n
        for (k, v) in watch.end() { row[k] = v }
        row["app_rss_kb"] = sh("/bin/ps", ["-o", "rss=", "-g", String(getpgid(pid))]).split(separator: "\n").compactMap { Int($0.trimmingCharacters(in: .whitespaces)) }.reduce(0, +)
        rows.append(row); save(); print(row)
    } }
    t.kill_()
}

// ---------------------------------------------------------------- main
let argv = CommandLine.arguments
guard argv.count > 3 else { print("usage: ms MODE OUT TARGETS …"); exit(2) }
guard AXIsProcessTrusted() else { print("WALL: no accessibility permission"); exit(3) }
out = argv[2]; let ALL = targets(argv[3])
if argv[1] == "hold" { holdMode(ALL, argv[4], argv[5], argv[6], pid_t(argv[7])!); exit(0) }
DispatchQueue.global(qos: .userInitiated).async {
    switch argv[1] {
    case "task": taskMode(ALL, argv[4], argv[5], argv[6], Int(argv[7])!)
    case "closed": closedMode(ALL, Int(argv[4])!)
    case "idle": idleMode(ALL, argv[4])
    case "exposure": exposureMode(ALL, Int(argv[4])!)
    default: exit(2)
    }
    save(); exit(0)
}
let timer = Timer(timeInterval: 0.002, repeats: true) { _ in watch.tick() }
RunLoop.main.add(timer, forMode: .common)
RunLoop.main.run()
