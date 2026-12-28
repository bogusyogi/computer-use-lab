// Does knowing a real Mac application beforehand help?   macmap OUTPUT COHORT REPEATS [survey]      Disposable GitHub Mac only.
//
// fresh  reads the whole menu tree before every step
// warm   reads it once per running application and keeps it. A held item must still carry its name before it is pressed
// saved  warm, plus routes by name on disk, bound to one application build. Only the levels on the route are read
// trust  control: presses the item at the stored position without looking at its name
// The job is real: TextEdit turns a document into upper case and saves it. Only the file on disk says whether it happened.
import AppKit
import ApplicationServices
typealias El = AXUIElement
var reads = 0
setbuf(stdout, nil)
/// Reading stops here. An application that answers slowly must not hold up the rest.
var deadline = Double.infinity
func get(_ e: El, _ a: String) -> AnyObject? { reads += 1; var v: AnyObject?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil }
func kids(_ e: El) -> [El] { now() > deadline ? [] : get(e, kAXChildrenAttribute) as? [El] ?? [] }
func name(_ e: El) -> String { get(e, kAXTitleAttribute) as? String ?? "" }
func now() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1e6 }
func nap(_ ms: Int) { usleep(UInt32(ms) * 1000) }
struct Item { let e: El; let path: [String]; let place: [Int] }
/// Every menu item, with its path by name and by position. A menu sits between an item and its children.
func tree(_ app: El) -> [Item] {
    var out: [Item] = []
    func go(_ e: El, _ path: [String], _ place: [Int]) {
        for (i, k) in kids(e).enumerated() {
            let n = name(k); if n.isEmpty { continue }
            out.append(Item(e: k, path: path + [n], place: place + [i]))
            if path.count < 3, let m = kids(k).first { go(m, path + [n], place + [i]) }
        }
    }
    if let bar = get(app, kAXMenuBarAttribute) { go(bar as! El, [], []) }
    return out
}
func walk(_ app: El, _ step: (Int, [El]) -> El?, _ depth: Int) -> El? {
    guard let bar = get(app, kAXMenuBarAttribute) else { return nil }
    var level = kids(bar as! El)
    for i in 0..<depth {
        guard let e = step(i, level) else { return nil }
        if i == depth - 1 { return e }
        guard let m = kids(e).first else { return nil }
        level = kids(m)
    }
    return nil
}
func byName(_ app: El, _ path: [String]) -> El? { walk(app, { i, l in let h = l.filter { name($0) == path[i] }; return h.count == 1 ? h[0] : nil }, path.count) }
func byPlace(_ app: El, _ place: [Int]) -> El? { walk(app, { i, l in place[i] < l.count ? l[place[i]] : nil }, place.count) }
func press(_ e: El) -> Bool { AXUIElementPerformAction(e, kAXPressAction as CFString) == .success }

@discardableResult func sh(_ c: String, _ a: [String]) -> String {
    let p = Process(); p.executableURL = URL(fileURLWithPath: c); p.arguments = a; let o = Pipe(); p.standardOutput = o; p.standardError = Pipe()
    guard (try? p.run()) != nil else { return "" }
    let stop = DispatchWorkItem { p.terminate() }; DispatchQueue.global().asyncAfter(deadline: .now() + 20, execute: stop); defer { stop.cancel() }
    let d = o.fileHandleForReading.readDataToEndOfFile(); p.waitUntilExit(); return String(decoding: d, as: UTF8.self)
}
struct Route { var build: String; var path: [String]; var place: [Int] }
let file = NSTemporaryDirectory() + "macmap/note.txt"
let id = "com.apple.TextEdit"
func text() -> String { (try? String(contentsOfFile: file, encoding: .utf8)) ?? "" }
func start(_ words: String) -> (El, NSRunningApplication)? {
    sh("/usr/bin/killall", ["-9", "TextEdit"]); nap(500)
    try? FileManager.default.createDirectory(atPath: (file as NSString).deletingLastPathComponent, withIntermediateDirectories: true)
    try? words.write(toFile: file, atomically: true, encoding: .utf8)
    sh("/usr/bin/open", ["-a", "TextEdit", file])
    let end = now() + 20000
    while now() < end {
        if let a = NSRunningApplication.runningApplications(withBundleIdentifier: id).first {
            let e = AXUIElementCreateApplication(a.processIdentifier)
            if let w = get(e, kAXWindowsAttribute) as? [El], w.count == 1, name(w[0]).hasPrefix("note"), get(e, kAXFocusedWindowAttribute) != nil { a.activate(); nap(600); return (e, a) }
        }
        nap(100)
    }
    return nil
}
func build(_ bundle: String) -> String {
    guard let u = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundle), let b = Bundle(url: u) else { return "?" }
    return b.infoDictionary?["CFBundleVersion"] as? String ?? "?"
}
let survey = CommandLine.arguments.count > 4
let STEPS = ["Select All", "Make Upper Case", "Save"]
var rows: [[String: Any]] = []
let arg = CommandLine.arguments, repeats = Int(arg[3])!
guard AXIsProcessTrusted() else { print("no accessibility permission"); exit(2) }

