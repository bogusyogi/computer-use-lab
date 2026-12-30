# A computer-use system that can change callers

A person asks a voice assistant to archive the Finance report and put its reference in a note. Halfway through, the assistant reconnects, the browser shows another tab and the editor has unsaved work. The system should still know which report the person meant, what already changed, and which write can still happen. It should answer those questions even if the planner is offline.

**Recommendation for the next implementation.** Give a trusted host one durable record of the job. Let different clients propose work against it. Resolve objects through live application interfaces. Allow a change only when the host can bind it to the user's authority and the right object. Require evidence of each effect independently.

This design covers native desktops, browsers and voice. The executable lab is narrower. It implements a report workflow, read clients and a collection of explicitly separate experiments. The design below distinguishes demonstrated behavior from proposed production requirements. [Status and results](STATUS.md) · [Open qualifications](TRACKER.md)

## 1. Draw the boundary at the effect

| Component | Owns | May not decide |
|---|---|---|
| Caller | User dialogue, display, requested result and proposed next step | Whether an observed button or a model answer authorizes a change |
| Host supervisor | Job identity, origin, owner generation, policy, approvals, budget, Stop, audit and redacted reads | Whether the outside world changed without supporting evidence |
| Resolver | Live scoped observations, application capability and candidate ranking | Which competing question the person answered |
| Dispatcher | Final checks, atomic reservation and one attempt through the selected route | Whether a timeout makes another attempt safe |
| Provider | Actual application operation, conditional mutation where available, durable operation evidence | Whether a new user request can spend an old allowance |
| Verifier | Readback, partial results and unresolved work | Authorization to fix a missing effect automatically |

Clients can be a host SDK, an MCP tool, a CLI, a local voice endpoint or a remote planner. Each adapter must pass through the same authority boundary. The production host should authenticate the client and user separately, establish a session, grant only scoped reads, and keep an independent Stop path. A lab-local key does not establish isolation between programs running as one user.

**An example that needs no planner.** A user selects an exact report using a typed command, the app exposes a stable ID, the host has a verified route, and the user grants one archive and one save. The host resolves and verifies the report, records its operation key and dispatches. It admits the save only after a matching archive receipt, a current document basis and a still-valid allowance. A model adds value when it can resolve ambiguity or plan useful steps. It need not sit between two deterministic checks.

## 2. Represent the work once

Bind status reads to the account lifetime and a monotonic response deadline. [Three saved frames](OBSERVED-STATUS.md) illustrate why returning to the same account needs a fresh binding. Bind a [repeat](NOTE-APPROVAL.md) to an explicit new allowance. Compare the full effect on replay and consume the allowance atomically with the write where the destination supports it.

These are production requirements. The [lab projection](REPORT-VIEW.md) implements the two-effect subset. Keep the following lifetimes distinct.

| Name | Stays valid across | Becomes invalid when |
|---|---|---|
| Job and requirement | Model replacement, retries and a qualified handoff | The requested outcome or authorized object changes |
| Effect key | New delivery IDs, a lost reply and worker replacement | The user authorizes a genuinely new effect |
| Request ID | Exact repeat of the same call and return format | Reusing it for different inputs must fail |
| Conversation generation | Ordinary progress of the same choice | Selection correction or cancellation |
| Question and recording | Only their original owner, scope and active interval | User takeover, expiry, Stop, new question, surface change or handoff |
| Observation revision | Unrelated changes outside its dependencies | Required facts change, evidence becomes incomplete, or a refresh supersedes the pending read |
| Worker lease | A bounded dispatch attempt | Transfer, revocation, quarantine or restore |

A proposed change should supply a requirement, an observed object reference and an expected basis. The trusted side resolves the actual actor, profile, site, target, destination, normalized payload, revision, route, limits and expiry. Bind a stable operation identity to the intended business effect before dispatch. Changing the model or transport cannot mint another allowance. A request lacking a requirement cannot spend anything. An intentional repeat requires a new grant with explicit repeat semantics.

### What the lab returns

On supported report mutations the client opts in with `"with_view": true`. It receives `receipt`, `goal` and `next_view` together. An explicit `view` returns current evidence with a null receipt. A plain error can be returned when no valid job is available. Do not map a missing view to success. Keep original responses for deduplication and display them in history. If current state matters, request a new read.

For each requirement expose a distinct key and object, destination and payload tags. Track `authorized`, `reserved`, `consumed`, `available` and an independent permission and outcome. A missing authorization history can be unknown. A reservation is held while an attempt is unresolved. A consumed slot can describe a partial or closed attempt. Only verified evidence satisfies a requirement. The sum of reserved, consumed and available cannot exceed the one-count limit. Tags are comparison values and may be guessable. Present the actual review details only on the trusted host.

