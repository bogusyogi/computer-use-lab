# Architecture and ownership

“Export the October chart, check the legend fits, and stop before sending.” A browser control selects the chart. A native sheet may own the save. The exported file is the right place to check the legend. The architecture must keep each operation independently verifiable and prevent sending without new authority.

## Design in one view

```text
 User or app        Agent harness       Workflow or test runner
      │                  │                       │
      └────────── MCP · CLI · SDK · RPC ─────────┘
                         │
                Typed session protocol
                 ╱                 ╲
       Direct control          Optional task runner
       Caller plans            Plans and checkpoints
                 ╲                 ╱        ↕
                  ╲               ╱      Model router
                   ╲             ╱       local · API · host
              Device runtime  ◀───────  proposals only
              ├─ scoped evidence, provenance and local handles
              ├─ versioned effect rules and per-surface policy
              ├─ grants, handoff and exclusive input
              ├─ subject binding, effect limits and pending delivery
              ├─ dispatch journal and verification
              └─ adapters
                 ├─ native accessibility and browser structure
                 ├─ scoped app and document integrations
                 └─ screen, keyboard, pointer or touch
```

The device service runs without a model. A user with an existing planning harness keeps it in charge. A client with only speech recognition can pass a final instruction to the runner. The same service also works with a script and screen recording permission withheld.

| Component | Owns | Boundary |
|---|---|---|
| Binding | Tool presentation, transport, event cursors, schema conversion | Cannot create consent or refresh an old proposal by changing its versions |
| Controller | One task or leased subgoal, proposed steps, budget | Same rights for a supplied host and the built-in runner |
| Model broker | Role selection, endpoint eligibility, usage | Receives permitted projections. Returns proposals only |
| Device service | Authoritative task, evidence, permission and action state | Only component allowed to admit input to a driver |
| Trusted operator interface | Scope, visible destination, approvals, corrections, local stop | Outside the controlled app and model conversation |
| Driver | Platform capabilities, live resolution, dispatch and evidence | Cannot silently retry writes, acquire extra data or relax policy |

Use OS-authenticated sockets or named pipes. A stdio client can be a thin proxy. Keep adapters and untrusted extensions out of the privileged process. A remote device gets its own service and final checks behind a mutually authenticated encrypted gateway. Never expose a browser debugging endpoint. The stop path stays on the device.

## Edition 10 · Generated bindings

The [tool compiler](17-generated-tools.md) produces candidate records before publishing any callable interface. D43 separates discovery from qualification. D44 requires explicit rebinding on transfer to another app. D45 retains only hints across revisions. Production bindings must route through the device gate and the same durable effect ledger as the six core calls. The native lab uses disposable state and process-local controls.

## Persistent knowledge, short-lived execution

The device owns a local [application map](13-application-map.md). Maintain four lifetimes for inventory, capabilities, tested recipes and live windows. A published app command can answer a question that the accessible control leaves unresolved. Discover both. For typed requests, try a compiled path before invoking a planner. Every dispatch still uses current evidence, subject checks and the same effect ledger. Keep search rankings out of the permission decision.

## When the current observation cannot settle the decision

The device keeps the requested fact, required precision and acceptable side effects with the requirement. Before gathering more evidence, construct a concrete alternative that would change the decision. If that alternative fits everything observed so far, identify what would distinguish it. This can be a deterministic check built into the adapter. A model can suggest a counterexample but cannot declare the alternative excluded.

1. **Observe.** Read the narrowest permitted structured source. Keep the control, its effective subject and the final artifact distinct. Record what each source can actually establish.
2. **Elicit.** When focus or navigation would expose new semantics, treat that as an action. Check permission and likely effects, bound the number of transitions and reserve capacity for safe restoration. Stop on divergence.
3. **Cross-check.** Choose a different source capable of disproving the candidate at the required precision. A successful coarse check leaves finer uncertainty intact.
4. **Constrain.** When the risk concerns what the action might do, bind the subject or prevent the forbidden effect during execution. New evidence about appearance cannot close this gap.
5. **Settle.** Verify the intended result and account for collateral and deferred work. Keep uncertainty live across a controller change. Close the task only on its own evidence.

The device selects among already authorized alternatives. Discard any route that cannot meet the hard obligations. Among the remainder, minimize new data exposure, then measured interference and cost within the task deadline. A strict deadline cannot buy broader authority. The [five controlled studies](12-experiments.md) illustrate each decision. No additional tool call or general-purpose screen feed is required.

