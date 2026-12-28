// Apple's built-in text reader over the same pictures.   vision DIR OUT
import AppKit
import Vision
let dir = CommandLine.arguments[1]
let S = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: dir + "/screens.json"))) as! [[String: Any]]
var rows: [[String: Any]] = []
for s in S {
    let i = s["i"] as! Int, u = URL(fileURLWithPath: dir + String(format: "/%03d@2.png", i))
    let c = NSImage(contentsOf: u)!.cgImage(forProposedRect: nil, context: nil, hints: nil)!, t = Date()
    let q = VNRecognizeTextRequest(); q.recognitionLevel = .accurate; q.usesLanguageCorrection = false; q.recognitionLanguages = ["en-US"]
    try! VNImageRequestHandler(cgImage: c).perform([q])
    let lines = (q.results ?? []).compactMap { o -> [String: Any]? in
        guard let x = o.topCandidates(1).first else { return nil }
        return ["text": x.string, "conf": 100 * Double(x.confidence), "x": o.boundingBox.midX * 900, "y": (1 - o.boundingBox.midY) * 600]
    }
    rows.append(["i": i, "lines": lines, "ms": Int(Date().timeIntervalSince(t) * 1000)])
}
try! JSONSerialization.data(withJSONObject: ["reader": "apple", "rows": rows]).write(to: URL(fileURLWithPath: CommandLine.arguments[2]))