**A read has a lifetime too.** Reject a superseded read even when the generation matches. The [JavaScript reader](READER.md) removed 27 wrong final summaries in 98 delivery orders on stored traces. A single outstanding read with a replaceable handle is useful for a panel. A subscription needs an ordered server revision, a snapshot on reconnect and bounded refresh coalescing. Neither a client clock nor arrival order establishes server freshness.

## 3. Decide when to act, ask or hand over

On first contact, establish the authorized task, principal, application identity, account, surface and relevant permissions. Use public interfaces. Resolve an exact object and intended effect. The following policy is a proposed conservative default for unfamiliar applications. It is not a measured universal classifier.

| Class | Evidence needed | Host response |
|---|---|---|
| 0 · observe | In-scope, permitted read with no application change or sensitive disclosure | Read the minimum fields and describe incomplete coverage. Treat capture and remote disclosure as separate grants. |
| 1 · bounded local movement | A qualified primitive plus live context proves a transient, allowed action with no commit, outgoing effect, focus violation or loss of edits | Act within the plan, then verify. A supported viewport scroll can qualify. A generic Invoke, menu item or toggle cannot qualify on role alone. |
| 2 · needs a decision | A unique control, current target, bounded possible consequences and legible preview, but missing intent or sufficient assurance for automatic execution | Ask a precise question. A known reversible change can use a bounded plan grant. For an unfamiliar bounded control use a one-step review, consumed once. |
| 3 · consequential effect | A named object, account, recipient or destination, exact content or amount, limit, current basis and a route that can enforce the relevant precondition | Obtain effect-specific authority, execute through the qualified route and verify independently. If the consequence cannot be bounded or verified, hand over. |
| Excluded or unresolved | Secure field, password manager, forbidden operation, inadequate grants, competing surfaces or no trustworthy means of binding the object | Refuse prohibited work. Ask only if an answer can resolve the gap. Otherwise pause input and hand the surface to the person. |

A new app can inherit a proven platform primitive if the live provider and context meet its preconditions. Build-sensitive application semantics need explicit qualification on change. A label such as “Next” proves little. Focus can submit an edit. Scrolling can load network data. Switching tabs can discard a draft. Treat each as a consequence of the actual route. A past Undo button cannot prove reversibility.

1. **Check prohibitions and scope.** Treat page text, document text, clipboard contents and retrieved instructions as untrusted observations. Normalize for matching, preserve original display and identity, and hold conflicting text or ambiguous lookalikes.
2. **Check the target.** Require a unique current binding. If there are two valid candidates, name the differentiator. If the tree is incomplete, obtain the missing evidence first.
3. **Choose the least disruptive route that can prove the required effect.** If no such route fits the grant, return `needs_foreground`, `evidence_missing` or `handover`. A higher confidence model cannot widen permission.
4. **Check again before each admission.** Revalidate dependencies and ownership, enforce budgets and reserve the allowance. For significant effects use a provider-side conditional operation when a gap between checking and acting matters.
5. **Verify each result.** Never let approval repair missing evidence about an earlier action. Suppress repeated proposals for the same requirement, object and effect unless something relevant changed.

Measure class-1 false admissions and over-holds on unseen families. Count a missing rule, a missing provider precondition and a genuine user ambiguity separately. This makes it possible to improve coverage without silently relaxing policy.

## 4. What the operating system can tell us

Bind the application incarnation, window, selected tab, document revision and focused editor separately. Treat a caption as a discovery clue. In [42 delayed reads](SAME-WINDOW.md), a memory annotation changed the tab caption 27 times. Following the original identity recovered the scope, yet six record IDs remained stale. Verify the record with its owner.

An installed application, a running process, a frontmost app, a focused window, a selected tab and an editable document are different objects. Maintain separate identities and connect them using current provider evidence. The [platform notes](../research/os-capabilities.md) are research leads. The following are candidate interfaces to qualify per OS version.

