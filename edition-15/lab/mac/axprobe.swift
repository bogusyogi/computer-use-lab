// Read-only probe for the disposable guest: is this process trusted, and what does TextEdit expose?
import AppKit
import ApplicationServices
func get(_ e:AXUIElement,_ a:String)->Any?{var v:CFTypeRef?;return AXUIElementCopyAttributeValue(e,a as CFString,&v) == .success ? v:nil}
func names(_ e:AXUIElement)->[String]{var v:CFArray?;AXUIElementCopyAttributeNames(e,&v);return v as? [String] ?? []}
func acts(_ e:AXUIElement)->[String]{var v:CFArray?;AXUIElementCopyActionNames(e,&v);return v as? [String] ?? []}
func dump(_ e:AXUIElement,_ d:Int){
  var line=String(repeating:"  ",count:d)
  for a in names(e) where !["AXChildren","AXParent","AXWindow","AXTopLevelUIElement","AXChildrenInNavigationOrder"].contains(a){
    var s:DarwinBoolean=false;AXUIElementIsAttributeSettable(e,a as CFString,&s)
    if let v=get(e,a){line+=" \(a)\(s.boolValue ? "*":"")=\(String(describing:v).replacingOccurrences(of:"\n",with:"\\n").prefix(60))"}}
  print(line,"actions:",acts(e))
  if d<4{for c in get(e,"AXChildren") as? [AXUIElement] ?? []{dump(c,d+1)}}
}
print("trusted",AXIsProcessTrusted())
guard let app=NSRunningApplication.runningApplications(withBundleIdentifier:"com.apple.TextEdit").first else{print("TextEdit not running");exit(2)}
let root=AXUIElementCreateApplication(app.processIdentifier)
print("pid",app.processIdentifier,"attrs",names(root))
for w in get(root,"AXWindows") as? [AXUIElement] ?? []{dump(w,0)}
