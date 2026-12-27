# Small macOS AX/window projects: implementation notes

Scope: public source only; inspected pinned commits via GitHub connector. No cloning or execution. Projects are selected for specific mechanics, not popularity. Public AX APIs are the primary focus; private AX/CGS entry points are called out as excluded.

## 1. axkit — point hit-testing and bounded tree walk
Repo: [sunghyun-k/axkit](https://github.com/sunghyun-k/axkit), small Swift package.
- [AXElement.swift, point lookup](https://github.com/sunghyun-k/axkit/blob/408d7b6445b7f434144363494547cd7e3130223d/Sources/AXKit/AXElement.swift#L39-L59): wraps `AXUIElementCopyElementAtPosition` against system-wide or caller root and checks AXError.
- [AXElement.swift, children and DFS](https://github.com/sunghyun-k/axkit/blob/408d7b6445b7f434144363494547cd7e3130223d/Sources/AXKit/AXElement.swift#L300-L303) and [traversal](https://github.com/sunghyun-k/axkit/blob/408d7b6445b7f434144363494547cd7e3130223d/Sources/AXKit/AXElement.swift#L371-L418): child read errors become an empty list; DFS accepts maxDepth (default 10).
- Caveat: a failed child query looks exactly like a leaf, and `findFirst` suppresses child errors with `try?`; caller cannot tell “not found” from “could not inspect.” No visited-node guard.
- Test idea: a synthetic tree with target exactly at the depth limit plus one inaccessible child; assert limit semantics and preserve a distinct traversal-unknown signal.

## 2. DFAXUIElement — AXObserver subscription lifecycle
Repo: [DevilFinger/DFAXUIElement](https://github.com/DevilFinger/DFAXUIElement), focused Swift wrapper.
- [DFAXObserverCenter.swift, subscribe / per-PID observer](https://github.com/DevilFinger/DFAXUIElement/blob/938003b3171c710e23c6d1c08da7e61b892f0ba9/Classes/DFAXObserverCenter.swift#L44-L63): gets or creates one observer per PID, registers at the app root, stores a (pid,key), then retries notification registration after observer creation.
- [unsubscribe and observer cleanup](https://github.com/DevilFinger/DFAXUIElement/blob/938003b3171c710e23c6d1c08da7e61b892f0ba9/Classes/DFAXObserverCenter.swift#L65-L103); [callback routing via refcon](https://github.com/DevilFinger/DFAXUIElement/blob/938003b3171c710e23c6d1c08da7e61b892f0ba9/Classes/DFAXObserverCenter.swift#L170-L191).
- Caveat: subscription arrays/state are unsynchronized; duplicate keys are not deduplicated; callback refcon is unretained, so owner lifetime must exceed all observer callbacks.
- Test idea: duplicate-register a notification, remove once, and assert exact delivery count and observer cleanup; separately terminate target during teardown and ensure no stale callback.

## 3. pi-computer-use — stable semantic references
Repo: [injaneity/pi-computer-use](https://github.com/injaneity/pi-computer-use), native bridge for computer-use actions.
- [bridge.swift, AXRefStore](https://github.com/injaneity/pi-computer-use/blob/67e9e2f77643f84605b738a3198048a88e92190e/native/macos/bridge.swift#L18-L62): gives windows opaque `wN` references, reuses a ref when `CFEqual` says the AX element is the same, and guards maps with NSLock. Element refs are separately allocated `eN` IDs with optional snapshots.
- Caveat: element/snapshot/window dictionaries have no visible eviction policy in this store, so long-lived sessions can retain stale AX elements and grow memory; AX identity may also be valid only while the target object lives.
- Test idea: repeated store of a CFEqual window returns same ref, distinct window returns a new ref; simulate close/reopen and verify stale refs fail cleanly and are reclaimed.

## 4. Nuphus — bounded cross-app enumeration and process-local handles
Repo: [mrpulor-gh/nuphus](https://github.com/mrpulor-gh/nuphus), native window service.
- [macos_window.rs, State::register and refresh](https://github.com/mrpulor-gh/nuphus/blob/cabe7d1038d2f6b872e13a1e81c399566621824e/src/desktop/macos_window.rs#L142-L241): discovers owner PIDs from CGWindow metadata, enumerates each app's AXWindows, retains AX refs behind numeric handles, bounds per-app windows to 256 and the whole pass to 8 seconds; dropped handles are removed by live-set reconciliation. Each AX call gets a 250ms timeout.
- Caveat: initial PID discovery depends on CGWindow listing; an app whose AX window isn't represented there can be missed. The global 8-second deadline returns an error rather than partial results. Handles explicitly expire after refresh.
- Test idea: use fake AX replies to cover an unresponsive app, >256 windows, and disappearance between refreshes; ensure bounded return and explicit expired-handle result.

## 5. WindowTiler — one-shot layout restoration
Repo: [sasheenmusic/WindowTiler](https://github.com/sasheenmusic/WindowTiler), small preset/layout app.
- [PresetWindowService.swift, capture and apply setup](https://github.com/sasheenmusic/WindowTiler/blob/5a93abff51406ca767f1c7f27d7071d7a28d8613/Sources/WindowTilerApp/PresetWindowService.swift#L100-L180): captures visible AX windows into normalized slots per display, binds apps by bundle ID, and notes one restore-launch per bundle per screen. Apply is marshalled onto main and validates Accessibility permission before starting.
- [apply work preparation / cancellation](https://github.com/sasheenmusic/WindowTiler/blob/5a93abff51406ca767f1c7f27d7071d7a28d8613/Sources/WindowTilerApp/PresetWindowService.swift#L180-L280): gathers accessibility windows and CGWindow-only candidates; restoration is represented as staged Work and can cancel on space change.
- Caveat: restoring app identity by bundle ID is ambiguous when an app has multiple document windows; saved ordering/slot binding may not restore the same document.
- Test idea: two windows from one bundle, reorder them between capture and apply, and verify selected document-to-slot policy and cancellation on unexpected desktop change.

## 6. Docky — notification-backed live window registry
Repo: [josejuanqm/docky](https://github.com/josejuanqm/docky), app switcher/window preview.
- [WindowRegistry.swift overview and identity](https://github.com/josejuanqm/docky/blob/7de52a81ec23dd07065210231ffb35d08507a/Docky/Services/WindowRegistry.swift#L1-L90): describes a long-lived per-app registry keyed by AXUIElement CF identity; records both AX identity and CGWindowID/window metadata. This is explicitly designed to avoid rebuilding and matching by mutable titles.
- [CGWindow bounds and observer state](https://github.com/josejuanqm/docky/blob/7de52a81ec23dd07065210231ffb35d08507a/Docky/Services/WindowRegistry.swift#L175-L245): queries CGWindow bounds for capturable windows and stores per-PID AXObserver/workspace observer state; mutations are documented as main-thread confined.
- Caveat: AX notifications are not a complete state stream; this implementation schedules debounced ScreenCaptureKit reconciliation, meaning stale/late state is expected and must be repaired by reconciliation. CGWindow metadata can omit bounds for minimized windows.
- Test idea: deliver rapid create/focus/resize/minimize notifications with a deliberately late reconciliation; assert no duplicate identity, focused outgoing preview invalidation, and final agreement with CGWindow snapshot.

## Implementation leads
- Prefer process-scoped observers plus periodic/recovery reconciliation, with explicit “unknown/unavailable” traversal states rather than treating AX failure as an empty subtree.
- Keep opaque handles process-local and short-lived; specify eviction and stale-reference behavior.
- Treat AX-to-CG window matching as confidence-bearing data. Projects found that use `_AXUIElementGetWindow` or CGS symbols rely on private interfaces; those mechanisms are excluded from recommendations.
