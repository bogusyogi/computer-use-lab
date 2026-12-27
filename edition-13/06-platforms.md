# Driver engineering

Every driver first reports what it can read, change, capture and independently confirm. A window tree alone tells us nothing about permission to inject input. These notes combine platform contracts and engineering hypotheses. Treat suggestions for particular toolkits as test cases until exercised on the target build.

See [the native capability guide](14-os-capabilities.md) for pre-launch discovery, window tracking, provider bindings and app commands. The [small-project review](16-components.md) identifies API edge cases to reproduce.

## Minimum driver surface

| Operation | Required behavior |
|---|---|
| Discover | Report target identity, permission state, supported patterns, placement, limits and whether hidden capture or retry can be excluded |
| Observe and subscribe | Return per-field states, coverage, sequence and invalidations. Permit narrow polling where events are incomplete. |
| Resolve and preflight | Bind a ref or point to its current object. Return side effects, modal ownership, foreground needs, allowed verbs and missing proof. |
| Dispatch | Accept only a checked device operation. Distinguish refusal, accepted delivery and possible delivery. Never retry internally. |
| Reconcile | Read an independent result for the same object. Expose incomplete or ambiguous proof. |
| Cancel | Prevent queued sends, interrupt bounded gestures and release held input. Report operations that may already have landed. |

A read timeout can reopen a provider worker after backoff. A write timeout leaves a durable reservation. Throttle walks per process. Keep narrow liveness probes independent of full walks. Version the capability cache by OS, toolkit, application build, privileges and active document type.

### Identify the subject at execution

For each consequential action determine whether the provider binds an explicit subject, is constrained to a single subject throughout execution, or follows ambient selection. A control reference alone can have the last behavior. Keep the subject's identity and revision, the mechanism that prevents a switch, and the outcome check with the local operation. If another subject can replace it between revalidation and commit, choose an addressed route, arrange verified isolation with permission, or hand over. Repeating the check shortens the gap without eliminating it.

Challenge the adapter with two dirty documents, changes after the last check and independent file observations. Try a single-document window before process separation when the operation is window-scoped. Require evidence that a new tab, modal, relaunch or operator switch cannot redirect the write. Check interference, focus events and recovery storage. The [Linux experiment](12-experiments.md) motivates this ordering. Its observations do not qualify a different editor or platform.

## Where the input may land

Prefer documented interfaces. A borrowed driver is a replaceable adapter on probation. Disable a write route that retries internally, hides acquisition, conflates refusal and possible dispatch, or cannot report interference. Do not depend on private OS entry points. Require a real AX write and a real UIA pattern write before freezing the portable contract.

| Order | Admission test | If it fails |
|---|---|---|
| 1. Typed command, then semantic action | Same object and revision, equivalent effect, declared impact, independent check and policy-compatible route | Try another qualified route only before any possible dispatch. |
| 2. Targeted events | Documented destination binding without stealing focus or mutating shared input. Validate against the exact app and provider build. | Silent acceptance cannot prove a write. Reconcile an uncertain result. |
| 3. Isolated placement | Prefer a preauthorized workspace at open when it can see the same committed state. Prove session, file, account, clipboard and input boundaries. | A live unsaved draft may be unreachable. Request a new binding or return `needs_foreground`. |
| 4. Foreground lease | Explicit `foreground_allowed`, named window, exclusive lease, visible indication, bounded duration and immediate physical takeover | Preserve pending work and hand control back. Never silently move the person's pointer. |

Select placement at open using the predicted route needs. Within that placement, preflight each actual operation. A change of placement requires reauthorization, ledger reconciliation and fresh handles. A VM with its own pointer can advertise `targeted` only if input is confined to that session. Shared data writes retain their full consequence class. A VM does not inherit the authority to publish.

`Route.impacts` lists possible interference on the operator's desktop, including focus, pointer, keyboard, clipboard, scroll, window order, dialog and unsaved edits. Include shared state reached from an isolated session. In `background_only` require known impacts and an empty list. An unknown impact blocks input even in foreground mode until characterized. A disruptive delivery on the shared desktop needs a matching interaction grant. Direct use of the shared pointer or keyboard always needs an exclusive lease. Recheck owner, geometry, epochs and cancellation between bounded segments. The task's controller lease alone cannot reserve the user's input devices.