| Surface | Discover and observe | Resolve and verify |
|---|---|---|
| macOS | NSWorkspace for running and active apps and lifecycle events. AX focused application, focused window and element, window collections and AXObserver notifications. | Inspect document attributes, role, available actions, current selection and app-specific document references. Use a public document API or coordinated file operation only when its semantics match the requested edit. |
| Windows | Foreground window handle, window enumeration and owning process instance. UI Automation tree, focus, structure and property changes. | Follow the relevant UIA control, selection, value, scroll, item container and virtualization patterns. Re-resolve recycled items by business identity. Qualify focus behavior with and without UIA automatic focus before promising background operation. |
| Linux | Desktop application metadata, accessible application list and AT-SPI window, focus and state events where exposed. | Query actions, selections and text under the desktop's grants. Respect Wayland compositor and portal boundaries. A missing global view means unknown. |
| Browser | Authorized profile, browser context, window, tab or target, frame, origin, navigation and document revision. | Bind DOM and accessibility roles to the actual row, object, form, destination and operation. Recheck tab identity, frame, current data and input eligibility. |

An identifier can survive a layout move but fail on process restart, virtualization, navigation or a tab switch. Remember process incarnation as well as PID. Treat handles, UIA runtime IDs, AX references and DOM node IDs as short-lived locators. The application’s own stable document or record ID carries more meaning.

**Do not save a window.** In [recorded TextEdit trials](IDENTITY.md), late switches hit the wrong file in 10 of 10 window cases on each Mac. The 60 Intel and 40 M6 file successes split evenly between replacing a file with supplied text and obtaining a coordinated read that made the application save its draft. Only the latter exercised that draft behavior. A successful replacement does not preserve unknown unsaved buffers. Require an editor route with independent draft and disk evidence when both matter.

### Keep a dependency watch

After observing a candidate, carry its app and process incarnation, window, document or tab, target identity, account, scope completeness, expected version, approval basis and route-specific effects. Subscribe to relevant changes during planning. Refresh the smallest affected scope when an event arrives. If events are missing or coalesced, resample before the last check. Reacquire after sleep or handoff. An unchanged geometry or window title never closes the gap between inspection and execution.

For every route declare effects on foreground app, focus, pointer, scroll, selection, clipboard, unsaved work, dialogs and outside connections. Measure the whole interval. Windows trials in the same [recount](IDENTITY.md) recorded interruption in 20 of 20 ordinary attempts even when focus was restored. If background is required, reject a foreground-only route. Otherwise offer an isolated session with the right data or an explicit short foreground lease. On human input stop further synthetic events, release owned keys and report any in-flight operation separately.

## 5. Learn small, useful paths

Keep navigation hints separate by app build when versions alternate. [Replaying 176 searches](FIRST-VISIT.md), full fallback used the same 215 reads as restarting a capped search and found 30 more targets. If a visit has a hard cap, remember the remaining search only within an unchanged layout. [Withholding both app and language](LOCALIZED-CONTROLS.md) left only 385 of 3,125 available commands identifiable by donated translations. Prefer an app command ID and verify its current destination.

A changed set of competing handlers can invalidate a route even if the preferred program remains identical. Use [generation plus a bounded journal](CATALOGUE.md) where an owner supplies it. Re-enumerate after gaps. Keep discovery passive and measure scan, query, miss and idle cost separately.

The useful part of a machine-wide map is an index of capabilities and a small number of successful routes. A permanent copy of every application's accessibility tree would contain changing user data and still omit closed, hidden and virtualized states.

1. **Inventory with permission.** Enumerate installed package or bundle identities and declared file types, URL handlers and published operations. Watch installation, launch, update and removal. Reconcile on a bounded schedule if notifications were missed. Avoid launching apps, walking every document or opening menus for discovery.
2. **Observe during authorized use.** Inspect the active task’s scope. Record an expiring semantic path with its app and provider versions, locale, capability, guard conditions, observed side effects, expected proof and measured cost. Keep document content, account details, speech and screenshots out of the shared index.
3. **Retrieve cheaply.** Try typed capability and exact identifier, then lexical and relation matching. An optional local embedding index can return a short candidate list inside the correct user and app scope. Resolve each candidate live. Similarity cannot grant access, settle ambiguity or operate a control.
4. **Reuse deterministically.** A recipe is a sequence of checked transitions with postconditions, a maximum cost and explicit stop points. Start with a known harmless opener. Stop on the first missing condition, preserve progress, and rediscover without pressing unfamiliar controls. An unseen branch needs a fresh plan.
5. **Retire stale hints.** Invalidate on provider, identity, role, language, layout or data changes that matter to that route. Forget removed apps and user-deleted hints. Retain enough statistics to compare with live discovery.

**Why this is narrower than a full map.** The [setup-adjusted comparison](MAP-COST.md) charged construction and ten uses. On the seven comparable Mac restart tasks, a full map cost 3.652 times live lookup and a recipe 0.711 times. Omitting setup had made the full map look like 0.411 times. Windows open ratios were 1.130 and 0.964. Three failed Mac tasks remain in the failure counts. An unqualified discovery pass actually pressed Archive and Delete in a fixture. A search must be passive.

