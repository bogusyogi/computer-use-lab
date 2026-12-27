# Windows desktop/UIA research notes

Scope: focused public projects selected by code behavior, not stars. Links pinned to commits. Source-only findings; no code executed.

## 1. DesktopTestDriver — virtualized item discovery and explicit realization

- Repo: [jacking75/DesktopTestDriver](https://github.com/jacking75/DesktopTestDriver)
- Implementation: [FindItem and virtual item token creation, lines 409–429](https://github.com/jacking75/DesktopTestDriver/blob/64ae9fd2a0b411f0fcef2caf64add35257c4fb23/src/Core/UiaAutomation.cs#L409-L429); [realize-item dispatch, lines 626–628](https://github.com/jacking75/DesktopTestDriver/blob/64ae9fd2a0b411f0fcef2caf64add35257c4fb23/src/Core/UiaAutomation.cs#L626-L628); [cache requests, lines 39–51](https://github.com/jacking75/DesktopTestDriver/blob/64ae9fd2a0b411f0fcef2caf64add35257c4fb23/src/Core/UiaAutomation.cs#L39-L51).
- Note: Uses ItemContainerPattern.FindItemByProperty instead of enumerating realized descendants, stores that element behind a virtual token, reports supported patterns, and exposes separate Realize. Default observation cache includes basic properties and pattern flags; identity-only cache asks for runtime ID, container flag, and name.
- Caveat/evidence: rejects ambiguous same-name matches and handles virtual IDs separately. The realize-item path invokes Realize() but does not re-find or re-snapshot afterward; success is not a refreshed observation.
- Proposed test: in a genuinely virtualized list, find unique offscreen item, realize it, then require a new snapshot before a second action. Include duplicate names, missing VirtualizedItemPattern, stale token after parent changes.

## 2. Windows-Use — Python UIA pattern wrappers

- Repo: [Jeomon/Windows-Use](https://github.com/Jeomon/Windows-Use)
- Implementation: [ItemContainerPattern.FindItemByProperty, lines 518–530](https://github.com/Jeomon/Windows-Use/blob/979be6c32b7ac2ef448f01539b95aa36bbd204a7/windows_use/uia/patterns.py#L518-L530); [VirtualizedItemPattern.Realize, lines 1971–1985](https://github.com/Jeomon/Windows-Use/blob/979be6c32b7ac2ef448f01539b95aa36bbd204a7/windows_use/uia/patterns.py#L1971-L1985).
- Note: Thin wrappers call UIA COM directly: FindItemByProperty wraps the element; Realize checks HRESULT for S_OK then sleeps fixed 0.5 seconds by default.
- Caveat/evidence: fixed sleep is not readiness; provider latency/tree publication can exceed it. Return value reflects Realize HRESULT without checking for a fresh element.
- Proposed test: vary provider realization delay below and above 500ms; check wrapper boolean and follow-up lookup separately. Consider bounded condition-based re-query.

## 3. icon-extractor — foreground and location WinEvent experiment

- Repo: [amnweb/icon-extractor](https://github.com/amnweb/icon-extractor)
- Implementation: [callback, lines 35–48](https://github.com/amnweb/icon-extractor/blob/ca387069e03f6cf1e8f50fada271f1d90c1b2bc2/main.py#L35-L48); [hook range and message pump, lines 54–70](https://github.com/amnweb/icon-extractor/blob/ca387069e03f6cf1e8f50fada271f1d90c1b2bc2/main.py#L54-L70).
- Note: Uses out-of-context WinEvent hook and message loop, then emits a Qt signal for non-self foreground process changes.
- Caveat/evidence: subscribes to inclusive EVENT_SYSTEM_FOREGROUND (0x0003) through EVENT_OBJECT_LOCATIONCHANGE (0x800B), but callback ignores event and always queries GetForegroundWindow. A location event can re-emit foreground state; this is not a focused event subscription.
- Proposed test: move/resize a nonforeground window and count emissions; switch focus; close the focused app in callback; verify only foreground events are treated as focus changes and hook teardown works.

## 4. robotgo — top-level HWND enumeration and minimized restore

- Repo: [go-vgo/robotgo](https://github.com/go-vgo/robotgo)
- Implementation: [single reusable EnumWindows callback, lines 37–63](https://github.com/go-vgo/robotgo/blob/5b29aa8af18be44f1d64dfe3ee8265fb535b7ac7/win/window.go#L37-L63); [ActivePid restore/activate, lines 153–169](https://github.com/go-vgo/robotgo/blob/5b29aa8af18be44f1d64dfe3ee8265fb535b7ac7/win/window.go#L153-L169).
- Note: Avoids callback trampoline leaks by registering one syscall.NewCallback and swapping visitor under mutex. Activation enumerates visible windows by PID, checks IsIconic, restores with SW_RESTORE, then requests foreground activation.
- Caveat/evidence: PID resolution returns the first visible window owned by process, so multi-window apps have no selection guarantee. SetForegroundWindow can fail; code surfaces errActivate instead of assuming restoration means activation.
- Proposed test: one process with multiple visible HWNDs plus minimized target; assert handle policy and separately assert restored state versus foreground success/failure.

## 5. MitaLite.UIAutomationAdapter — minimal VirtualizedItem wrapper

- Repo: [alexserov/wad_decompiled](https://github.com/alexserov/wad_decompiled)
- Implementation: [VirtualizedItemPattern.Realize, lines 1–29](https://github.com/alexserov/wad_decompiled/blob/21cb29e2ae39ebfc37fbe4c15b3f3336c73fdc96/MitaLite.UIAutomationAdapter/VirtualizedItemPattern.cs#L1-L29).
- Note: Exposes COM VirtualizedItemPattern and forwards Realize directly. Evidence of minimum adapter surface, not end-to-end discovery/cache design.
- Caveat/evidence: pass-through has no wait, exception translation, or re-query. This is decompiled adapter code, so treat as implementation observation rather than maintained contract.
- Proposed test: call Realize through disposable adapter against providers that succeed, throw, or return without exposing item; confirm outcome handling and re-resolution.

## Cross-cutting implementation idea

Keep three map states distinct: discovered but virtualized token; realization requested; re-observed realized element with fresh identity/cache. For windows, record requested restore, observed IsIconic transition, and observed foreground transition separately. They can succeed independently.

## Verification

- PASS: inspected public source; recorded pinned commit permalinks and line anchors.
- NOT RUN: runtime tests; no utilities executed.