// What was learned beforehand, in a run of its own. Its cost is reported.
var learned: [String: Route] = [:]
var setup: [String: Any] = [:]
if !survey, let (e, _) = start("setup words") {
    reads = 0; let t = now(); let all = tree(e); let b = build(id)
    for s in STEPS { let h = all.filter { $0.path.last == s }; if h.count == 1 { learned[s] = Route(build: b, path: h[0].path, place: h[0].place) } }
    setup = ["ms": now() - t, "reads": reads, "items": all.count, "build": b, "routes": learned.mapValues { $0.path }]
}
print("setup", setup)
func run(_ arm: String, _ scene: String, _ rep: Int) -> [String: Any] {
    let words = "Alpha beta \(rep) Gamma"
    var routes = learned
    if scene == "new_build" { for k in routes.keys { routes[k]!.build = "older" } }
    // The stored route is out of date: by name it leads nowhere, by position it leads to the next item.
    if scene == "moved", var r = routes["Make Upper Case"] { r.path[r.path.count - 2] = "Text Case"; r.place[r.place.count - 1] += 1; routes["Make Upper Case"] = r }
    guard let first = start(words) else { return ["result": "error", "note": "TextEdit did not open"] }
    var e = first.0
    var held: [Item]? = arm == "fresh" || arm == "trust" ? nil : tree(e)
    if scene == "relaunch" { guard let again = start(words) else { return ["result": "error", "note": "no relaunch"] }; e = again.0; held = nil }
    let live = build(id); reads = 0; let t = now(); var said = "done", used = 0
    for s in STEPS {
        var item: El?
        if arm == "trust" { item = routes[s].flatMap { byPlace(e, $0.place) } }
        if arm == "saved", let r = routes[s], r.build == live { item = byName(e, r.path); if item != nil { used += 1 } }
        if item == nil && arm != "trust" {
            if arm == "fresh" || held == nil { held = tree(e) }
            var h = held!.filter { $0.path.last == s }
            if h.count == 1 && name(h[0].e) != s { held = tree(e); h = held!.filter { $0.path.last == s } }
            item = h.count == 1 ? h[0].e : nil
        }
        guard let x = item else { said = "no single \(s)"; break }
        if !press(x) { said = "press failed: \(s)"; break }
        nap(120)
    }
    let acted = now() - t; let end = now() + 3000
    while now() < end && text() == words { nap(10) }
    let whole = now() - t, got = text()
    let result = got == words.uppercased() ? "done" : got == words ? "nothing" : "wrong_effect"
    return ["result": result, "said": said, "ms": acted, "whole_ms": whole, "reads": reads, "routes_used": used, "note": got == words ? "" : got]
}
func save(_ reach: [[String: Any]]) {
    let o: [String: Any] = ["cohort": arg[2], "os": ProcessInfo.processInfo.operatingSystemVersionString, "setup": setup, "rows": rows, "reach": reach]
    try! JSONSerialization.data(withJSONObject: o).write(to: URL(fileURLWithPath: arg[1]))
}
var order: [(String, String, Int)] = []
for rep in 0..<(survey ? 0 : repeats) { order += ["same", "relaunch", "new_build", "moved"].flatMap { s in ["fresh", "warm", "saved", "trust"].map { (s, $0, rep) } }.shuffled() }
for (s, a, rep) in order { var r = run(a, s, rep); r["case"] = s; r["arm"] = a; r["rep"] = rep; rows.append(r); save([]) }
sh("/usr/bin/killall", ["-9", "TextEdit"])

