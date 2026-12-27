# Perception, delivery and proof

Start with screen capture **off**. Use macOS Accessibility (AX), Windows UI Automation (UIA), Linux AT-SPI or browser structure for UI tasks. A typed command may take a shorter path when it preserves the requested behavior, live object, authority and proof. Count it as a separate route. Keep pixel use for the fact that still needs it.

## Let the missing fact choose the sensor

**Three decisions per step.** Choose how to identify the target, how to change it and how to prove the requested result. The same model can read a tree, use a keyboard shortcut and then request one crop to verify layout. A model that reads a crop can still select a native ref.

| Requirement | Evidence to find it | Delivery | Evidence to finish |
|---|---|---|---|
| Turn off weekly summaries | AX/UIA group, named switch and current state | Native value change or toggle once | Fresh state on that switch |
| Select an offscreen row | UIA search, realize, reacquire by key | Selection pattern | Selected row identity |
| Set a legend to Right | App properties or browser controls | Select named option | Read back Right. No image required for a settings-only request. |
| Prove the legend fits the exported PDF | Document identity and export settings | Same control, export once | Inspect the PDF. Check object bounds and clipping if conclusive, otherwise render that region locally. |
| Type a number printed on a receipt | Text layer, or OCR of the source image | Focus checked field and set value | Compare readback with validated digits |
| Find the same product as this photo | Compare permitted reference and product assets | Invoke matching product link by ref | Item identity and selected variant |
| Inspect an unlabelled status light | Fresh permitted region and local color sample | No action | Interpret color against a known legend or report the observed value |
| Follow a moving point on a remote canvas | Timestamped samples if remote semantics are unavailable | Locally timed bounded gesture | Check trajectory or final state as requested |

## How to decide whether a picture is needed

Could two states match all permitted nonvisual evidence but require different correct answers? A checked box with the same name in two windows may only need a window identity. Identical canvases in the tree may contain entirely different plots. A hidden server transaction may require a receipt that no image can prove.

```text
For each required fact
  validate scope, task, focus and evidence age
  if denied, stop or hand back
  if a write may have happened, reconcile before further input
  if current evidence proves the fact, return it
  if stale, refresh and discard old proposals
  if incomplete, expand the relevant group, window, row or document
  if an allowed structured source can answer, read it and tag its origin
  if safe authorized navigation would expose the fact, gate that action separately
  if the missing fact is a user choice, ask
  if the fact depends on appearance or a source image
    request the narrowest permitted evidence for that purpose
    try local measurement, text recognition or a specialist as appropriate
    return only the observation and its uncertainty
  otherwise report what cannot be established
```

**Bound recovery.** Initially allow one targeted reread and one distinct structural recovery before reconsidering the route. A known framebuffer can skip both. A delayed state transition needs a deadline-bound wait. Repeated failure cannot confer capture permission. A missing execution capability cannot be fixed by a better picture.

### Active accessibility

Consider an opaque graph with a keyboard cursor. Compare the value needed with the precision available from bar height. Check whether a structured data table, export or accessible description already supplies the answer. Where permitted, the device may request a separate, bounded sequence to elicit live values.

Bind the initial focus and cursor, expected item sequence, allowed steps, maximum distance, reset cost and stopping conditions. Verify the cursor and the new item's identity after each transition. A fresh message attached to the wrong item fails. Silence, ambiguity, an unexpected commit or a revoked lease ends traversal. Restore only while the old state, lease and permission still apply. Abandon the reset and report the state if a person intervenes.

Keep a provider's answer separate from a verified fact. A two-pixel edge check can contradict a claimed bar height. Agreement at a scale of 100 units per pixel cannot verify an amount to the unit. No image is required for a request to read what the provider reports. For a consequential number, use independent evidence with adequate precision or hold. See [the chart experiment](12-experiments.md).

### Coherence across clips

A spatial proof may use multiple regions only when each belongs to one provider-guaranteed immutable frame, authorized area and consistent transform. Reject overlapping evidence counted twice. A DOM revision, timestamp proximity or lack of mutation events cannot identify a frame. If frame identity is unavailable, use one coherent permitted acquisition or preserve uncertainty. A capture API that can return torn frames needs its own validation. A pinned frame can still become stale before input.

For a binary majority on N pixels, more than N/2 distinct pixels of one color suffice. Otherwise unseen pixels may decide the outcome. Count acquisitions, returned area, bytes, latency and actual internal exposure separately. A smaller decoded area can cost more requests and more bytes. The [motion and stripe challenges](12-experiments.md) show both failure modes.

## Decide per fact, learn per surface

