// Adds one line to a file that TextEdit may have open, with unsaved text in it.   doc settle PATH | add PATH LINE | shows PATH | draft PATH TEXT | front PATH
//
// settle  asks the system for a coordinated read of that one path. An application that has the file open with unsaved text saves it first
// add     a coordinated write. By itself it did not make TextEdit save its draft: the file got the line and the window kept the older text
// shows   the text in the window that has this very path open, through Accessibility. "no window" when there is none
// No window, tab or focus is touched by these three. settle and add print nothing when it worked, else why not
// draft, type and front are for the test only: insert unsaved text at once, type it with real key events, bring a document forward
import AppKit
import ApplicationServices
let a = CommandLine.arguments, u = URL(fileURLWithPath: a[2]), text = a.count > 3 ? a[3] : ""
func get(_ e: AXUIElement, _ k: String) -> AnyObject? { var v: AnyObject?; return AXUIElementCopyAttributeValue(e, k as CFString, &v) == .success ? v : nil }
func area(_ e: AXUIElement, _ d: Int = 6) -> AXUIElement? { if get(e, kAXRoleAttribute) as? String == kAXTextAreaRole { return e }; if d == 0 { return nil }; for k in get(e, kAXChildrenAttribute) as? [AXUIElement] ?? [] { if let x = area(k, d - 1) { return x } }; return nil }
func window() -> (NSRunningApplication, AXUIElement)? {
    for r in NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.TextEdit") {
        for w in get(AXUIElementCreateApplication(r.processIdentifier), kAXWindowsAttribute) as? [AXUIElement] ?? [] {
            if let d = get(w, kAXDocumentAttribute) as? String, let p = URL(string: d), p.resolvingSymlinksInPath().path == u.resolvingSymlinksInPath().path { return (r, w) }
        }
    }
    return nil
}
switch a[1] {
case "settle":
    var e: NSError?, seen = false
    let c = NSFileCoordinator(filePresenter: nil); DispatchQueue.global().asyncAfter(deadline: .now() + 10) { c.cancel() }
    c.coordinate(readingItemAt: u, options: [], error: &e) { x in seen = (try? Data(contentsOf: x)) != nil }
    print(seen ? "" : "the application holding the document did not let go of it", terminator: "")
case "add":
    guard FileManager.default.fileExists(atPath: u.path) else { print("the document is gone"); exit(0) }
    var said = "the system did not give access to it", e: NSError?
    let c = NSFileCoordinator(filePresenter: nil); DispatchQueue.global().asyncAfter(deadline: .now() + 10) { c.cancel() }
    c.coordinate(writingItemAt: u, options: .forMerging, error: &e) { x in
        func lines() -> [String]? { (try? String(contentsOf: x, encoding: .utf8))?.components(separatedBy: "\n") }
        guard let now = lines(), let h = try? FileHandle(forWritingTo: x) else { said = "the document cannot be opened"; return }
        if now.contains(text) { said = ""; return }
        // Added at the end of what is there now, never written back from an earlier reading.
        h.seekToEndOfFile(); h.write(((now.last == "" ? "" : "\n") + text + "\n").data(using: .utf8)!); h.synchronizeFile(); h.closeFile()
        said = lines()?.contains(text) == true ? "" : "it was written, and another program replaced the file"
    }
    print(e == nil ? said : "the application holding the document did not let go of it (\(e!.code))", terminator: "")
case "draft":
    guard let (_, w) = window(), let t = area(w), let v = get(t, kAXValueAttribute) as? String else { print("no window"); exit(1) }
    exit(AXUIElementSetAttributeValue(t, kAXValueAttribute as CFString, (v + text) as CFString) == .success ? 0 : 1)
case "shows": print(window().flatMap { area($0.1) }.flatMap { get($0, kAXValueAttribute) as? String } ?? "no window", terminator: "")
case "type":
    // As a person does: the document in front, the caret at the end, real key events.
    guard let (r, w) = window(), let t = area(w), let v = get(t, kAXValueAttribute) as? String else { print("no window"); exit(1) }
    AXUIElementPerformAction(w, kAXRaiseAction as CFString); r.activate(); usleep(500_000)
    var end = CFRange(location: (v as NSString).length, length: 0); AXUIElementSetAttributeValue(t, kAXSelectedTextRangeAttribute as CFString, AXValueCreate(.cfRange, &end)!)
    for c in text { for down in [true, false] { let e = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: down)!; var u = Array(String(c).utf16); e.keyboardSetUnicodeString(stringLength: u.count, unicodeString: &u); e.post(tap: .cghidEventTap); usleep(8_000) } }
    usleep(300_000)
default: if let (r, w) = window() { AXUIElementPerformAction(w, kAXRaiseAction as CFString); r.activate() } else { exit(1) }
}