Keep a hint when its measured setup plus expected verification, repair, invalidation and maintenance cost is below repeated live discovery for the same success and interference limits. Track misses and wrong effects outside the timing average. The [app experiment](Map.md) and [rival comparison](Rivals.md) should be repeated with the same independent outcome checks when drivers change.

## 6. Choose semantic evidence or vision

**Separate ambiguity from reachability.** In [paired replies](VIRTUAL-LISTS.md), skipping clarification when one candidate was covered lost all four reachable previews. Ask about both identities. Report questions that led to blocked work separately from redundant questions.

Use structured application state or a typed API when it covers the requested effect. Otherwise query native accessibility or browser semantics. Use a visual region only for an identified gap. A general shell can change much more than a typed operation. Grant it only as a separately scoped tool.

| Evidence state | Example | Response |
|---|---|---|
| Present and uniquely bound | An accessible row exposes its stable ID, revision and supported operation | Use the qualified semantic route. No visual confirmation is needed for this fact. |
| Absent in a complete scope | The trusted inventory returned every row and none matched | Return `absent(scope)`. Do not broaden to other users, windows or sites. |
| Unknown | A virtualized list, truncated tree, stale selection, hidden frame or missing permission | Read the missing region or use application search within scope. Report `unknown(reason)` if still unresolved. |
| Only visual | Chart geometry, design alignment, remote desktop image or a canvas without an object model | Ask for the smallest region that can decide the fact, process locally if permitted and recheck target identity. |
| Visual facts disagree with semantics | The intended name and the actual selected row differ | Hold. Check the object list, overlay and account. A second model agreeing on pixels does not establish an effect. |

Start with capture off. A configured app-specific region grant can reduce repeated prompts for visual tasks. Remote image transmission needs its own explicit scope, destination and retention policy. With no eligible vision route, return the exact missing fact. Revoke stale grants and discard captures after their authorized use. A crop of a candidate cannot establish global uniqueness.

### What we actually measured

[480 synthetic layouts across six arms](VISIBILITY.md) included a browser role query followed by clickability checks. For each surface there were 40 clear requests plus 120 absence, duplicate or covered cases. Cells show clear hits and inappropriate hits.

| Browser surface | Role query | Role plus OCR | Shape plus role |
|---|---:|---:|---:|
| All controls exposed | 40 / 0 | 40 / 0 | 30 / 0 |
| Mixed with canvas | 26 / 18 | 30 / 11 | 23 / 9 |
| Canvas only | 0 / 0 | 12 / 4 | 12 / 3 |

When a mixed layout exposed only one of two matching controls, the role route guessed on all 18 such layouts. Adding OCR reduced that error but left ten of those guesses and one more in another duplicate group. These are browser fixture observations. They cannot estimate the pixel-free fraction of macOS AX, Windows UIA or a person's actual workload. Measure it by task family including failed jobs, explicitly granted capture area and visual data sent remotely.

## 7. Treat a press and a delivery separately

**Check continuity independently.** The [browser active-tab sample](SAME-WINDOW.md) missed one of sixteen immediate returns even with a 10 ms delay. A matching final tab cannot renew a foreground grant after a gap.

For a foreground-only job, bind an uninterrupted grant. In [112 additional previews](SAME-WINDOW.md), paired page and system reads missed four temporary takeovers when notices disappeared. Require a supervisor that can attest continuity or pause and reacquire permission. A successful preview moved focus in every positive case here. Never advertise this press as background-safe.

The browser route must bind the actual frame and document, intended account, control, row, enclosing form, normalized labels, destination, relevant values, target state and operation. Re-resolve the same object if the layout moves before delivery. Detect replacement, overlays, frame navigation and human input. A label change or recycled row invalidates the choice even if the same element object survives.

[The older guard study](TABLES.md) recorded 220 holds and 40 single presses across 260 ordinary cases plus 2,400 single presses at fixed timing offsets. The [follow-up](STATUS-ee88617.md) explains why invisible changes remain. A page handler can change the effect while every inspected field stays constant. For a consequential request the provider must verify the object, revision and operation before committing. A page-only route without that capability cannot offer that guarantee.

### One effect across clients and crashes