## A first session without an app integration

There are four independent choices. An ordinary desktop session might use `standard` operation, `strict` perception, `current` placement and a host planner. A voice runner can change the planner without affecting disclosure, interaction or effect limits. Isolated operation additionally requires isolated placement and demonstrated confinement.

At first contact the device already knows supported OS contracts, common semantic control patterns and how to verify a requested effect. It knows no app-specific workflow. A versioned registry improves the set of demonstrably safe actions. A missing entry is not a blanket write prohibition. The positive tests in chapter 05 decide each step.

| Layer | May propose | Device must establish |
|---|---|---|
| AX, UIA, DOM or document resolver | Control identities, relationships and live state | Source, coverage, account, revision and uniqueness before projection |
| Local specialist or larger planner | Interpretation of unfamiliar labels, possible implicit effects, likely verification signals | Supported pattern or contract, required evidence and highest credible consequence |
| Optional vision processor | A missing visible property | Capture scope, permitted recipient and why the fact matters |
| Policy and transaction owner | A checked route with its current allowance | Authority, interruption purpose, fresh fences and exact delivery record |
| Verifier | Postcondition and next scoped view | Independent evidence, uncertainty and per-requirement completion |

### One presentation, first encounter

“Open yesterday's deck, enlarge the title, move the legend to the right, export a PDF and email it to Sarah.” Assume an authorized local folder, a private unsynced deck, an unambiguous recipient and an eligible mail delivery route. Bind the objects as they become known. Never preauthorize whatever file or recipient happens to be selected later.

1. Resolve the date, deck and account through permitted metadata. If two decks still fit after inspection, ask which one. Opening a plain document needs an approved safe route. A macro prompt or implicit read receipt changes that assessment.
2. Inspect the editor. Bind the title style and prior value. A supported, reversible local formatting pattern can qualify in Standard. Use the legend group and read back the new selection. Discovering shared publication suspends both edits until separately assessed.
3. Export with an exact create-only path if supported. Verify file identity and content. A layout claim may require a scoped rendering of the PDF. Permission to edit never implies permission to capture or export images to a model.
4. Bind Sarah's stable identity, sending account, message and exact PDF revision. Check whether drafting or attaching already uploads content. If those operations are private and authorized, prepare the draft. Require one exact confirmation before the bound delivery. If no reliable send contract exists, hand over the final step.
5. Check independently for a matching delivery record. An ambiguous delivery stays reserved. A lost view after a confirmed send calls for a read, never another send.

One interruption is possible under those assumptions. Test that scenario and measure the average independently. A voice correction, an address collision, a sync path or a missing grant can change it.

## Choose the controller and model independently

| Mode | Caller supplies | Runtime supplies | Good fit |
|---|---|---|---|
| **Direct** | One action and its expected effect | Observations, validation, execution and receipt. Zero runtime model calls. | A capable coding agent or a test. |
| **Assisted** | A bounded question or goal for one step | A ranked choice, a point preview or a proposed action. The caller explicitly submits it. | A text model operating a canvas through local vision. |
| **Delegated** | Goal, constraints, completion conditions and budget | A bounded loop that plans, proposes, checks and reports progress. | Voice, a hotkey, or a workflow engine that can only start jobs. |

An agent can delegate just “find the export in this report” and retain the rest of the task. During that subtask it may observe, amend or stop, but it cannot race the delegate to the keyboard. The runtime ends the delegate’s lease on completion, expiry or explicit handback. The parent gets a fresh lease after reconciliation. Anyone with stop permission can interrupt even while another controller holds the write lease.

## Harness bindings

| Client supports | Binding | Minimum behavior |
|---|---|---|
| MCP tools | A small server over stdio or authenticated Streamable HTTP | Advertise supported tools and the current schema. Return structured results plus compact text. |
| Shell and stdout | One CLI command per operation, JSON via stdin and stdout | Use an explicit session ID across processes. No secrets in arguments. |
| Native function calling | Generate tool definitions from the same schema | Map tool-call IDs to requests. Preserve the provider's continuation state in its adapter. |
| An embedded SDK or custom daemon | Typed client over a local socket or named pipe, optional remote gateway | Carry deadlines, stop signals, event cursors and opaque artifact handles. |
| Plain text generation | A small external loop offering numbered choices with abstention | Parse exactly one allowed choice. Reject extra text. Never execute generated shell text. |
| An existing agent to run as a delegate | Optional harness driver wrapping its supported protocol, such as ACP or typed process events | Translate start, interrupt, progress, tool calls and final result. Restrict its machine access to the same broker. |