A window can contain fully accessible menus and an opaque drawing. Keep a hint for each region, provider version and fact class. Hints save read time. They never answer the next question by themselves.

| Hint | Signals to collect within existing permissions | Next read |
|---|---|---|
| Structure usually sufficient | Useful names, live state, complete matching group and reliable postconditions | Query the relevant branch and relationships |
| Mixed | Named shell, unlabelled controls, missing state or partial content | Query the shell and recover the missing property separately |
| Pixel-dependent | A known framebuffer or a bitmap whose content distinguishes the possible answers | Request a permitted asset or region for the missing fact. Keep any semantic checks available |
| Unknown | First encounter, permissions changed, provider timeout or conflicting evidence | Diagnose before changing routes |

A visible-word percentage requires pixels to compute. Even a perfect match could hide the single state the task needs. Log latency, false matches, incorrect refusals and verified outcomes per app build. Use these observations to choose read order. Never turn a slow read into permission for a screenshot.

## Diagnose an empty tree

1. **Bind the running instance.** Pin the login session, signed application identity where available, process start identity, window and document. Pin browser profile, origin, frame and navigation generation where applicable. A reused process ID or a replaced window breaks the binding for reads, captures and writes. Changing from browser content to a native sheet requires checking its owner and the new scope.
2. **Test readiness with a small read.** Distinguish permission denied, provider starting, unsupported surface and timeout. Warm the accessibility provider once per instance using supported interfaces, then request the focused element and active modal. A hung provider gets a bounded worker and backoff. A timeout in a mutating call goes straight to reconciliation.
3. **Expand cheaply.** Batch requested AX fields, use UIA cache requests for reads and scoped AT-SPI queries. Cache toolbar structure separately from a document that changes on each keystroke. Keep fresh checks for enabled state, focus and identity. On Wayland discover the compositor's allowed control mechanisms separately from AT-SPI.
4. **Remember performance without remembering content.** Keep deletable, versioned statistics per app build, surface type and requested fact. Track timeouts, verified results, read cost and reasons for escalation. Invalidate on provider, permission or version change. Statistics may change read order. They cannot grant a screenshot or turn an unanswered query into proof.

## How to read a partial result

| Field state | Example | Allowed inference |
|---|---|---|
| `known(value)` | The provider reports `selected=false` for this radio button. | Evaluate that exact property on that object at this revision. |
| `absent(scope)` | A complete authoritative query returned no match for a row key within this folder. | Answer absence in that folder while the query remains current. No conclusion about other folders. |
| `unknown(reason)` | Timed out, redacted, virtualized, unsupported, truncated, stale or conflicting. | Preserve the reason and missing scope. Negating unknown still gives unknown. |

A missing field is unknown. An absent control supplies no value for its checked state. For “no dialogs are open” and “only one item matches,” require current, complete coverage of the relevant set. A partial window can still contain a complete group. A stable, directly addressed object may need no global search. An empty filtered candidate list cannot prove absence.

**Build the model view in this order.** Isolate the active modal and identify blocked background controls. Preserve the account, document, parent group, destructive context, cancel control and sibling distinctions. Collapse only inert anonymous wrappers in the projection, keeping raw ancestry and a traversal budget. Merge two presentations only when object, effect, destination and consequences coincide. Rank before applying the model's size limit. Report both provider omissions and projection omissions, with a scope for targeted expansion. Distinguish offscreen from hidden or disabled. Realizing or scrolling an item that moves the UI needs an authorized action.

Normalize common roles, state and actions, retaining the original native fields in a namespaced record. A custom control with unknown behavior stays unknown. A role name alone conveys no ability to invoke it.

## Resolve a candidate without losing context

1. Resolve a scoped ref or unique semantic locator first. Keep the full parent path, group, destination and claim of uniqueness on the device.
2. Filter actions by current capability, recipient policy and purpose. Exclude unsafe background candidates behind a modal. Keep useful offscreen labels for discovery with source tags. Expanding the list never grants a click.
3. Ask a chooser for a bounded ID or abstention if several eligible controls remain. If a visual fact is missing, follow the policy below. When a pointer supplies a point, hit-test the same surface and recover the underlying role, object, destination and possible action.
4. Do not silently replace a click with a semantic invoke. If hover, drag, focus or hit location matters, the two actions differ. Preserve the requested semantics, or decline.
5. Revalidate the dependencies immediately before dispatch. A late result never wins solely because it arrived first.