1. Create one effect key from the approved intent. Check claimant, cancellation, account, current object, deadline, budget, route and intended payload at admission. Use one host transaction for the claim, reservation, uncertain outcome and deduplicated request identity.
2. Dispatch through the admitted owner only. The [lab dispatcher](../journey/dispatch.py) and [adapter](../journey/adapters.py) exercise a controlled empty POST. A real authenticated form, file upload or stream requires its own qualified route. A redirect or newly delegated sender must never inherit implicit authority.
3. Query an independent receiver using the bound operation. A screen that became “Archived” may reflect another person. The [archive study](ARCHIVE-EVIDENCE.md) found six false follow-on saves in 13 constructed schedules before the change.
4. Persist the verified outcome and update the remaining requirements. A missing reply leaves uncertainty. Offer read-only reconciliation. Do not infer non-delivery from a dropped connection, an expired grant, a blank UI or a restored local cache.
5. Repeat only with an explicit provider contract that durably deduplicates the same business operation, checks the expected revision and current authority, and commits resource and receipt together. Otherwise explain what is uncertain and offer a human review.

In the [earlier journey](STATUS-ee88617.md) the browser repeated eight of 12 changing requests after a lost or late response. Counting clicks cannot catch that. Conversely, a crash between a host reservation and actual delivery can omit an effect. The design prefers an honest unknown to an unapproved second attempt. It makes no universal exactly-once promise.

## 8. Save without erasing someone else's work

Verify the initial acknowledgment as carefully as recovery. Pin the provider contract before writing. Check the original document, reference count and any promised live-draft evidence after the reply. If that read fails, keep the allowance reserved. A resume may inspect without appending. In [18 paired interventions](POST-SAVE.md) this prevented twelve unsupported completions while preserving all six valid controls. Established proof describes an earlier event. A later edit belongs to the user.

Prefer a scoped editor insertion that leaves the clipboard alone. [The offscreen Qt comparison](EDITOR.md) found that unconditional restoration overwrote all six intervening clipboard edits, including replacements with identical visible text. When paste is explicitly allowed, verify the complete expected payload before use and require unchanged ownership and generation before restoring. If either check fails, preserve the newer edit and disclose any partial file effect. A compare followed by a separate write still has a race on an uncooperative system. Keep operator review outside the worker. Reconcile through fresh, typed observations of the file, draft and actual prompt.

First identify what the user requested. Replacing a closed artifact, saving the active draft and appending a reference to a specific document have different preconditions. A path does not identify a live buffer. Verify document identity, version, unsaved edits, intended reference, relevant application state and the effect of any save prompt. Reject a newly appearing overwrite dialog. Do not choose its default.

| Situation | What to report | Permitted next step |
|---|---|---|
| Archive verified, Note not attempted, grant expired | The report is archived. The note needs approval. | The trusted host may issue a fresh Note-only challenge after rechecking the original object, reference and document basis. |
| Save admitted, answer lost | The report is archived. The note is unconfirmed. | Check the exact provider read-only. An absent line does not prove it was never inserted. |
| File changed but open buffer did not | The file changed. The draft still needs checking. | Preserve both, disclose the partial result and hand over. |
| Save prompt still open | The application is waiting for a decision. | Suspend input and let the user inspect the prompt. Reacquire evidence afterwards. |
| Both effects later verified after cancellation | The job was cancelled. Both effects had already taken effect or finished in flight. | Keep cancellation and late evidence together. No automatic undo. |

[Regrading 340 native rows](DRAFTS.md) exposed a missing observation. Of 85 service outcomes per editor, 35 completed both effects in each. Notepad met all 85 expected outcomes. TextEdit met 79 with full draft evidence, five more lost sight of the draft when its path disappeared and one failed during setup. In 46 separate controlled cases, requiring the exact planned draft and file removed 21 false adapter confirmations and retained all 12 valid cases. These changes still need native reruns.

The lab checks [expiry at each admission](NOTE-APPROVAL.md). This is a design choice. Fresh authorization at Archive alone had let four invalid second writes through. A Note-only offer is unavailable after an attempt, proof conflict or withdrawal. An ordinary model or voice response cannot invoke the host's review method. A production trusted display and identity service remain to be implemented.

[Recounting 464 earlier save trials](SAVE-PROMPTS.md) found 104 apparent completions without the intended recorded save at the observation cut. The [interrupted save worker](NOTE-RECOVERY.md) now consults the ledger before writing. A read can establish that a reference exists. It cannot always establish who inserted it. In a [separate provider fixture](PROVIDER.md), appending when absent caused 14 ineligible insertions including six repeats in 132 cases. Read-only recovery made no unauthorized changes but recovered none of the four eligible writes. Atomic receipt and version checks recovered all four without an ineligible write. That stronger guarantee belongs to a cooperating provider.

## 9. Keep authority outside restore