**Two directions matter.** Publishing tools lets a harness call the computer. Driving a third-party harness as a worker needs a separate adapter and a way to confine it. A closed chat product with no external interface has no automatic integration. A harness with independent shell or desktop access can bypass this runtime. Use a restricted account, browser context or VM when the guarantee must cover all its actions.

## Confining an outside harness

A coding assistant can be a caller of the six methods or a delegated worker. A worker that can invoke its own native shell, automation API, remote browser or file tools can bypass a desktop policy. Decide which guarantee the deployment offers before delegation.

| Boundary | Required check | What it cannot guarantee |
|---|---|---|
| Model-facing projection | Offer only the agreed tools and schemas for the current principal, role and session | A filtered list cannot remove operating-system privileges. |
| Harness adapter | Pin normalized declarations and verify the entire call and result sequence at each turn | Echoed JSON cannot establish peer identity or prove an effect occurred. |
| Process and transport | Authenticate both peers. Restrict files, network, devices, accounts, child processes and alternate agent interfaces independently. | A restricted account or VM still needs testing for shared resources and credential paths. |
| Device | Resolve grants, one-use approvals, effect counts and live identity before input | A plausible tool history cannot create authority here. |

### Binding procedure

1. From trusted configuration choose one tool namespace and one schema set. Map nested and flat tool forms before comparison. Reject collisions, duplicate names, widened arguments, uninspected extensions and undeclared tools on any inbound turn of a confined worker. A caller with wider native capabilities may still use the device directly. Describe the guarantee as limited to brokered actions.
2. Accumulate transport fragments up to a byte and time limit. For Responses streams require terminal item and response success, a complete frame and valid typed arguments. For MCP bind the request ID and check the complete structured result, including errors. Never dispatch from a text delta or the closing brace of a substring.
3. Check session, task, turn number, exact approved schemas and prior exchanges. Pair each function call with its single trusted output by namespace, name, call ID, request ID, normalized typed arguments and complete result. Reject missing, extra, reordered or altered entries. Never trust a client-supplied past success.
4. Send only a fully validated proposal to the normal device gate. Store the actual result, including a refusal or unavailable view. A mismatch freezes new proposals. Resolve any outstanding input through `status`, preserve the allowance and obtain a fresh projection. A new provider or compacted history needs an authenticated checkpoint. It cannot reset the trace.
5. Keep stop independent of this adapter. The service must be reachable while the tool stream, model or worker is stalled. A transport replay may retrieve a stored reply through the device's idempotency path. It must never create a second action.

The bundled `TurnGuard` models a serialized pre-opened session. Its normalized declarations originate from trusted policy. It rejects extra tools even if the required pair is also present. This is a deliberately stronger requirement than the bridge examined in chapter 09. It checks structure only. A real deployment must independently authenticate and confine the worker, account for transport limits and enforce retention. If those checks fail, refuse the confined role.

## One journey, three deployments

Bind October, account, document revision, new file destination and the prohibition on sending. Choose browser context and native session at open. Reject an isolated desktop if it cannot reach the unsaved chart.

| Phase | Host with API model | Fully local | Hybrid |
|---|---|---|---|
| Plan | Host supplies requirements. Device needs no provider key. | Grammar or local planner interprets the final utterance. | API receives only the permitted goal and exceptions. |
| Select | Resolve the chart locally. Host can choose between public groups. | Local chooser sees eligible IDs and parents. | Small chooser resolves private labels locally. |
| Export | Browser action opens a native sheet. Rebind scope and save once. | Same control path. | Same control path. |
| Verify | Read the file. Private visual gaps pause if no local processor is allowed. | Check document layout, then render a permitted region if necessary. | Return a filtered fit result. No image upload by default. |
| Lost reply | Recover by request ID. Check file identity. | Recover from the same journal. | New planner resumes only the unmet fit check. |

“File exists” cannot establish that it is October's file. “Legend position Right” cannot establish that it fits. A successful export consumes its allowance even if the appearance check fails. A replacement export needs authority for that additional effect.

## Speech and correction

The speech-to-text adapter accepts local, remote and mixed recognizers. Normalize partial revisions into one ordered stream and bind its identity to the authenticated sender. This stream assembles “save and do not send.”

