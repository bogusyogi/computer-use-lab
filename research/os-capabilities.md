# OS capabilities for safer, faster, background agent actions (macOS 15-27, Windows 10/11, Server 2022/2025)

Researched 2026-12-28 from web sources only. Nothing was run, so **every test below is a proposal, not a result.**
Pages were read through a summarising fetch tool; check exact wording at the link before relying on it.
"UNVERIFIED" means I found no source that confirms the claim (memory or inference).

Failure codes used below:

- **F1** Save through the menu can hit the wrong TextEdit tab.
- **F2** Invoking a button in a background WPF app brings the app to the front.
- **F3** Gap between the last look and the native call.
- **F4** Posted keystrokes do not arrive in the WPF test app.
- **F5** Detecting that the human started using mouse or keyboard.

## 0. Read first

1. **Closing F3 needs the check and the act to be one request evaluated inside the target.** Candidates: Apple Events object specifiers (macOS), UIA remote operations (Windows, with limits), COM document objects (Office). Events, observers, caching and RuntimeId only narrow the gap.
2. **F2 has a documented one-line suspect:** UIA sets focus before Invoke and SetValue by default. `IUIAutomation2::put_AutoSetFocus(FALSE)` turns that off (C9).
3. **macOS 27.3 (released 2026-12-14) changed the permission the agent depends on.** The old Accessibility grant is split into "Accessibility" (entitled assistive technology) and "System & App Protection Override" (apps that control apps), with per-app choice and an "Ask First" option. Existing grants remain. See [release notes](https://developer.apple.com/documentation/macos-release-notes/macos-27_3-release-notes.md), [Apple news](https://developer.apple.com/news/?id=oqng0zjk), [support](https://support.apple.com/en-us/149699). Entitlement details were not yet published. UNVERIFIED how this affects AXPress or Apple Events in practice.
4. **UIA remote operations are not available on Windows 10 release builds.** The class was introduced in build 10.0.20348 ([docs](https://learn.microsoft.com/en-us/uwp/api/windows.ui.uiautomation.core.coreautomationremoteoperation?view=winrt-26100)).

## 1. What a free GitHub runner can and cannot do

| Fact | Source | Effect |
|---|---|---|
| macOS images pre-grant Accessibility, PostEvent and ScreenCapture to `/bin/bash` and a few others. ListenEvent is not configured. AppleEvents targets are only System Events, Finder, Terminal, Safari | [configure-tccdb-macos.sh](https://raw.githubusercontent.com/actions/runner-images/main/images/macos/scripts/build/configure-tccdb-macos.sh) (main branch; UNVERIFIED that each image matches) | AX tests run from bash. Apple Events to TextEdit need an extra TCC row |
| Writing that TCC row in a job changes a security setting on a throwaway VM | my inference | Owner's decision; UNVERIFIED that it still works on each image. macOS 27 blocks direct TCC database access ([enterprise notes](https://support.apple.com/en-us/148830)) |
| arm64 macOS runners have no nested virtualization | [GitHub docs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) | No VM tests on macos-15 |
| Windows runners run as administrator with UAC disabled | same | Admin APIs testable |
| x64 Windows runners give jobs a usable interactive desktop (community reports); ARM differs on foreground rights | [probe report](https://github.com/frandev94/shattered-islands/issues/26), [runner-images 14049](https://github.com/actions/runner-images/issues/14049) | UNVERIFIED for windows-2022 specifically. Add a probe step: session id, window station, SetForegroundWindow |
| macOS 27 runner image | only an `xcode-27` label seen | UNVERIFIED which OS it runs |
| No human on any runner | - | F5 positive case (real hardware input) cannot be tested there |

Runner column below: **Y** = expected to work unattended (UNVERIFIED until run), **P** = partly or needs setup, **N** = no.

## 2. macOS

### C1. Apple Events with object specifiers (AppleScript, JXA, raw AE)
- **Guarantee:** the specifier chain travels with the command and is resolved inside the target app when the command runs; a missing object is an error ([Cocoa Scripting](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ScriptableCocoaApplications/SApps_object_specifiers/SAppsObjectSpecifiers.html)). NSDocument handles the `save` command ([NSDocument](https://developer.apple.com/documentation/appkit/nsdocument.md)).
- **Not guaranteed:** that no user event is handled between resolution and save. The page read does not state the thread or ordering; "one event handled on the main thread" is UNVERIFIED. Also UNVERIFIED that the reply arrives only after the bytes are on disk.
- **Removes:** F1, F3. Addresses the document by path, independent of the selected tab or front window.
- **Permission:** Automation (per sender and target pair); hardened runtime needs `com.apple.security.automation.apple-events`; preflight with `AEDeterminePermissionToAutomateTarget`, which can block ([forum](https://developer.apple.com/forums/thread/666528)). Denial is -1743.
- **Runner:** P (TextEdit not pre-granted).
- **Test:** open a.txt and b.txt as two tabs, dirty both, select b, send `save (first document whose path is "<a>")`. Pass: only a changes on disk, tab selection and front app unchanged. Then close a and resend: must error and write nothing. TextEdit autosave can confound "b unchanged", so compare at once or use your own NSDocument app with autosave off.

### C2. NSFileCoordinator: coordinated read makes the owner save that URL
- **Guarantee:** unless `.withoutChanges` is given, the presenter's `savePresentedItemChanges` is called before the read proceeds ([withoutChanges](https://developer.apple.com/documentation/foundation/nsfilecoordinator/readingoptions/withoutchanges.md), [presenter method](https://developer.apple.com/documentation/foundation/nsfilepresenter/savepresenteditemchanges(completionhandler:).md)). NSDocument is a file presenter. Coordination works across processes.
- **Limits:** only cooperating presenters. UNVERIFIED for TextEdit. For apps without autosave-in-place the "save" may go to an autosave location, not the original (UNVERIFIED).
- **Removes:** F1, F3 for saving: no menu, no tab, no focus. The URL names the document.
- **Permission:** none beyond access to the file (UNVERIFIED on protected folders). No Automation, no Accessibility.
- **Runner:** Y (dirtying the document uses AX, pre-granted to bash).
- **Test:** same two-tab setup; a small helper does `coordinate(readingItemAt: a, options: [])` and reads inside the block. Pass: the read returns the new text of a; b's bytes unchanged.

### C3. NSDocument versions and conflict detection (NSFileVersion, FSEvents, file identity)
- **Guarantee:** NSFileVersion gives snapshots; you can add and restore versions ([docs](https://developer.apple.com/documentation/foundation/nsfileversion.md)).
- **Removes:** nothing is prevented. F1 and F3 become detectable and reversible: record hash and file id of every open document before the act, compare after.
- **Permission:** file access. **Runner:** Y.
- **Test:** force a wrong-document save; verify the check names the wrong file and restore returns the old bytes.

### C4. AXDocument and AXObserver
- **Guarantee:** AXDocument on a window gives the on-disk path, undefined for never-saved documents ([list thread](https://lists.apple.com/archives/applescript-users/2012/Feb/msg00112.html); no current Apple page found). Observer notifications are asynchronous and do not lock anything (UNVERIFIED wording, no doc page read).
- **Removes:** narrows F1/F3 (abort if a tab or focus notification arrived between look and press); cannot close it. A window id does not identify a document, as you found.
- **Permission:** Accessibility (see item 3 in section 0). **Runner:** Y.
- **Test:** switch tabs from a timer just before AXPress; count how often the notification is delivered before the press returns. Any late delivery proves it cannot be a guard.

### C5. Direct AX writes, and AX call limits
- **What:** set `kAXValue` or `kAXSelectedText` on a specific text element instead of synthesising keys; `AXUIElementSetMessagingTimeout` bounds hung targets ([list thread](https://lists.apple.com/archives/accessibility-dev/2010/Nov/msg00002.html)). I found no AX call that reads and acts in one step (UNVERIFIED that none exists).
- **Removes:** focus dependence of typing. Element reference stays bound to its element; UNVERIFIED after a tab switch.
- **Permission:** Accessibility. **Runner:** Y.
- **Test:** hold the text element of tab a, switch to tab b, write through the held reference. Record whether a, b or neither changes.

### C6. CGEventPostToPid (replacement for AXUIElementPostKeyboardEvent)
- **Guarantee:** posts to a process; the doc page has no description ([postToPid](https://developer.apple.com/documentation/coregraphics/cgevent/posttopid(_:).md)). `AXUIElementPostKeyboardEvent` is deprecated since 10.9 ([header](https://github.com/cdelouya/champ/blob/master/sdk/MacOSX10.9.sdk/System/Library/Frameworks/ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/Versions/A/Headers/AXUIElement.h)).
- **Limits:** targets a process, not a document or window. Reported to miss out-of-process views such as open/save panels ([issue](https://github.com/SSFSKIM/cua/issues/582)).
- **Removes:** background typing without front change (UNVERIFIED per app).
- **Permission:** PostEvent / device control. 27.3 fixed a missing activity indicator for CoreGraphics posting, so posting is within the new scheme.
- **Runner:** Y.
- **Test:** with another app front, post a Unicode string to TextEdit's pid; pass if the text appears and the front app never changes.

### C7. ScreenCaptureKit per window
- **Guarantee:** a `desktopIndependentWindow` filter keeps full content when occluded or off-screen; pauses when minimized ([WWDC22 10155](https://developer.apple.com/videos/play/wwdc2022/10155/)). `SCScreenshotManager` takes single frames from macOS 14 ([docs](https://developer.apple.com/documentation/screencapturekit/scscreenshotmanager.md)). Windows on another Space: one contrary report ([WebKit 331092](https://bugs.webkit.org/show_bug.cgi?id=331092)).
- **Removes:** "faster, background" looking. Does not close F3 (a frame is already old).
- **Permission:** Screen Recording. **Runner:** Y (pre-granted to bash).
- **Test:** cover, move off-screen, move to another Space, minimize; change the text each time and check the frame follows.

### C8. Commands into the app without UI: Shortcuts, App Intents, Services
- **Shortcuts CLI:** `shortcuts run/list` with `-i`, `-o`; exit 0 or 1; dialogs stall the command ([Apple guide](https://support.apple.com/guide/shortcuts-mac/apd455c82f02/mac)). It runs saved shortcuts; I found no CLI that runs a bare App Intent (UNVERIFIED that none exists). Creating a shortcut unattended: UNVERIFIED, likely needs UI.
- **App Intents Testing (macOS 27):** runs intents out of process by name for tests of your own app ([docs](https://developer.apple.com/documentation/appintentstesting.md)). UNVERIFIED for third-party apps.
- **Services:** `NSPerformService` runs a service on a pasteboard you supply ([docs](https://developer.apple.com/documentation/appkit/nsperformservice(_:_:).md)). It does not address another app's document. Low value.
- **Removes:** F1-F3 only where the app offers an intent that takes the document as a parameter.
- **Permission:** per action prompts (UNVERIFIED). **Runner:** P.
- **Test:** for each target app, list its intents in Shortcuts and check whether any takes a file.

## 3. Windows

### C9. `AutoSetFocus = FALSE`
- **Guarantee:** by default most action methods, including Invoke and SetValue, set focus to the element first; FALSE prevents that ([docs](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomation2-put_autosetfocus)). Windows 8+ and Server 2012+.
- **Does not stop** an app or framework from activating itself.
- **Removes:** F2, if the cause is UIA's focus step (UNVERIFIED). Evidence on WPF conflicts: one probe saw activation for WPF too ([probe](https://github.com/Valen-Team/open-skydive/pull/327)), another saw native UIA providers not steal ([PR](https://github.com/all3n2601/deskhand/pull/188)).
- **Permission:** none. **Runner:** Y.
- **Test:** WPF app in background; Invoke with TRUE and with FALSE; log `EVENT_SYSTEM_FOREGROUND` events. Pass: zero events with FALSE.

### C10. UIA remote operations
- **Guarantee:** a bytecode program runs in a VM, batching reads, branches and actions to avoid cross-process round trips ([docs](https://learn.microsoft.com/en-us/uwp/api/windows.ui.uiautomation.core.coreautomationremoteoperation?view=winrt-26100)). Action opcodes include InvokePatternInvoke, ValuePatternSetValue, TogglePatternToggle, LegacyIAccessiblePatternDoDefaultAction, VirtualizedItemPatternRealize ([enum](https://raw.githubusercontent.com/microsoft/Microsoft-UI-UIAutomation/main/src/UIAutomation/Microsoft.UI.UIAutomation/RemoteOperationInstructionEnumValuesArray.g.h)).
- **Atomicity is not a documented guarantee.** The AccessKit maintainer states that with COM threading on an STA UI thread an operation runs uninterrupted on that thread, and that **WPF does not use COM threading** ([discussion](https://github.com/AccessKit/accesskit/discussions/68)). There is also an interpreter iteration limit of unstated size.
- **WPF caveat:** `Invoke` only queues the click with `BeginInvoke` at Input priority ([source](https://raw.githubusercontent.com/dotnet/wpf/main/src/Microsoft.DotNet.Wpf/src/PresentationFramework/System/Windows/Automation/Peers/ButtonAutomationPeer.cs)). The handler runs later even from a remote operation.
- **Removes:** F3 for COM-threaded providers; narrows it elsewhere. Possibly F2 (UNVERIFIED whether a remote Invoke skips the client's focus step).
- **Permission:** none; same integrity rules as UIA. Windows 11, Server 2022+.
- **Runner:** Y (both Server images).
- **Test:** own provider that renames or swaps its button from a UI-thread timer; run "if Name == X then Invoke" 10,000 times both remotely and classically; count invocations of the wrong button. Repeat on WPF. Also log foreground events.

### C11. COM document objects (Office; Shell)
- **Guarantee:** an object reference names one document, so `doc.Save()` does not depend on the active tab or window (Office object model, UNVERIFIED here). Running instances register in the ROT and can be attached ([ROT](https://learn.microsoft.com/th-th/Windows/win32/com/registering-objects-in-the-rot)). Server-side or service automation of Office is unsupported ([KB](https://support.microsoft.com/en-us/help/257757)).
- **Removes:** F1-F4 for apps with an object model. Check-then-call is still two calls; the target of the call is fixed, though.
- **Permission:** same user and integrity level. **Runner:** N for Office (UNVERIFIED that images lack it), Y for Shell objects.
- **Test:** two Word documents, activate B, call Save on A's object; only A changes.

### C12. ValuePattern, TextPattern, LegacyIAccessible
- **Guarantee:** ValuePattern.SetValue requires an enabled, non-read-only control ([Value](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-implementingvalue)). TextPattern reads and selects; it is not the write path ([Text](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-implementingtextandtextrange)). LegacyIAccessible is the MSAA fallback.
- **Removes:** F4 for text boxes: no keyboard needed. Replaces the whole value.
- **Permission:** none. **Runner:** Y.
- **Test:** SetValue on a background WPF TextBox with AutoSetFocus FALSE; text arrives, no foreground event.

### C13. ItemContainer, VirtualizedItem, RuntimeId, caching, events
- **Guarantee:** ItemContainer finds off-screen items and Realize materialises them; scrolling into view is not promised ([docs](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-workingwithvirtualizeditems)). RuntimeId is unique only on its desktop and **can be reused over time** ([docs](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomationelement-getruntimeid)). A cache is a snapshot, valid only while the UI does not change ([caching](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-cachingforclients)). Some events fire without a real change ([events](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-eventsoverview)).
- **Removes:** speed (bulk fetch). Never treat RuntimeId equality or a cache as proof of identity (bears on F3).
- **Permission:** none. **Runner:** Y.
- **Test:** recycle items in a virtualized WPF list and check whether a held element or RuntimeId now names different content.

### C14. Why posted typing fails (SendInput vs PostMessage)
- **Documented:** PostMessage is asynchronous and subject to UIPI ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-postmessagew)). SendInput goes to the input stream, is subject to UIPI without saying so in errors, and one call's events are not interleaved with user input ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput)).
- **Likely F4 cause (UNVERIFIED):** WPF's `HwndSource.OnPreprocessMessage` returns early when focus is not within the window ([source](https://raw.githubusercontent.com/dotnet/wpf/main/src/Microsoft.DotNet.Wpf/src/PresentationCore/System/Windows/InterOp/HwndSource.cs)), and modifier state comes from `GetKeyState`, which posted messages do not set. The window-procedure path ([provider](https://raw.githubusercontent.com/dotnet/wpf/main/src/Microsoft.DotNet.Wpf/src/PresentationCore/System/Windows/InterOp/HwndKeyboardInputProvider.cs)) does not itself filter on focus, so this is not settled.
- **Removes:** SendInput cannot be interleaved (part of F3) but needs foreground.
- **Runner:** Y.
- **Test:** WPF app logs `PreviewKeyDown` and `WndProc`; post keys while unfocused and while focused-but-background.

### C15. Foreground rules, LockSetForegroundWindow, UIAccess, WS_EX_NOACTIVATE
- **Guarantee:** SetForegroundWindow works only under listed conditions ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow)). LockSetForegroundWindow is for the foreground process, disables only SetForegroundWindow, and is lifted by ALT or a user-driven foreground change ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-locksetforegroundwindow)). WS_EX_NOACTIVATE is documented for click, minimize/close and assistive-technology activation, not as a block on SetForegroundWindow ([docs](https://learn.microsoft.com/en-us/windows/win32/winmsg/extended-window-styles)). UIAccess needs a signed binary in a secure location and gives access to higher-integrity UI ([docs](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-securityoverview)).
- **Your "success but no effect":** consistent with the activation not going through SetForegroundWindow, or the caller not being foreground (UNVERIFIED).
- **Removes:** F2 at most partly. UIAccess helps elevated targets; foreground rights from it are UNVERIFIED.
- **Permission:** none; UIAccess needs admin install and Authenticode. **Runner:** Y / P (UIAccess with a self-signed cert is UNVERIFIED).
- **Test:** set WS_EX_NOACTIVATE on the background WPF window temporarily (cross-process, UNVERIFIED effect), Invoke, count foreground events.

### C16. Separate desktop (CreateDesktop), window stations
- **Guarantee:** window messages pass only within one desktop; only one desktop in WinSta0 is the input desktop ([docs](https://learn.microsoft.com/en-us/windows/win32/winstation/desktops)). Creation: [CreateDesktopW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-createdesktopw). Services sit on non-interactive stations.
- **Limits (project reports only):** UIA sees only its own desktop; SendInput does not work on a hidden desktop; WPF may need software rendering; UIA Invoke can be very slow ([1](https://github.com/Jeffrey-Automations/AutoControlGUI/pull/559), [2](https://github.com/agent-sh/agent-workspace-windows)).
- **Removes:** F2 and F5 interference for apps **you launch**. Cannot adopt the user's running app.
- **Permission:** none. **Runner:** Y.
- **Test:** launch WPF app on a new desktop with a helper on that desktop; Invoke, SetValue, PrintWindow; confirm the default desktop sees no foreground event.

### C17. Child sessions, Windows Sandbox, agent workspace
- **Child session:** loopback RDP session tied to the user's session, one at a time, enabled with `WTSEnableChildSessions`, created through the RDP ActiveX control ([docs](https://learn.microsoft.com/en-us/windows/win32/termserv/child-sessions), [enable](https://learn.microsoft.com/en-us/windows/win32/api/wtsapi32/nf-wtsapi32-wtsenablechildsessions)). Own input and foreground. Enabling likely needs admin (UNVERIFIED).
- **Sandbox:** disposable VM, Pro/Enterprise/Education, one instance; no Server edition listed ([overview](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)); `wsb` CLI from 24H2 ([CLI](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-cli)).
- **Agent workspace:** experimental Windows 11 preview, separate account and session, admin enables ([support](https://support.microsoft.com/en-us/windows/ai/ai-features/experimental-agentic-features)). No public third-party session API found.
- **Removes:** F2/F5 interference for apps run inside; none act on the user's own windows.
- **Runner:** child session P (UNVERIFIED), Sandbox N, workspace N.
- **Test:** enable child sessions, connect, run the UIA probe inside; check parent foreground never changes.

### C18. Windows agent APIs: App Actions, agent connectors (MCP)
- **App Actions:** apps with package identity register actions; callers use `Windows.AI.Actions` (build 26100+) ([docs](https://learn.microsoft.com/en-us/windows/ai/app-actions/actions-consume)).
- **Agent connectors:** MCP servers in the On-device Agent Registry, contained by default, managed with `odr.exe`; prerelease ([docs](https://learn.microsoft.com/en-us/windows/ai/mcp/overview)).
- **Removes:** F1-F4 only for apps that opt in with a document parameter.
- **Permission:** per-agent user/admin control. **Runner:** UNVERIFIED on Server 2025; N on 2022.
- **Test:** `odr.exe` list plus `ActionCatalog` enumeration on a target machine; see whether any target app appears.

### C19. Capture per window
- `Windows.Graphics.Capture` (1803+) makes an item from a window ([docs](https://learn.microsoft.com/en-us/uwp/api/windows.graphics.capture.graphicscaptureitem)); `PrintWindow` is the older path. Occluded capture works, minimized does not (UNVERIFIED).
- **Removes:** background looking; not F3. **Permission:** none for Win32 (UNVERIFIED, incl. capture border). **Runner:** Y.
- **Test:** cover, minimize, other desktop; check the frame follows text changes.

## 4. Detecting a real person (F5)

### C20. Windows: raw input, low-level hooks, message source, idle time
- **Guarantee:** LL hooks flag injected events (`LLMHF_INJECTED`, keyboard equivalent) ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-msllhookstruct)). A hook that exceeds the timeout (max 1 s) is **silently removed**; Microsoft recommends raw input for monitoring ([docs](https://learn.microsoft.com/en-us/windows/win32/winmsg/lowlevelmouseproc)). `GetLastInputInfo` is per session and its tick is not monotonic ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getlastinputinfo)); it does not say who produced the input. Input injected by a UIAccess app reports as hardware through `GetCurrentInputMessageSource` ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ne-winuser-input_message_origin_id)).
- **UNVERIFIED:** that SendInput shows `hDevice == 0` in raw input (the doc only mentions precision touchpads, [header](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-rawinputheader)).
- **Limit:** a flag says "injected", not "by us" or "by a human". Tag your own events in `dwExtraInfo`. Remote desktop and remote-support input may be flagged either way (UNVERIFIED).
- **Permission:** none. **Runner:** P (injected side only).
- **Test:** SendInput while logging LL hook flags, raw `hDevice`, `dwExtraInfo`; then one manual run on hardware for the human side.

### C21. macOS: event tap, source fields, idle counters
- **Guarantee:** two state tables exist, combined session (all sources) and HID system (hardware sources) ([docs](https://developer.apple.com/documentation/coregraphics/cgeventsourcestateid.md)). Events carry source pid, state id and user data fields ([fields](https://developer.apple.com/documentation/coregraphics/cgeventfield.md)). `secondsSinceLastEventType` gives idle time per state ([docs](https://developer.apple.com/documentation/coregraphics/cgeventsource/secondssincelasteventtype(_:eventtype:).md)).
- **UNVERIFIED:** that your own posted events leave the HID-state counter untouched; that hardware events show source pid 0. A process posting at HID level may look like hardware.
- **Permission:** listen-only tap needs Input Monitoring or device control (UNVERIFIED); idle query likely none (UNVERIFIED).
- **Runner:** P (ListenEvent not pre-granted; no hardware input).
- **Test:** read both idle counters, post events with postToPid and at the HID tap, read again. If HID idle does not reset, it is a permission-free human detector.

## 5. Both: protecting files and writing them safely

### C22. Deny writes to documents that must not change
- **Windows guarantee:** a handle opened without FILE_SHARE_WRITE and FILE_SHARE_DELETE makes conflicting opens fail ([docs](https://learn.microsoft.com/en-us/windows/win32/fileio/creating-and-opening-files)). ReplaceFile opens the target for delete, so it fails too ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-replacefilew)). Cannot be taken if the app already holds a write handle.
- **Oplocks:** notify on conflicting access; Microsoft calls them of limited use for applications and they are not a write lock ([docs](https://learn.microsoft.com/en-us/windows/win32/fileio/opportunistic-locks)).
- **macOS:** `flock` and `fcntl` locks are advisory ([fcntl](https://keith.github.io/xcode-man-pages/fcntl.2.html)); NSFileCoordinator binds only cooperating code. The immutable flag (`chflags uchg`) blocks writes, but NSDocument will probably raise an unlock dialog (UNVERIFIED).
- **Removes:** the damage from F1/F3: a wrong-target save fails instead of overwriting. Guard the *other* documents, not the one being saved. Unsaved text stays in the app; an error dialog may appear.
- **Permission:** file access. **Runner:** Y.
- **Test:** hold the guard on b.txt, force Save on b in Notepad (Windows) or TextEdit (macOS); b unchanged, record the dialog shown.

### C23. Endpoint Security (macOS)
- **Guarantee:** authorise or deny system events such as file opens and renames ([docs](https://developer.apple.com/documentation/endpointsecurity.md)).
- **Removes:** could deny the target app's write to any file except the intended one (design inference).
- **Permission:** Apple-granted entitlement, system extension approval, root, Full Disk Access (last two UNVERIFIED on the page read). **Runner:** N.
- **Test:** only after the entitlement exists: deny writes to b, press Save on b.

### C24. Atomic replace and power-loss safety
- **macOS:** `rename` keeps the target name present across a crash; `renamex_np` has atomic `RENAME_SWAP` and `RENAME_EXCL` ([man](https://keith.github.io/xcode-man-pages/rename.2.html)). `F_FULLFSYNC` goes beyond `fsync` to flush the drive ([man](https://keith.github.io/xcode-man-pages/fcntl.2.html)). `replaceItemAt` is documented to avoid data loss, same volume only ([docs](https://developer.apple.com/documentation/foundation/filemanager/replaceitemat(_:withitemat:backupitemname:options:).md)). Durability of the directory entry: unresolved ([forum](https://developer.apple.com/forums/thread/849633)).
- **Windows:** ReplaceFile preserves attributes and ACLs, has documented partial-failure states, and `REPLACEFILE_WRITE_THROUGH` is unsupported ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-replacefilew)). `FlushFileBuffers` before replacing ([docs](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers)). `MOVEFILE_WRITE_THROUGH` waits for the move on disk ([docs](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw)); that page states no atomicity.
- **Transactional NTFS:** still present, Microsoft advises against it and may remove it; it recommends ReplaceFile ([docs](https://learn.microsoft.com/en-us/windows/win32/fileio/deprecation-of-txf)). Do not build on it.
- **Removes:** torn files when the agent writes a file itself. Only safe when the app has no unsaved changes to it. Holds no lock against other writers: combine with a hash/file-id check just before the swap (a small gap remains).
- **Permission:** file access. **Runner:** Y for kill-mid-write; N for real power loss.
- **Test:** kill the writer at random points 1,000 times; the file is always fully old or fully new.

### C25. Virtualization framework and separate macOS user sessions
- **VMs:** macOS and Linux guests, needs `com.apple.security.virtualization` ([docs](https://developer.apple.com/documentation/virtualization.md)); at most two macOS VMs per host ([forum](https://developer.apple.com/forums/thread/729580)); macOS guests need Apple silicon (UNVERIFIED here). **Runner:** N.
- **Second user session (fast user switching):** the first session keeps running ([Apple guide](https://developer.apple.com/library/mac/documentation/MacOSX/Conceptual/BPMultipleUsers/Concepts/FastUserSwitching.html)). UNVERIFIED that AX, event posting or capture work in the inactive session. **Runner:** N (needs a GUI login).
- **Removes:** F2/F5 interference; cannot act on the user's own session from outside.
- **Test:** on a real Mac, start an agent in user B, switch to A, have B's agent AXPress and capture.

## 6. Suggested order of experiments

1. C9 (one property, WPF app, foreground log).
2. C2 and C1 on the two-tab TextEdit setup.
3. C10 race harness on a COM-threaded provider and on WPF.
4. C22 guard on Windows and macOS.
5. C20/C21 injected-event classification, then one manual run with a person.
6. C14 key logging, to settle the F4 cause.
