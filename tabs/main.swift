// Two TextEdit documents as tabs of one window. Save the first while something else changes the tab.   tabs OUTPUT COHORT REPEATS
//
// window  checks that the window is the right one, finds File > Save and presses it. Both tabs are in the right window
// doc     the same, but reads which document the window shows
// held    finds the menu item first, then reads the document and presses at once. The smallest gap this route has
// file    does not press anything. It writes the text into the file through the system's file coordination, for the one path it was given
// asked   does not press anything either. It asks the system for a coordinated read of the one file. An application that holds unsaved
//         changes to that file is told to write them first. So the application saves its own document, named by its path
// The other tab is chosen by a second thread, at the last moment (late) or at a random one (random), or never (calm).
import AppKit
import ApplicationServices
typealias El = AXUIElement
setbuf(stdout, nil)
func get(_ e: El, _ a: String) -> AnyObject? { var v: AnyObject?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil }
func kids(_ e: El) -> [El] { get(e, kAXChildrenAttribute) as? [El] ?? [] }
func str(_ e: El, _ a: String) -> String { get(e, a) as? String ?? "" }
func now() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1e6 }
func nap(_ ms: Double) { usleep(UInt32(ms * 1000)) }
func press(_ e: El) -> Bool { AXUIElementPerformAction(e, kAXPressAction as CFString) == .success }
func find(_ e: El, _ role: String, _ depth: Int = 7) -> [El] { (str(e, kAXRoleAttribute) == role ? [e] : []) + (depth == 0 ? [] : kids(e).flatMap { find($0, role, depth - 1) }) }
@discardableResult func sh(_ c: String, _ a: [String]) -> Int32 { let p = Process(); p.executableURL = URL(fileURLWithPath: c); p.arguments = a; p.standardOutput = Pipe(); p.standardError = Pipe(); try? p.run(); p.waitUntilExit(); return p.terminationStatus }
let dir = URL(fileURLWithPath: NSTemporaryDirectory()).resolvingSymlinksInPath().path + "/tabs"
func path(_ d: String) -> String { "\(dir)/\(d)/same.txt" }
func read(_ d: String) -> String { (try? String(contentsOfFile: path(d), encoding: .utf8)) ?? "" }
struct Scene { let app: El; let win: El; let tabs: [String: El] }
func shown(_ w: El) -> String { URL(string: str(w, kAXDocumentAttribute))?.path ?? "" }
func setup() throws -> Scene {
    struct Bad: Error, CustomStringConvertible { let description: String }
    sh("/usr/bin/killall", ["-9", "TextEdit"]); nap(500)
    for (d, t) in [("a", "one"), ("b", "two")] { try FileManager.default.createDirectory(atPath: "\(dir)/\(d)", withIntermediateDirectories: true); try t.write(toFile: path(d), atomically: true, encoding: .utf8) }
    sh("/usr/bin/open", ["-a", "TextEdit", path("a")]); nap(2500); sh("/usr/bin/open", ["-a", "TextEdit", path("b")]); nap(1800)
    guard let r = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.TextEdit").first else { throw Bad(description: "no TextEdit") }
    let app = AXUIElementCreateApplication(r.processIdentifier)
    r.activate(); nap(400)
    // The preference for tabs is not followed for files opened this way, so the two windows are joined by the application's own command.
    if (get(app, kAXWindowsAttribute) as? [El] ?? []).count == 2 { guard let m = menu(app, "Window", ["Merge All Windows"]), press(m) else { throw Bad(description: "could not merge") }; nap(1200) }
    guard let w = get(app, kAXMainWindowAttribute) else { throw Bad(description: "no main window") }
    let win = w as! El, radios = find(win, kAXTabGroupRole).flatMap { find($0, kAXRadioButtonRole, 2) }
    guard radios.count == 2 else { throw Bad(description: "\(radios.count) tabs, \((get(app, kAXWindowsAttribute) as? [El] ?? []).count) windows") }
    // Which tab is which is learned by choosing it. Each gets an unsaved draft, so a wrong save shows.
    var tabs: [String: El] = [:]
    for t in radios {
        _ = press(t); nap(350)
        let m = get(app, kAXMainWindowAttribute) as! El, d = shown(m).hasSuffix("/a/same.txt") ? "a" : "b"
        guard let area = find(m, kAXTextAreaRole).first else { throw Bad(description: "no text") }
        AXUIElementSetAttributeValue(area, kAXValueAttribute as CFString, "draft \(d)" as CFString); tabs[d] = t; nap(200)
    }
    guard tabs.count == 2 else { throw Bad(description: "both tabs show one document") }
    // The tab strip is rebuilt when the tab changes, so the live one is asked for again.
    _ = press(tabs["a"]!); nap(400)
    return Scene(app: app, win: get(app, kAXMainWindowAttribute) as! El, tabs: tabs)
}
func menu(_ app: El, _ top: String, _ names: [String]) -> El? {
    guard let bar = get(app, kAXMenuBarAttribute) else { return nil }
    return kids(bar as! El).first { str($0, kAXTitleAttribute) == top }.flatMap { kids($0).first }.flatMap { kids($0).first { names.contains(str($0, kAXTitleAttribute)) } }
}
func item(_ app: El) -> El? { menu(app, "File", ["Save", "Save…"]) }
func trial(_ arm: String, _ when: String, _ rep: Int) -> [String: Any] {
    do {
        let s = try setup(); guard shown(s.win).hasSuffix("/a/same.txt") else { return ["result": "error", "note": "the wanted tab is not in front"] }
        let other = find(s.win, kAXTabGroupRole).flatMap { find($0, kAXRadioButtonRole, 2) }.first { (get($0, kAXValueAttribute) as? Int) == 0 } ?? s.tabs["b"]!
        let gate = DispatchSemaphore(value: 0), group = DispatchGroup(); var switched = 0.0
        if when != "calm" { DispatchQueue.global(qos: .userInteractive).async(group: group) { gate.wait(); if when == "random" { nap(Double((rep * 37) % 100)) }; _ = press(other); switched = now() } }
        var gap = 0.0, said = "pressed"; let t = now()
        func late() { if when == "late" { gate.signal(); group.wait() } }
        if when == "random" { gate.signal() }
        func right() -> Bool { (get(s.app, kAXMainWindowAttribute) as! El?).map { shown($0).hasSuffix("/tabs/a/same.txt") } ?? false }
        switch arm {
        case "window", "doc":
            let ok = arm == "window" ? get(s.app, kAXMainWindowAttribute) != nil : right()
            let g = now(); late(); guard let i = item(s.app) else { return ["result": "error", "note": "no Save"] }
            if ok { said = press(i) ? "pressed" : "press failed"; gap = now() - g } else { said = "held" }
        case "held":
            guard let i = item(s.app) else { return ["result": "error", "note": "no Save"] }
            let ok = right(), g = now(); late()
            if ok { said = press(i) ? "pressed" : "press failed"; gap = now() - g } else { said = "held" }
        case "asked":
            let u = URL(fileURLWithPath: path("a")); var e: NSError?, seen = ""; let g = now(); late()
            let c = NSFileCoordinator(filePresenter: nil); DispatchQueue.global().asyncAfter(deadline: .now() + 10) { c.cancel() }
            c.coordinate(readingItemAt: u, options: [], error: &e) { x in seen = (try? String(contentsOf: x, encoding: .utf8)) ?? "?" }
            said = e == nil ? "read \(seen)" : "refused \(e!.code)"; gap = now() - g
        default:
            // The text comes from the caller, as in any job that has just produced it. Nothing on the screen is asked.
            let u = URL(fileURLWithPath: path("a")), before = read("a"); var e: NSError?, wrote = false; let g = now(); late()
            NSFileCoordinator(filePresenter: nil).coordinate(writingItemAt: u, options: .forReplacing, error: &e) { x in
                if read("a") == before { wrote = (try? "draft a".write(to: x, atomically: true, encoding: .utf8)) != nil }
            }
            said = wrote ? "wrote" : "held"; gap = now() - g
        }
        let ms = now() - t
        if when == "random" { gate.signal() }
        group.wait(); nap(900)
        let a = read("a"), b = read("b"), m = get(s.app, kAXMainWindowAttribute) as! El?, onScreen = m.flatMap { find($0, kAXTextAreaRole).first }.map { str($0, kAXValueAttribute) } ?? ""
        let r = b != "two" ? "wrong_document" : a == "draft a" ? "saved" : "nothing"
        return ["result": r, "said": said, "ms": ms, "gap_ms": gap, "switched_after_ms": switched == 0 ? -1 : switched - t, "note": "a=\(a) b=\(b) shows=\(onScreen.prefix(20)) sheets=\(m.map { find($0, kAXSheetRole, 2).count } ?? 0)"]
    } catch { return ["result": "error", "note": "\(error)"] }
}
let arg = CommandLine.arguments; var rows: [[String: Any]] = []
guard AXIsProcessTrusted() else { print("no accessibility permission"); exit(2) }
sh("/usr/bin/defaults", ["write", "com.apple.TextEdit", "AppleWindowTabbingMode", "-string", "always"]); sh("/usr/bin/defaults", ["write", "com.apple.TextEdit", "RichText", "-bool", "false"])
for rep in 0..<Int(arg[3])! { for when in ["calm", "late", "random"] { for arm in ["window", "doc", "held", "file", "asked"] {
    var r = trial(arm, when, rep); r["arm"] = arm; r["when"] = when; r["rep"] = rep; rows.append(r)
    if rep == 0 { print(when, arm, r) }
    try! JSONSerialization.data(withJSONObject: ["cohort": arg[2], "os": ProcessInfo.processInfo.operatingSystemVersionString, "rows": rows]).write(to: URL(fileURLWithPath: arg[1]))
} } }
sh("/usr/bin/killall", ["-9", "TextEdit"])
for when in ["calm", "late", "random"] { for arm in ["window", "doc", "held", "file", "asked"] {
    let x = rows.filter { $0["arm"] as! String == arm && $0["when"] as! String == when }, g = x.compactMap { $0["gap_ms"] as? Double }.sorted()
    print(when, arm, Dictionary(grouping: x, by: { $0["result"] as! String }).mapValues { $0.count }, "gap ms", g.isEmpty ? -1 : (g[g.count / 2] * 100).rounded() / 100)
} }
// Could the document be named instead of the window? The scripting route asks for a permission only a person can give.
let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/osascript"); p.arguments = ["-e", "with timeout of 15 seconds", "-e", "tell application \"TextEdit\" to get path of every document", "-e", "end timeout"]; let o = Pipe(); p.standardOutput = o; p.standardError = o
try? p.run(); DispatchQueue.global().asyncAfter(deadline: .now() + 25) { p.terminate() }; print("scripting:", String(decoding: o.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self).prefix(300))