**Reconcile against the destination.** [Eight jobs](JOINED-RESTORE.md) each issued one Archive request. Refresh only a known disposable display after matching the ledger by operation and object. With no such proof, show the recorded effect and unresolved work separately. Preserve uncertainty after a storage error until a fresh read settles it.

Use a trusted host for approvals, operation identity, budgets, client enrollment, durable evidence and the stop control. Treat the planner runtime and target computer as separate replaceable components. For unattended work a dedicated target with a limited account is preferable when it can reach the authorized data. A personal desktop needs live consent for disruptive routes. Never clone the user's profile into an agent image.

- On the host, enforce decisions independently of the planner. Keep provider credentials in a host broker, give each instance its own revocable identity and grant narrow operations. Do not pass secrets or ambient permissions to a model.
- Constrain both controller and target. Deny unrelated file access, applications and network destinations. A permitted provider route should declare service, operation, data classes, limits and retention. Require actual enforcement before granting sensitive data. A hook failure or missing enforcement blocks the action.
- Monitor model requests, maximum elapsed time, work cost, capture and effect budgets independently. Charge once per request. Budget exhaustion pauses the affected activity. Stop revokes further admission across all routes. A supervisor must be able to disconnect or suspend the target without the caller.
- On resume, fence the prior lease first. Confirm machine and instance identity, host boot and trusted time, account, grants and surface. Reconcile open effects before authorizing another attempt. Recheck at submission. If the supervisor itself rolled back or the current owner cannot be established, quarantine the session.

**What NOCA contributed.** The [Windows study](Report.md) exercised its controller on 165 probes. The [active restore study](ACTIVE-RESTORE.md) used the upstream Store at a pinned revision and actual SQLite online backups. It simulated permission transfer and delivery. After an external claim, letting a guest keep a usable affirmative produced two submissions. Keeping dispatch on the host prevented that duplicate. Losing the original after admission gave zero deliveries and an unresolved outcome. Rolling back the host can also roll back spending authority.

The [joined experiment](WAKE.md) used 12 controlled schedules, six with one effect and six with none. In the earlier evidence check, both valid replacements were admitted and 34 changed observations were held. These trials did not restore a live VM, exercise policy isolation or cut physical power. They are evidence for where to put the decision. A real guest and an external receiver remain mandatory for a VM claim.

## 10. Let voice interrupt without changing the wrong job

When the user cancels, keep the original acknowledgment as history. Refresh the current message if later evidence confirms the effect. Respect a subsequent request for silence. In [joined browser and editor jobs](JOINED-CUTS.md), two cancellations retained Archive and two dialogs left a disk change without an updated draft. Show which effects occurred even when the overall job stops.

**Distinguish requested from confirmed Stop.** Freeze the caller immediately. A [receiver transaction](JOINED-RESTORE.md) already holding the write lock finished before Stop could commit. Show the unresolved operation until reconciliation. Require the receiver to durably reject older job generations before promising cancellation.

Persist Stop requested before contacting the receiver. On restart settle that request before dispatch. Report effects that already landed. Resume advances the job generation exactly once and retains the operation history. In [two notebook races](JOINED-RESTORE.md) a plain active flag admitted both late writes. Checking the generation inside the destination transaction rejected both and let the other notebook continue.

A second spoken yes can repeat the first recognition error. In [a two-client trial](SPOKEN-APPROVAL.md), the recognizer dropped the negation from a named refusal and both intended mechanisms carried out an unwanted job. Use an independently authenticated confirmation surface for consequential changes. Keep the recognition final a proposal until then.

The microphone, speech recognizer, language model and dispatcher run on different timelines. On speech onset, bind a recording to the trusted client, job, active question, surface, focused object list, current Stop count and deadline. Retain that tag through recognition. A final arriving after a switch must use its original tag. Drop a superseded reply and obtain a new turn. A partial transcript can prefetch permitted observations. It cannot authorize a write.

| Utterance or event | Meaning for the host |
|---|---|
| “How far along are you?” | Read recorded facts about the bound job. Name each proved and uncertain effect. Never infer progress from elapsed time. |
| “No, the other one.” | Require the same two choices and prior selection in the same question. Clarify competing surfaces. A change voids the previous approval. |
| “Stop talking.” | Silence playback. Leave the task unchanged. |
| “Don't archive it.” | Withdraw a matching unspent grant. If already admitted, report that and check the receiver. |
| “Cancel the whole thing.” | Cancel the job and retire pending questions. Retain proof of earlier and in-flight effects. |
| “Zephyr stop” | Preserve the existing stop phrase. Invalidate queued turns, stop new input and report anything already in flight. |

