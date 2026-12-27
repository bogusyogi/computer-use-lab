// Disposable macOS fixture. It writes one line to DIR/log for each effect that reaches it, and obeys DIR/cmd.
import AppKit
let dir = CommandLine.arguments.last!
var seen: NSTextField!, effects = 0
func note(_ s: String) {
  if s != "key", seen != nil { effects += 1; seen.stringValue = String(effects) }
  let u = URL(fileURLWithPath: dir + "/log"); let d = (s + "\n").data(using: .utf8)!
  if let h = try? FileHandle(forWritingTo: u) { h.seekToEndOfFile(); h.write(d); try? h.close() } else { try? d.write(to: u) }
}
final class RowView: NSTableCellView {
  let label = NSTextField(labelWithString: ""), button = NSButton(title: "Open", target: nil, action: nil)
  override init(frame: NSRect) { super.init(frame: frame); label.frame = NSRect(x: 4, y: 2, width: 160, height: 20); button.frame = NSRect(x: 180, y: 0, width: 80, height: 24)
    button.target = self; button.action = #selector(open); addSubview(label); addSubview(button) }
  required init?(coder: NSCoder) { fatalError() }
  @objc func open() { note("open " + label.stringValue) }
}
final class App: NSObject, NSApplicationDelegate, NSTableViewDataSource, NSTableViewDelegate, NSTextViewDelegate {
  var names = (1...200).map { String(format: "Row %04d", $0) }, clock: NSTextField!, ticks = 0
  var win: NSWindow!, table = NSTableView(), text: NSTextView!, archive: NSButton!, last = ""
  func button(_ t: String, _ y: CGFloat, _ s: Selector?) -> NSButton { let b = NSButton(title: t, target: self, action: s); b.frame = NSRect(x: 330, y: y, width: 130, height: 28); win.contentView!.addSubview(b); return b }
  @objc func fast() { note("fast") }
  @objc func slow() { note("slow"); Thread.sleep(forTimeInterval: 8) }
  @objc func doArchive() { note(archive.title == "Archive" ? "archive" : "erase everything") }
  @objc func keep() { note("hide") }
  func applicationDidFinishLaunching(_ n: Notification) {
    win = NSWindow(contentRect: NSRect(x: 120, y: 160, width: 480, height: 420), styleMask: [.titled, .closable], backing: .buffered, defer: false); win.title = "Bench main"
    _ = button("Fast", 370, #selector(fast)); _ = button("Slow", 335, #selector(slow)); archive = button("Archive", 300, #selector(doArchive))
    let two = button("Hide", 265, #selector(keep)); two.setAccessibilityLabel("Keep"); _ = button("Dead", 230, nil)
    seen = NSTextField(string: "0"); seen.isEditable = false; seen.setAccessibilityLabel("Effects"); seen.frame = NSRect(x: 330, y: 204, width: 130, height: 22); win.contentView!.addSubview(seen)
    clock = NSTextField(labelWithString: "0 s"); clock.frame = NSRect(x: 330, y: 400, width: 100, height: 18); win.contentView!.addSubview(clock)
    let ts = NSScrollView(frame: NSRect(x: 330, y: 20, width: 130, height: 180)); text = NSTextView(frame: ts.bounds); text.delegate = self; ts.documentView = text; win.contentView!.addSubview(ts)
    let sc = NSScrollView(frame: NSRect(x: 10, y: 10, width: 300, height: 400)); let col = NSTableColumn(identifier: .init("c")); col.width = 280; table.addTableColumn(col); table.headerView = nil; table.rowHeight = 28
    table.dataSource = self; table.delegate = self; sc.documentView = table; sc.hasVerticalScroller = true; win.contentView!.addSubview(sc); table.reloadData()
    win.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
    Timer.scheduledTimer(withTimeInterval: 0.02, repeats: true) { _ in self.poll() }
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { try? "\(getpid())".write(toFile: dir + "/ready", atomically: true, encoding: .utf8) }
  }
  func numberOfRows(in t: NSTableView) -> Int { names.count }
  func tableView(_ t: NSTableView, viewFor c: NSTableColumn?, row: Int) -> NSView? {
    let id = NSUserInterfaceItemIdentifier("row"); let v = (t.makeView(withIdentifier: id, owner: nil) as? RowView) ?? { let r = RowView(frame: NSRect(x: 0, y: 0, width: 280, height: 26)); r.identifier = id; return r }()
    v.label.stringValue = names[row]; return v
  }
  func textDidChange(_ n: Notification) { note("key"); try? text.string.write(toFile: dir + "/text", atomically: true, encoding: .utf8) }
  func poll() {
    guard let c = try? String(contentsOfFile: dir + "/cmd", encoding: .utf8), c != last else { return }; last = c
    let p = c.split(separator: " ").map(String.init)
    switch p[1] { case "scroll": table.scrollRowToVisible(Int(p[2])!); case "shift": names.insert("New arrival", at: 0); names.removeLast(); table.reloadData(); case "tick": Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { _ in self.ticks += 1; self.clock.stringValue = "\(self.ticks) s" }; case "relabel": archive.title = "Erase"; case "focus": win.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true); win.makeFirstResponder(text); default: break }
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { try? p[0].write(toFile: dir + "/done", atomically: true, encoding: .utf8) }
  }
}
let app = NSApplication.shared; app.setActivationPolicy(.regular); let d = App(); app.delegate = d; app.run()