**Identity has two lifetimes.** A locator such as “the Right radio in Legend position for chart 42” can survive a replan. A reference such as `s92:e7` authorizes nothing and expires with its snapshot. Keep the mapping from ref to live handle inside the device. Re-resolve a locator to a fresh ref after a transition. Never silently move a queued action to a lookalike control.

**While the model thinks.** Record the facts on which this choice depends, including negative ones such as “no blocking modal.” Watch their versions. An unrelated incoming message outside the watched scope can leave the proposal valid if all dependencies and the original snapshot remain valid. A second matching Send control changes uniqueness. Recheck the query, account, destination, modal, focus and hit target as applicable. Invalidate a changed or unverifiable dependency. Never attach a new snapshot or epoch to the old answer.

**Deltas need a baseline.** Track the last acknowledged view per recipient, model context, policy and surface. Send changed nodes, removed IDs and the new snapshot ID. If a client misses a sequence number, changes model, loses history or lacks delta support, send a full permitted view. Use tile changes only within an already authorized capture. Never record a baseline just to test for changes. An unchanged image is only a scheduling hint.

**Pixel precision.** Keep a transform from the model input through padding, resize, crop, display scale and window origin to the driver's input space. Normalize once inside the adapter. Reject points in padded areas or outside the permitted region. Bind the point to its originating image, display, geometry and timestamp. Recheck foreground window, occlusion and hit target before physical input. Check a visual patch only on an authorized image route. Reobserve after scrolling, moving a window or changing monitors.

## Per-app and per-origin profiles

Start at **strict**. A trusted setting can grant a bounded exception for a recurring surface, so a drawing editor need not interrupt the user for every permitted color check. The broker still identifies the fact and minimum region on each read. The profile determines when a sensor is worth trying. Actual access depends on the effective grants.

| Profile | Start here | Largest additional capability |
|---|---|---|
| `strict` | Scoped structure, permitted commands and documents | No screen capture. A separately authorized source asset may still require OCR. |
| `adaptive` | AX, UIA, DOM, document or another structural source appropriate to the fact | A bounded still for a named gap after structural evidence proves insufficient |
| `visual` | Structure for ordinary controls. For a known pixel-only question, request the minimum permitted still immediately. | Skip futile tree recovery on a known framebuffer. No continuous sampling. |
| `temporal` | Prefer timestamps, traces or events. Use visual stills for static gaps. | A local time series for a missing motion fact, only with a separate live sampling grant |

### Resolve a profile

1. Authenticate the principal and application identity. Match `SurfaceKey` exactly within that account. Include canonical top-level origin and surface kind. Treat a native window as a verified app identity with the reserved origin `native`. For an embedded origin, require both scopes and take the narrower result. No wildcard domains, display-name matching or inheritance by a new account.
2. Load the current authenticated `ProfileBinding` or a trusted, explicit session exception for that key. A missing, expired, revoked, ambiguous or unverifiable binding defaults to strict. An explicit operator restriction cannot be overridden by a planner. An app update revalidates identity, region containment and excluded descendants before reusing a setting.
3. Intersect device, operator, parent, session request, live permission and route limits. Take the lower profile in table order and the lower acquisition ceiling in `off < region < surface`. Normalize any `off` or `strict` result to `strict/off`. The on-wire request and reply are normalized. A `surface` ceiling still requires justification for every acquired pixel.
4. Store `remote_images: false` in every persistent profile. A separate, short-lived export grant names the destination, data, purpose and expiry. Check field disclosure and retention terms independently. A remote planner alone never enables image export. With no eligible processor return `needs_evidence` before acquisition.
5. Recheck the surface, policy revision and sensitive exclusions just before acquisition and again before disclosure. On change, stop sampling, discard uncommitted buffers and request fresh evidence under the new binding. Do not infer grants from past approvals.

**Example.** A private canvas has `visual/region`. Its AX toolbar still supplies the tool name. A color inside the drawing can use one local region without a failed tree walk. A payment frame embedded in that same window has no exception. Its effective limit stays off. A cross-origin navigation invalidates the first region.

A `SamplingGrant` is device-local and bound to session, task, requirement, surface, policy revision, an opaque region, maximum rate, total frames and expiry. Start a monotonic timer before sampling. Enforce both spacing and remaining frames across retries. Stop at the earliest bound, satisfied predicate, ownership change or revocation. A grant is consumed by one sequence. Timed frames remain local. Record gaps even when the read ends early.

## Perception policy

Negotiate an acquisition ceiling when opening a session. `off` forbids agent-initiated screen capture, including previews, thumbnails, recording and debug traces. It must work with capture permission absent. `region` permits approved regions only. `surface` permits a bounded window or display. Streaming needs a separate time-bound grant specifying region, rate and duration. Upload is an independent decision.