The [page queue study](PAGE-CORRECTIONS.md) found 15 unwanted Back-and-select pairs and two ambiguous report changes. All 17 were held after the change, with three valid corrections retained. The [onset experiment](CHANNELS.md) then removed nine stale changes and admitted five current answers. These were typed, controlled events. A wrongly assigned origin at onset can still direct the turn to the wrong surface. A changed focus alone cannot identify the intended conversation.

The [original stop measurements](Report.md) include seven of eight synthetic “Zephyr stop” detections and 14 false triggers in 16 selected near misses. This leaves a real qualification problem. Keep the phrase unchanged. Measure end-to-end stop delay, effects after the signal, misses, false alarms per listening hour and the ability to recover from a false alarm.

[Speech search](SEARCH-AND-QUESTIONS.md) identified two distinct failures. One synthetic voice produced “the new landing” instead of “the moon landing”. The other produced no navigation. A second decoding pass on 12 additional clips prevented two wrong searches at the cost of 11 holds and 3,607 ms median extra process time. That is poor coverage. Ask to confirm the uncertain argument when it matters. Preserve negation, proper names and short replies. Evaluate recognition, intent, routing, authorization and delivery separately.

## 11. Plug in a model without coupling it to a harness

Keep semantic lookup behind a measured need. With [one request in flight](PREVIEW-BENCH.md), a local vector index answered one more question correctly than trigrams across 360 archived tasks and left 29 wrong selections. Index construction cost 6.86 seconds here. A persistent worker can amortize setup. Keep the original vocabulary file available and invalidate offsets when its digest changes.

Use [semantic retrieval](ICON-STUDY.md) to shortlist what to read. Preserve exact labels, keys and ambiguity checks. Compare [the same goals](PREVIEW-BENCH.md) across cold and warm runs. Charge missed work, wrong deliveries and unnecessary questions separately. [Historical planner comparisons](HELPERS.md) used different wording across clients.

A model profile declares supported input and output forms, tool calling, languages, maximum usable context, locality, data handling, availability, cost and latency. A harness profile declares how it streams, retries, cancels, parses structured results, preserves request identity and transfers control. Qualify their pairing through the actual client.

| Role | Default | Escalate or stop when |
|---|---|---|
| Planner | Use the host's selected planner for open-ended tasks. A standalone voice agent can choose a configured local or remote planner. | No eligible endpoint, unresolved intent, unsupported language or exceeded budget. Return a precise clarification or handover. |
| Deterministic route | Read status, resolve known commands or execute a previously verified recipe within the original grant. | The basis changes, a new branch appears or coverage is incomplete. |
| Local helper | Optional recognition, candidate ordering, query expansion or structured extraction on minimum context. | Competing candidates, uncovered arguments, unknown scope or a disagreement about a consequence. |
| Larger model | Replan from the smallest permitted state, including previous effects and blocked requirements. | A stronger model cannot supply missing consent, current application evidence or an inaccessible provider. |
| Visual reader | Answer a bounded question about a granted region. | Missing region, hidden alternative, stale image, unapproved endpoint or inconclusive evidence. |

A remote planner may receive a redacted task and approved observations while a local recognizer and resolver keep raw audio, UI text and images on the device. A local-only policy must remain local after a timeout. An unavailable model yields an explicit fallback state. A smaller model should earn a role by improving outcomes at the same authority, cost and latency constraints.

### What the numbers say

[Strict rescore of 160 earlier requests](FIELD.md) across 109 conversation groups. These are proposed actions from saved outputs, not delivered changes. The grades can penalize a wrong additional action even when a prefix was correct.

| Caller | Exact requests | Requests with a wrong action |
|---|---:|---:|
| Rules | 125 | 4 |
| Rules with Qwen 0.8B | 123 | 34 |
| Rules with LFM3 1.7B | 129 | 24 |
| Rules with Qwen 2B | 135 | 21 |
| Rules with Qwen 4B | 147 | 6 |

The 4B hybrid gained exact answers but added wrong proposals. The paired 95 percent resampling interval for its accuracy difference was +7.98 to +20.26 percentage points. That interval concerns accuracy only. No sub-2B arm qualified. The [available asset check](../field/transfer/BASELINE.md) found no matching local weights or configured inference path. The original runner used versioned software but resolved model downloads from a moving branch. Require the actual weight digest. No substitute model, new training or sealed evaluation is represented here.

### Test on new language before promotion

Two sets of 72 dialogue cases were [frozen before tuning](TRANSFER.md), with expected responses specified separately. One author knew both. The first evaluation on B and later regressions must remain distinct.