```json
[
  {"event":"begin","utterance":"u7","seq":0},
  {"event":"partial","utterance":"u7","seq":1,"text":"save and"},
  {"event":"segment","utterance":"u7","seq":2,"part":0,"text":"save and do"},
  {"event":"segment","utterance":"u7","seq":3,"part":1,"text":"not send"},
  {"event":"final","utterance":"u7","seq":4,"parts":2}
]
```

Speech, typed instructions and a harness call all feed the same task record. Keep the recognizer replaceable. A voice adapter emits `begin`, `partial`, `pause`, `segment`, `retract`, `final` and `cancel` with an utterance ID and monotonic sequence. Discard late partials, and deduplicate finals. Use explicit task references for follow-ups.

### When the missing word is “not”

A recognizer can produce a perfectly numbered series of transcripts from damaged audio. Verify the source sample range, packet order and transport discontinuity flags independently of the transcript sequence. Use the source clock and exclusive sample offsets before loss concealment. A codec that fills a missing interval with silence must preserve the loss marker.

| Event | Adapter response | Device response |
|---|---|---|
| Speech begins | Allocate an epoch for the utterance. Track the next expected sample and text sequence. | Hold conflicting input. Tag provisional reads, previews and planner work with that epoch. |
| Partial says “save and do” | Show only a provisional preview. | No new input. Stop remains available. |
| A packet covering the next word is missing | Mark the epoch damaged. Withdraw the preview once with `retract` and discard affected segments. | Clear dependent previews and cached choices. Cancel or quarantine associated proposals and keep the hold. |
| A late final says “save and send” | Reject the damaged epoch, including later packets and duplicate finals. | Never approve, send or replay. A committed prior action still needs reconciliation. |
| A fresh capture says “save and do not send” | Check trusted end offset, continuous source and one complete final in a new epoch. | Treat it as a candidate instruction. Bind a new intent revision through the normal gate. |

A retraction identifies the authenticated stream, utterance, epoch, superseding sequence and one bounded cause such as `audio_gap`. It carries no replacement command. If an older recognizer cannot retract, invalidate its entire partial result on discontinuity. A hold ends through independently verified repair, a fresh utterance or trusted clarification. Never silently resume an old queue.

**Word boundaries.** Merge overlapping *previews* only when audio alignment and a unique full-token match agree. “send” and the tail of “resend” must stay distinct. Preserve intentional repetitions. With unsegmented text, mixed scripts or ambiguous matches require aligned tokens, or keep separate windows. Prefer a fresh final decode from verified audio. Do not use character-count overlap or VAD thresholds as universal authority rules. No raw PCM needs to enter the task journal.

**Separate guidance, commands and approvals.** “Where is Export?” permits a description or a noninteractive highlight. “Export this report” requests an effect. “Yes” alone cannot authorize an irreversible action. Bind any approval to the exact trusted prompt and effect. Handle settings such as “use a local model” through a trusted control channel isolated from app text. Keep overlay windows out of the candidate set, capture and hit testing.

**Assemble before acting.** Bind segments to the authenticated input stream, utterance, sequence and revision. An end marker identifies the final sequence. Hold on a gap or conflicting duplicate and request repair. Preserve negatives and repairs across boundaries, as in “do / not send.” Exclude speech synthesized by the agent from command input. Optional vocabulary hints from permitted labels stay local, omit sensitive fields and expire with the utterance. Never feed a page-supplied phrase to the authority channel.

- **Begin or resumed speech.** When the user starts correcting an active run, hold new dispatches immediately. Continue approved observation and inference. Do not wait for the remote planner to finish.
- **Partial.** Prefetch the likely window, rank potential targets or draw a preview. Never mutate based on provisional words. Even opening an app waits for a final. A stop signal may always reduce authority immediately.
- **Final.** Resolve the change against verified facts. Advance the intent revision for changed requirements, cancel superseded work and retest any proposed action. A relative phrase such as “a little more” inherits only a recent verified direction on the same surface.
- **Stop and takeover.** Yield immediately on conflicting physical input. Provide a local hotkey or physical control independent of network, speech recognition and model health. Revoke write leases, drain queued input and safely release held buttons or modifiers. Record in-flight uncertainty. A late resume response cannot undo a newer stop.
- **Resume.** Show completed and uncertain effects. Reacquire permission as needed, narrow the scope if requested, issue a fresh lease and read a new permitted baseline. Never replay the old queue.