A driver that captures a full screen then crops it cannot satisfy strict regional acquisition. Declare acquisition, retention and disclosure separately. Unknown behavior disqualifies a strict route. Source images and rendered files have their own access policies. Rendering a PDF locally can use vision while acquiring zero screen pixels.

The broker returns `needs_evidence` with the unresolved predicate, reason, allowed routes and disclosure estimate. A request to inspect a region is advisory. Trusted code verifies the subject, grant, task versions and purpose. In this example the session permits one local check of a displayed chart.

```json
{
  "v": 3, "request_id": "r82", "method": "inspect", "session": "ws7", "task": "chart42",
  "intent_rev": 3, "lease_epoch": 8, "policy_rev": "p17", "view_epoch": 32, "snapshot": "s93",
  "requirement": "R3", "subject": "chart42.legend", "predicate": "visible_without_clipping",
  "reason": "rendered_output", "source": "window_region",
  "processor": "local_layout", "return": "fact_only"
}
```

The device resolves the bounds and includes the plot edge needed to judge clipping. The returned evidence applies only to the rendered window. It cannot verify an exported file.

```json
{
  "v": 3, "request_id": "r82", "result": "satisfied",
  "evidence": [{
    "id": "ev56", "source": "window_region", "subject": "chart42.legend",
    "predicate": "visible_without_clipping", "value": true,
    "view_epoch": 32, "snapshot": "s93", "processor": "local_layout"
  }],
  "usage": {
    "screen_captures": 1, "capture_scope": "region", "local_pixel_reads": 1,
    "model_image_inputs": 0, "remote_image_bytes": 0,
    "remote_derived_fields": 0, "upstream_pixel_provenance": "unknown"
  }
}
```

**Evidence integrity.** Bind fields to source, lineage, object, scope, monotonic observation time, geometry, generation and sensitivity. A browser AX value and a DOM-derived accessibility snapshot can share one origin. Avoid counting them as independent votes. Inferred buttons get temporary visual targets distinct from native handles.

**Resolve conflicts by meaning.** The application owns the saved setting. The rendered artifact owns the appearance claim. If two sources disagree about the same fact, freeze dependent input, align timestamps and object identity, then reacquire independently. When sources describe different facts, preserve both. A saved setting and a clipped legend can both be true.

If the new fact and R2 remain current, `check` can close R3 and `status` can report `verified`. An exported artifact needs its own check. Never transfer the displayed result to a different subject.

**When to compare a label with its rendering.** Do so when live sources conflict, the consequence depends on visible text or a previously unreliable control leaves a relevant fact unresolved. An approved local crop may expose a misleading label. A text-free crop is inconclusive. A match supplies no authority. A disagreement freezes the step until independently resolved. Class 2 and 3 effects require stronger identity and consequence checks under chapter 05, even with a matching image.

**When timing is the missing fact.** First look for an event, media timestamp, progress value or trace that answers it. For a purely visual transition, grant a local sampler a region, time cap and frame budget. Increase sampling around the transition and record dropped frames and gaps. Keep only permitted derived events with their uncertainty. Purge temporary frames on stop, takeover or expiry. Two identical endpoint frames cannot rule out a flash in between. A claim about smoothness needs a suitable timing trace or adequate observation coverage.

## Fencing a visual action across time

Only use this path when a decision depends on an authorized visual observation. A semantic action that uses no frame follows its semantic view fences. A grant to sample a moving image cannot authorize input. A valid input lease cannot authorize sampling.

1. **Before capture**, verify the subject, minimum region, acquisition method, exclusion proof, processor grant and expiry. A path that necessarily reads excluded pixels is ineligible. Dropping a frame afterward cannot legitimize that acquisition.
2. **At acquisition**, bind an opaque frame token locally to session, surface, capture generation, view epoch, sequence, capture time, dimensions, scale, origin, rotation, transform revision and any required exclusion iteration. Record the active grant via the policy revision. Keep a bounded ring of permitted metadata. Raw pixels have a separate lifetime.
3. **At selection**, resolve the exact token. Require matching scope and geometry, a live grant, a verified exclusion configuration, no gap through that sequence and a capture time strictly newer than the last human input or ownership change. Reject evicted, future-dated and expired frames. Never substitute the latest frame under an old point.
4. **At dispatch**, reacquire the frame and policy checks under the input arbiter, verify the current hit target and deliver only the checked action. Every later segment still needs current permission. If interrupted, do not start a new gesture to finish the old one.