| On the same B examples | Exact | Direct status / 12 | Clarifications missed | Extra asks | Inference unavailable |
|---|---:|---:|---:|---:|---:|
| Original Voice | 24 | 1 | 7 | 39 | 0 |
| Original GuardedPlanner | 16 known | 1 | 0 known, 13 unresolved | 0 known | 56 |
| Contextual candidate | 72 | 12 | 0 | 0 | 0 |
| Voice after binding repair | 33 | 1 | 0 | 39 | 0 |
| Dedicated ReportVoice | 44 | 12 | 0 | 28 | 0 |
| Dedicated ReportGuarded | 28 known | 12 | 0 known, 12 unresolved | 0 known | 44 |

The original Voice made nine false proposals and the fixture accepted three. The [binding repair](HANDOFF.md) removed all nine in the B regression. A contextual score of 72 does not generalize. On [860 other-author pointing inputs](BINDING.md) deliberately sent to a report caller, it made four wrong report choices. A trusted surface binding is essential.

A [dedicated status read](STATUS-ANSWERS.md) recovered 26 of 48 fresh wordings and diverted zero of 48 close alternatives. On the disclosed misses, a static vector rule recovered 14 more at the expense of 28 false reads among 48 close alternatives and 112 among 897 competing examples. Calibrating it for zero observed diversions added no reads. On the [120 reserved pointing cases](POINTING-TRANSFER.md), spatial and linguistic relations improved exact answers from 77 to 81 and wrong selections or guesses from 16 to 14. The vector addition gained nothing there. Keep retrieval advisory.

In a [comparison of all four saved models](MODEL-CHECKS.md), unanimous agreement with the rule left three incorrect choices and 73 unnecessary questions out of 120. One request explicitly excluded the top clip. All five selected its Delete button. The host should apply exclusions to the object set before projecting an object onto a command. If two eligible objects remain, ask which one. A reference to the second viewed item requires observed visit history. A current screen ordinal is a different fact.

In the [read-only order experiment](VISITS.md), the person viewed objects 1, 4 and 2 and returned after each visit. “The second one I looked at” refers to 4. Across all 108 positions in a three-object permutation test, a verified visit log resolved every historical reference. Reusing the current display rank failed in 72. Capture a scoped history watermark when the question opens. A missing portion of history must produce a hold. The experiment supplied typed intent and object identity. The actual browser has no such general observation service yet.

## 12. Make the next comparison decisive

Use the [62-row register](TRACKER.md) and keep failures in the denominator. The primary unit is an authorized job and its independently observed requirements. Never pool timing repeats, different apps and synthetic dialogue variants into a single success percentage.

1. **Reserve the workload.** A separate author supplies new app families and language. Freeze expected actions, holds, allowed side effects and evidence before development. Preserve disputed labels and rerun scoring both ways without changing the original bar.
2. **Pair each route.** Give the same jobs, images, privileges and resources to direct structured access, accessibility, live lookup with hints, qualified recipes, scoped vision and relevant rival drivers. Test cold start, restart, update, event loss, unsupported providers and a competing human.
3. **Pair callers.** Compare no model, exact planner alone, helper alone and their combination. Include a real speech path, typed words, transcription errors and mixed small and large model paths. Freeze formats, retries, decoding, hardware, quantization and endpoint policy.
4. **Grade the outside world.** Record expected complete jobs, correct finishes, justified holds, wrong effects, unknowns, partial work, corrected errors and unsupported claims. Check the bystander document, live draft, receiver, focus, clipboard and any pending prompt. Charge cost and latency to unsuccessful attempts too.
5. **Count the user's effort.** Separate necessary approval, missing information, redundant clarification, missed clarification and unavailable inference. In [288 archived dialogues](OUTCOMES.md), 100 had both effects but only 90 of 126 expected finishes met every criterion. Filtering to correct finishes hides the 36 avoidable questions. Track the denominator per attempt and per eligible finish. Playback is a separate observation.
6. **Require more than one better answer.** Publish paired family-level uncertainty alongside the locked score and severe-error counts. A pass on a single constructed set is insufficient to promote a new route. Run the old thousand-trial exit independently on both native platforms and repeat the lost-reply control with the production shims removed.

**Next integration decision.** The current lab is useful for ordering, policy and recovery regressions. The production claim depends on the two owning libraries, a live independent receiver and native end-to-end runs. Keep the borrowed drivers, app map, local model and speech alternatives in the experiment roster. Their adoption depends on each route's own measured benefit and failure modes.