// Read only, nothing is pressed: can three everyday targets in each application be found, and only once? Chosen before looking.
let TARGETS: [(String, [String])] = [
    ("com.apple.TextEdit", ["Save", "Make Upper Case", "Bold"]), ("com.apple.calculator", ["Scientific", "Copy", "Clear"]), ("com.apple.finder", ["New Folder", "Get Info", "Empty Trash…"]),
    ("com.apple.Safari", ["New Private Window", "Reload Page", "Show All History"]), ("com.apple.Notes", ["New Note", "New Folder", "Checklist"]), ("com.apple.reminders", ["New Reminder", "New List", "Print…"]),
    ("com.apple.iCal", ["New Event", "New Calendar", "Go to Today"]), ("com.apple.Preview", ["Export as PDF…", "Rotate Left", "Print…"]), ("com.apple.systempreferences", ["General", "Accessibility", "Network"]),
    ("com.apple.Terminal", ["New Window", "Clear to Start", "Find…"]), ("com.apple.Maps", ["New Window", "Zoom In", "Directions"]), ("com.apple.Music", ["New Playlist", "Next", "Shuffle"]),
    ("com.google.Chrome", ["New Tab", "Reload This Page", "Downloads"]), ("com.microsoft.VSCode", ["New Text File", "Command Palette...", "Split Editor"])]
var reach: [[String: Any]] = []
for (b, want) in survey ? TARGETS : [] {
    print("app", b)
    guard let u = NSWorkspace.shared.urlForApplication(withBundleIdentifier: b) else { reach.append(["app": b, "state": "not installed"]); continue }
    sh("/usr/bin/open", ["-g", u.path]); var pid: pid_t = 0; let end = now() + 25000
    while now() < end { if let a = NSRunningApplication.runningApplications(withBundleIdentifier: b).first, a.isFinishedLaunching { pid = a.processIdentifier; break }; nap(200) }
    if pid == 0 { reach.append(["app": b, "state": "did not start"]); continue }
    nap(4000); let e = AXUIElementCreateApplication(pid); AXUIElementSetMessagingTimeout(e, 2); reads = 0; let t = now(); deadline = t + 60000
    let menu = tree(e); let menuMs = now() - t, menuCut = now() > deadline; deadline = .infinity
    // The windows too, to a fixed limit. Reaching it means a single match proves nothing.
    var names: [String: Int] = [:], n = 0; var queue = (get(e, kAXWindowsAttribute) as? [El] ?? []); let stop = now() + 15000
    while !queue.isEmpty && n < 3000 && now() < stop {
        let x = queue.removeFirst(); n += 1
        for k in Set([name(x), get(x, kAXDescriptionAttribute) as? String ?? "", get(x, kAXValueAttribute) as? String ?? ""]) where !k.isEmpty { names[k, default: 0] += 1 }
        queue += kids(x)
    }
    let found = want.map { w -> [String: Any] in ["target": w, "menu": menu.filter { $0.path.last == w }.count, "window": names[w] ?? 0] }
    reach.append(["app": b, "build": build(b), "state": "read", "menu_items": menu.count, "menu_ms": menuMs, "menu_cut_short": menuCut, "window_nodes": n, "cut_short": !queue.isEmpty, "targets": found])
    print(reach.last!); save(reach)
    if b != "com.apple.finder" { kill(pid, SIGKILL) }
}
save(reach)
for s in ["same", "relaunch", "new_build", "moved"] { for a in ["fresh", "warm", "saved", "trust"] {
    let x = rows.filter { $0["case"] as! String == s && $0["arm"] as! String == a }
    let ms = x.compactMap { $0["ms"] as? Double }.sorted(), rd = x.compactMap { $0["reads"] as? Int }.sorted()
    let c = Dictionary(grouping: x, by: { $0["result"] as! String }).mapValues { $0.count }
    print(s, a, c, "median ms", ms.isEmpty ? 0 : Int(ms[ms.count / 2]), "reads", rd.isEmpty ? 0 : rd[rd.count / 2], x.first?["said"] ?? "", x.first?["note"] ?? "")
} }