**Example.** A browser control opens a native file sheet. A dedicated session can complete the export if it owns the current document and destination. A live, unsaved document on the operator's desktop rules out exporting an older copy in isolation. If the sheet may take focus and foreground use is forbidden, report `needs_foreground` with no input. A stalled provider after dispatch instead requires reconciliation.

**Interpreting background coverage.** The historical Cua counts in [chapter 07](07-evidence.md) vary markedly across operating systems. Use those figures to motivate independent driver qualification. Test whether a menu, scroll, realization or native dialog affects the operator before claiming background support. A conventional class 1 effect can still fail `background_only`. The Isolated operating profile requires stricter containment than a separately placed desktop that shares storage.

## macOS

Use a bounded, per-process AX worker. Resolve the focused window or sheet and current menu owner. Read attributes in batches, keeping per-field errors. Enumerate actions and check whether a value is settable. Prefer `AXPress` or a supported value operation where it matches the user's intent. Use AX observers for invalidation and fresh reads for confirmation. An unsupported notification needs a polling fallback.

The [Apple SDK header, mirrored](https://github.com/phracker/MacOSX-SDKs/blob/master/MacOSX11.3.sdk/System/Library/Frameworks/ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/Versions/A/Headers/AXUIElement.h#L315-L331) documents a subtle failure. `AXUIElementPerformAction` can time out while a modal is processing even though the action took effect. If Save opens another dialog, a second click might trigger the wrong action. Re-read the current window, sheets and expected artifact before any retry. Keep screen-recording consent independent of accessibility permission. For [Electron](https://github.com/electron/electron/blob/main/docs/tutorial/accessibility.md#L6-L30), distinguish a tree that has yet to be exposed from an inherently inaccessible view. Where authorized, use its documented accessibility activation path and read again.

**Packaging and foreground behavior.** Use a stable signed host for permission management and expose separate diagnostics for Accessibility and Screen Recording. Test an upgrade and a revoked grant. Keep per-process workers disposable. Avoid repeated activation writes on every poll. A covered Chromium window can present a different tree from a focused one. Exercise that case explicitly.

Resolve native sheets by ownership even when their process differs from the document process. Do not assume that injecting a key into a background web view will activate its menu. Test native menu actions and verify readback. If an action brings a window forward it is ineligible for strict background operation. Exclude undocumented window-server interfaces from the baseline.

### Focus during screen sharing

A sharing indicator can appear ahead of the document under the same process ID. Do not infer keyboard focus from the first matching window in the compositor list. Query the expected application's AX frontmost state and AX focused window with a bounded timeout. Resolve the focused element, its containing document, modal ownership, account and geometry against the original binding. Equal rectangles do not make two documents identical.

A timeout, disabled AX, conflicting window identity or missing field leaves focus unverified. Refuse focus-dependent input until a fresh permitted check succeeds. Never raise a window automatically to repair an ambiguous match during background work. The 150 ms timeout in the source example is a starting point for measurement, not a latency guarantee.

## Windows

UIA is a capability interface. Query supported patterns on the current element. Use Invoke, Toggle, SelectionItem, Value, Text, Grid and ExpandCollapse where appropriate. The [pattern set can change](https://github.com/MicrosoftDocs/win32/blob/docs/desktop-src/WinAuto/uiauto-controlpatternsoverview.md#L54-L56). A previous scroll pattern is no guarantee that it is still available. An [event can fire with no actual change](https://github.com/MicrosoftDocs/win32/blob/docs/desktop-src/WinAuto/uiauto-eventsoverview.md#L42-L49), so it can wake the verifier but cannot satisfy the expected result.

In a large list the desired row may not exist in the live tree yet. [Microsoft's virtualization guidance](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-workingwithvirtualizeditems) describes finding a placeholder through ItemContainer, calling VirtualizedItem.Realize, then scrolling into view as needed. Realization can move the viewport. Treat it as a potentially state-changing preparation step, discard old coordinates and read back the row identity. [Privilege restrictions](https://github.com/MicrosoftDocs/win32/blob/docs/desktop-src/WinAuto/uiauto-securityoverview.md#L35-L46) remain binding across every delivery route.

Use a dedicated UIA worker with suitable COM initialization, consistent threading and bounded calls. Fetch a minimal property and pattern cache in batches. Map the Tab container and TabItem child distinctly to browser tab list and tab. Resolve physical coordinates under per-monitor DPI awareness. Rebind after a display change. Treat elevated targets and secure desktop prompts as out of scope on ordinary clients.

Test hidden and offscreen separately, a recycled row, an unavailable provider and a provider that acknowledges without changing state. A separate remote session may isolate input while sharing the same user files. Validate that the desired document and account are present there before promising background work.

### Windows Graphics Capture and buffered overlays

The Windows Graphics Capture frame pool can contain old frames while a new display exclusion list is taking effect. Separate acquisition permission, protection of the overlay and proof of the particular frame. Test runtime interface availability and supported public API status. Never make private interfaces or hand-declared ABI details a core dependency.

| State | Entry condition | Permitted behavior |
|---|---|---|
| Off | No permission or strict capture-off policy | Do not create the capture session or collect test frames. Use structure or return missing evidence. |
| Protected | Approved bounded source and independently verified exclusion before acquisition | Protect owned overlays before opening the source. Keep approval, consent and sensitive surfaces out of the acquisition path entirely. If protection cannot be established, stop here. |
| Waiting | Supported display exclusion applied and exact window set read back | Bind the returned iteration to this capture generation. Discard pre-change or unprovable frames. No OCR, remote forwarding, thumbnails or model input from those buffers. |
| Ready | Per-frame configuration iteration matches exactly and other live checks pass | Process only the authorized region for the missing fact. Keep global protection active for sensitive UI. Check every frame, including after a match. |
| Invalidated | New revision, different membership, source rebuild, revoked permission or protection failure | Stop forwarding immediately, flush buffered frames and frame tokens, restore protection and establish a new generation if eligible. |

Where supported, the relevant fields are the iteration returned by `SetWindowExclusionList` and the captured frame's `ConfigurationIteration`. Require equality within a generation. Never use a sleep, an OS build number, “greater than or equal,” or a successful setter call as proof. A stale frame after readiness is still discarded. A missing capability disables this route. A separately proven, already protected capture backend can qualify on its own merits.

The reviewed project can share its optional drawing layer with another recorder. This design has no such default. Keep sensitive overlays excluded and do not weaken protection to accommodate recording. Display affinity alone cannot provide a security boundary against a hostile recorder.

## Browsers and Electron

[Chromium's AX cache](https://github.com/chromium/chromium/blob/main/docs/accessibility/overview.md#L290-L302) can be internally consistent while lagging the renderer. [CDP](https://github.com/ChromeDevTools/devtools-protocol/blob/master/pdl/domains/Accessibility.pdl#L203-L228) supplies optional DOM and frame mappings. [Playwright snapshots](https://github.com/microsoft/playwright/blob/main/packages/injected/src/ariaSnapshot.ts#L58-L194) can incorporate DOM visibility and rendered data. Report these as enriched browser semantics. [Visibility alone](https://playwright.dev/docs/actionability) does not establish a safe hit target. Chromium also has an [image annotation path](https://github.com/chromium/chromium/blob/main/content/renderer/accessibility/annotations/ax_image_annotator.cc#L840-L861). Keep opaque upstream provenance unknown.

Bind context, origin, frame, document generation, active dialog and page on every call. Recurse into permitted frames and open shadow roots. Report unavailable branches explicitly. Serialize navigation-sensitive writes per page, then add cross-tab resource locks when an account or file is shared. Use bounded waits for requests associated with the action. Whole-page network silence can be impossible.

- **Managed profile.** Default for repeatable work and tests. A browser-to-OS file picker changes the driver and requires new ownership evidence.
- **Attached profile.** Require separate consent and supported attachment. Preserve existing tabs, credentials and downloads. Do not weaken browser security for attachment.
- **Lightweight rendering.** Optional for low-risk public reads. A different browser engine cannot prove layout or authenticated behavior in the user's target browser.
- **App-published tools.** A typed integration may improve object selection. Verify origin, account, schema, effect and confirmation independently. A page cannot grant access to private browser traffic.

## Linux

[AT-SPI](https://github.com/GNOME/at-spi2-core/blob/main/xml/Accessible.xml#L740-L749) advertises containers that manage their own descendants. Follow the active descendant and request a narrow range instead of walking an enormous table. Check separately what the compositor permits for input and capture.

Cache only required properties, watch add and remove signals, and resolve window-relative coordinates through permitted compositor facilities. Reject missing transforms and zero-area targets for pointer input. Wayland behavior depends on the compositor and portal support. Never infer injection permission from accessibility access. Filter password roles before requesting values on every toolkit.

## Mobile, remote and traditional automation

- **Android.** A [custom control can expose virtual descendants](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeProvider). A drawn calendar may already have a semantic child for each date. A [gesture based on known bounds](https://github.com/aosp-mirror/platform_frameworks_base/blob/main/core/java/android/accessibilityservice/AccessibilityService.java#L1249-L1266) can deliver a tap with no screenshot. Gesture injection needs its own permission and may cancel user gestures. Require known non-delivery and a fresh target first.
- **iOS.** The [XCTest automation bridge](https://github.com/appium/appium-xcuitest-driver/blob/master/docs/reference/element-attributes.md#L95-L105) may omit hittability in a default snapshot for cost reasons. Query the chosen element specifically. A simulator or provisioned test configuration does not establish a general right for a consumer app to operate other apps. Provide handoff when control is unavailable.
- **Traditional RPA.** Robocorp exposes [semantic Windows locators](https://github.com/robocorp/rpaframework/blob/master/packages/windows/src/RPA/Windows/__init__.py#L118-L142) separately from [image matching and OCR](https://github.com/robocorp/rpaframework/blob/master/packages/main/src/RPA/Desktop/__init__.py#L58-L86). Keep a validated workflow with semantic locators and postconditions for repeatable work. When a locator changes, re-resolve just that step.

- **Remote desktop.** Prefer a service on the remote host when allowed. Otherwise use the framebuffer as a visual source. Bind input to the remote frame, scale, viewport and measured delay. Stop when feedback is too old for the gesture. A frozen stream cannot prove absence of change.
- **Human takeover.** A physical touch, app switch, revoked grant or stale rotation ends gesture ownership. Expire outstanding image handles and recheck the foreground app before resuming.

## Crop and coordinate tests

Start from native resolution where possible. Preserve fine color and small glyphs. Prefer local sampling for a single color and local OCR for digits. Apply a pixel cap, time limit and validation rules. An image crop too tight to include the relevant label or plot boundary cannot answer the question.

For a point in a model image, subtract padding, divide by the resize factor and add the crop origin in source pixels. Then apply the current display-to-input transform once. Example with a 2× display, crop origin (480, 240), half-size model input and padding (10, 20). Model point (110, 70) becomes source pixel (680, 340) and input point (340, 170) for a zero-origin display. Test negative monitor origins, mixed scale, rotation, letterboxing and a window move during inference. A changed transform invalidates the point.

## Borrow or build

| Layer | Starting choice | Replacement test |
|---|---|---|
| Policy, task ledger, authority and stop | Own one implementation on the device | All clients produce equivalent normalized outcomes |
| Native interaction | Evaluate Cua Driver behind a narrow adapter. Borrow selector ideas from agent-desktop. | Drop any route that cannot prove refusal versus possible dispatch, preserve privacy or suppress retries |
| Browser | Managed browser library plus a small CDP adapter where needed | Native dialog handoff, stable IDs, per-action outcomes and failure capture disabled |
| AX, UIA and AT-SPI bindings | Maintained platform libraries with bounded workers | Provider hangs, missing values, lifecycle changes and privilege boundaries |
| OCR and pointing | OS OCR first, then an independently qualified optional model | Added verified completions per cost and incorrect target rate |
| Phone bridge | Defer until supported device enrollment and grants are known | Publish exact device and OS restrictions, takeover and transport behavior |

See [the project ledger](09-projects.md) for revision pins and reported license restrictions. Recheck licenses and optional components before code reuse.