| Invalidation | Recovery |
|---|---|
| Display, DPI, crop, rotation, scaling, connection identity or exclusion generation changes | Close the capture generation and discard the ring and coordinate tokens. Revalidate grants, recreate the mapping and require a new observation. |
| Packet loss, decoder reset or explicit gap through sequence N | Advance the cutoff monotonically and clear cached frames. Require a provably independent, decodable frame newer than the cutoff. Keep the gap in temporal coverage. |
| Operator activity or takeover | Advance the monotonic change watermark. Reject equality as well as older observations. Revoke input ownership, release only safe owned edges and reacquire a lease after handback. |
| Unknown source time or excessive clock uncertainty | Withhold point delivery. Re-establish timing or use independently current semantics. Arrival time alone can make stale frames look fresh. |

**Remote clocks.** Prefer checking age on the capture device. Otherwise map source capture time to a bounded interval on the admission clock. Require the earliest possible capture later than the watermark, the latest no later than now, and the worst-case age within the configured limit. Include transport and queue delay. No useful bound means no safe coordinate action. The reference example uses a prevalidated single clock. Recheck disclosure before sending derived facts.

**Transport.** Give control and stop traffic a bounded independent path. Ordered commands and receipts carry their own session and sequence. Media may drop frames without blocking stop. Bind frames to their control epoch, propagate decoder gaps across channels and never assume arrival order across streams. A later clean frame can support a new decision but cannot prove nothing happened in the missing interval.

## Choose delivery per effect

| Surface | First choice | If that is insufficient |
|---|---|---|
| Structured integration permitted | Prefer a typed operation for an object-level task when side effects, user intent and readback match. Count it separately from native accessibility. | Stay on the UI if exercising the interface is part of the goal. |
| Web | Browser driver over CDP or another supported protocol, with DOM and accessibility locators | DOM or SVG details, focused input or native dialog handoff. Inspect pixels only for a missing visual fact. |
| macOS, Windows, Linux | AX, UI Automation, AT-SPI respectively, where supported | Recover the provider, scope or target first. Report permission limits and only request a crop when it could answer the question. |
| Mobile | Approved automation bridge, accessibility service or simulator driver advertising its permissions | Touch on a fresh, settled view only when the bridge permits it. Otherwise provide guidance. |
| VM or remote desktop | Device-side driver when available | Frame-bound vision and input with feedback latency checks. Disable unsafe gestures on stale feeds. |

Capabilities are live and per surface. A browser speaking the Chrome DevTools Protocol (CDP) can implement only part of the protocol. A desktop may expose a window tree while denying screen capture. A mobile OS can allow observation and prohibit injection. Offer a read-only, point-only or human-assisted path when the required action is unavailable.

A fallback can change the risk. A background semantic action might need no focus, while keyboard input affects whichever app has it. Switching delivery methods requires a fresh policy decision. Never fall back after an uncertain write until its effect is reconciled.

## Make background operation a contract

Each route declares its potential impact on focus, window order, cursor, keyboard, clipboard, scroll position, visible dialogs and unsaved edits. `background_only` excludes routes with unknown or disruptive effects on the user's active desktop. A native call that may raise a sheet fails this test even if it can address the target by ID. Prefer an authorized isolated session at open when it can reach the same state. Moving a live task requires a fresh binding. Otherwise return `needs_foreground` before acting. A preference for background operation can allow an explicitly permitted foreground route.

Treat app-published commands, including WebMCP tools, as untrusted descriptions. Map only approved operations with typed arguments, origin, account, effect and readback. An API save of an older disk copy is a poor substitute for exporting a window with unsaved changes. Do not silently attach to a live browser profile, inspect private traffic or invoke arbitrary app scripts.

Prefer direct value entry with independent readback. For focus-bound typing, check the focused field, send bounded chunks and wait for the expected echo, respecting composition. For authentication use a separate approved credential service or human takeover. Never type into an excluded field. Never read it back. Use a separate success signal. Clipboard fallback requires its own grant. Restore only state the runtime still owns, conditional on an unchanged generation. If ownership changed, leave the user's state alone.

## Wait for the consequence

Wait on the affected request, document revision, target property or dialog. Ignore unrelated network traffic, clocks, spinners and caret changes. A bounded local watcher may decide when to reread. Verify a specific predicate on the changed object. A quiet UI, a changed thumbnail or an accepted input does not close a requirement.

Keep two distinct failure outcomes. `needs_evidence` says which fact is missing and which permitted observations might help. `needs_foreground` says the observation may be adequate but the allowed delivery path cannot perform the action. Only a newly authorized route can change that result.