### Worked example · “Use bars and put the legend below. Actually, on the right.”

| Moment | What the system does | What the larger model needs |
|---|---|---|
| User begins speaking | The local client reads the permitted chart window and indexes controls. | Nothing yet. |
| First final instruction | Store requirements R1 bars and R2 legend below, with chart identity fixed. | A brief goal and permitted outline, if a planner is needed. |
| Chart type changes | The local resolver selects Bars, verifies the setting and observes the new layout. | A fact that R1 holds. No frame stream. |
| The correction starts | Freeze dispatch. An old proposal for Below can finish computing but has no right to fire. | Cancel obsolete inference where possible. |
| “On the right” becomes final | Replace R2 with R3. Keep R1 if fresh evidence still supports it. If Below was already sent, reconcile first. | Only the changed requirement if local resolution is ambiguous. |
| Local helper chooses Right | It returns a scoped candidate ID. The device verifies chart, group and version, delivers one selection and reads it back. | No call for a unique safe match. |
| Completion | Read back chart type and position. Inspect rendered layout only when that is part of the request. Report exactly which facts were verified. | A compact outcome with evidence IDs. |

If the user now says “email it,” the system opens a separate delivery requirement. A permission to edit the chart confers no permission to send it.

## What can change with use

1. **Read order.** Permitted observations can prioritize reliable providers automatically.
2. **Route ranking.** Verified outcomes can reorder already eligible routes. Do not use past success to classify the present effect.
3. **Workflow candidates.** Generate recipes from permitted traces, then rehearse and approve them before activation.
4. **Authority.** Never infer higher privileges, lower scrutiny or new recipients from repeated use.

Invalidate by dependency. A provider update expires affected qualifications and scoped latency hints. A general pattern may be tried again using fresh live evidence if its platform contract still applies. Keep descriptive workflow candidates separate from active, version-bound rights.

Keep four stores on the device. Make deletion, inspection and expiry available through the trusted operator interface. Partition by principal and account. A cloud planner cannot query the stores directly.

| Store | Who can write | What the next run may use |
|---|---|---|
| Operator settings | Authenticated operator under device policy | A narrower or explicitly approved perception bound for a matched surface. A session can narrow it further. |
| Effect and capability registry | Authenticated policy publisher after qualification | Versioned consequences, validators and supported routes. Live proof and an applicable grant remain mandatory. |
| Optional local observations | Device from independently graded results | Aggregate latency, verified successes and drift by task family, fact and qualified configuration. Rank eligible reads and flag regressions. |
| Task journal | Device transaction owner | Intent, allowances, approvals consumed, prompt spend, uncertainty and evidence needed for recovery. Never replay a prior grant. |

A `LearningHint` contains counts for one topic. Its `qualification` points to the exact driver, route, provider, model, harness, tool shape, fact and workload stratum that produced it, as applicable. Require `verified ≤ trials`. Count an independently confirmed outcome once per attempt. Preserve failed and unresolved trials in the denominator. A driver reporting success or a user staying silent supplies no positive label.

For example, a web grid may need a scoped DOM query after AX misses a row key. Verified history can put that permitted query first next time. Evidence for that row still has to come from the current document. A thousand successful selections never promote a new grid to class 1 or switch on capture.

**Lifecycle.** Start cold. With retention enabled, store only permitted counters with an expiry. Keep raw frames, page strings, credentials, approvals and stable target handles out of observations. Expire a hint on a build, account, origin, qualification or policy mismatch. Quarantine contradictory observations immediately. A suspected regression can disable a shortcut, never expand rights. The operator can reset learned hints without deleting recovery obligations. Mandatory unresolved records follow their separate minimum retention policy.

**Promotion.** Propose a versioned candidate in isolation. Exercise held-out tasks, compare safety, completion, interruptions and cost against the current policy, then review it before activation. A new policy revision invalidates pending proposals. A failing rollout can return to the previous behavior under a fresh revision. Keep historical spends and outstanding writes. The online learner has no activation interface.

## Deployment choices

Start with a compiled service, separate OS and browser workers, an optional async runner, a SQLite journal and an encrypted expiring artifact store. A stalled provider must never delay cancellation. A killed worker with a write in progress leaves an uncertain operation.

Choose an isolated profile, virtual display or VM when opening a session. A separate display may still share files, account state and clipboard. Declare conflicts up front. Moving to a different session is a new binding with fresh scope and no inherited handles.
