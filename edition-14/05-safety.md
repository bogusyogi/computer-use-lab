# Safety, privacy and approval

The trusted device service evaluates every route, including keyboard shortcuts, app commands, native controls and any callback queued by a delegate. Denial applies to the effect across drivers. A text-only direct client, a hosted planner and a local helper face the same rules.

## Risk classes

Classify the **effective consequence** before selecting a delivery path and again immediately before dispatch. Use the highest applicable class. Determine disclosure and disruption independently. Reading a document may be routine locally and forbidden to transmit.

| Class | Examples | Minimum decision |
|---|---|---|
| 0 · Observe | Read a permitted label, inspect a saved file, check a predicate | Within a read grant. No input, no implicit capture or transmission |
| 1 · Bounded local or transient change | Change a local preference, focus a field, navigate within scope, open a menu, scroll, edit a private unsent draft | Within explicit plan, interaction and object limits. Require a basis allowed by the operating profile. Conventional evidence carries residual risk. |
| 2 · External or difficult to undo | Submit, send, share, delete a note, post a comment, overwrite a file, enter text that auto-publishes | Fresh, exact, one-use approval from the operator for each effect |
| 3 · Critical | Transfer money, sign, accept legal terms, change security settings or credentials | Human execution by default. Only an explicitly enabled, narrowly typed integration with independent verification may use step-specific trusted approval. Protected surfaces remain excluded. |

Unknown consequence has a floor of 2. Unresolved target, recipient, payload or binding blocks dispatch even with a yes. A focus change, scroll or list realization can affect what a user sees. It belongs on the checked input path. If a read marks content as seen for another person, require a separate class 2 action. Passive calls cannot dispatch it.

## First contact with an unfamiliar application

A user asks to move a chart legend to the right. A conventional radio group in a private, unsynced document can qualify on first contact. The same role in a sharing panel could publish immediately. Reading the role establishes an interaction mechanism. The decision depends on the possible consequences and the strength of the evidence.

**Trust assumption.** AX, UIA and DOM can misdescribe behavior. They cannot prove that a scroll callback will never contact a server. Standard accepts a bounded residual risk on ordinary, authorized surfaces. A dishonest or buggy application could still cause an unexpected effect. Use Strict or verified isolation where that assumption would be unacceptable. Report the basis used on every attempted action.

| Operating profile | What may proceed | When to stop |
|---|---|---|
| **Standard** · default for new, authorized ordinary work | Constrained and qualified effects, plus a small set of supported, conventional class 1 actions | Missing positive context, an unfamiliar custom control, conflicting behavior, a sensitive surface or a possible consequential effect blocks the conventional path |
| **Strict** | Mechanically constrained operations or a current qualified rule, with the same authority and verification checks | A conventional pattern alone is insufficient. Seek stronger evidence or return control. |
| **Isolated** | A bounded effect in disposable state under verified confinement. A local preview may be tried here when the live desktop cannot safely host it. | Deny when confinement is unproven or an operation would cross its boundary. No network, shared storage, credentials or shared input in the reference sandbox. |

The operator controls the trust profile. A new origin, account, remote session, privileged surface or material privilege change requires re-evaluation. A controller cannot switch profiles after a refusal. Moving into isolation needs a new authorized placement, equivalent state and new handles. A virtual display alone does not establish confinement. An export from a sandbox back to the operator is a separately bound operation under a different authorization.

Keep `operating_profile` separate from `perception.profile`. Standard plus strict perception is the default pair. It permits supported interaction without taking screenshots. Neither a vision grant nor a stronger planner increases authority.

### Three independent decisions

| Axis | Question | Values |
|---|---|---|
| `risk` | What can this operation cause? | `0`, `1`, `2`, `3`, `unknown` |
| `certainty` | How well do the observations bind that consequence to this step? | `established`, `supported`, `partial`, `conflicting`, `unknown` |
| `authority` | What right applies now? | `granted`, `approval_required`, `denied`, `undetermined` |

An approved task can contain a step the device cannot safely identify. A fully understood action can be outside the plan. Keep pre-action certainty distinct from delivery and independently verified success.

| `evidence_basis` | Required support | Effect on admission |
|---|---|---|
| `constrained` | A trusted typed operation fixes the consequence and exact operands, or verified containment bounds the local effect | Established semantics. Consequential actions still need step approval. |
| `qualified` | A current authenticated rule, exact scope and route, live preconditions, no contradictions | Established semantics. Record the rule ID and revision. |
| `conventional` | Standard profile, recognized semantic pattern, specific positive context, bounded recovery and passive verification | Supported class 1 only. Record references to the live checks. |
| `unresolved` | Evidence is missing, insufficient or conflicting | No dispatch or approval request. Retain a known higher risk floor. A clarification may still be useful. |

### Build the effect description

Before admission, join intent, the live target, the event or command, possible downstream effects, prior value, expected state, allowed count, destination and proposed verification. Preserve source, time, scope, uncertainty and permission for each fact. The runtime builds this description. It never accepts a model-supplied `safe` boolean.

```yaml
intent: position_legend
surface: private_editor
target: {role: radio, group: Legend position, name: Right, unique: true}
operation: chart.legend.position
delivery: {verb: select, route: semantic}
context:
  document: chart42
  revision: doc19
  prior_position: bottom
  new_position: right
  private_buffer: observed
  sync_disabled: observed
  submit_relationship: absent_in_checked_group
  external_effects: none_indicated
verification: {source: browser_ax, predicate: selected, object: chart42}
authority: {private_document_edit: granted, sharing: denied}
```

A live negative indicator, a checked absence within scope and proof of impossibility have different meanings. `none_indicated` requires a completed contextual check. Missing fields stay unknown. A partial tree, uninspected parent, inaccessible collaboration state or unavailable prior value cannot silently qualify as a negative finding. The device retains the proof IDs and original evidence under the retention policy.

### How a step earns class 1

Require a unique current target, available passive postcondition, authorized surface, bounded local or transient consequence and a supported delivery route. For an edit, capture the previous state and a safe restoration method tied to the revision. For transient state, establish that it is harmless to leave in place or abandon. A visible Undo button does not establish recovery. An inverse action always needs its own gate.

In Standard, a semantic operation can also qualify through the following build-independent patterns. Match the operation, role, verb **and** positive context. Only enable the pattern after the common checks. Do not infer semantics from a label, a role, a visual match or a high model score alone.

| Operation | Positive context required | Example that blocks it |
|---|---|---|
| Scroll a list | Viewport only, no indication of read receipts, position can be checked | Scrolling marks items seen for another user |
| Focus a text field | Prior focus clean, destination unprotected, no implicit submit | Leaving a dirty field commits it |
| Open a menu | Ordinary menu opener, no pending focus commit | Split button whose main action executes directly |
| Expand a tree item | Expansion only, no side-effecting open | Opening a message issues a receipt |
| Select a tab | Local navigation, clean prior focus | Pending confirmation or unsaved work can be lost |
| Change a chart setting | Known local formatting group, private buffer, sync disabled, no submit, prior state bound | Collaboration or auto-publish |
| Edit a private draft | Verified local field and document, sync disabled, no submit, prior value recoverable | Live shared edit or unseen persistence behavior |

The reference table is intentionally small. A new file in an approved destination can qualify through a constrained create-only operation that checks nonexistence and prevents overwrite. Opening a privileged preference, clicking an arbitrary button, or invoking an application-supplied script has no generic permission. Protected surfaces stay excluded even in isolation.

### Which evidence can support a hard limit?

An ordinary interaction and a task that explicitly forbids a particular side effect have different obligations. Standard may accept the documented residual uncertainty of ordinary behavior under the existing positive-context checks. If the operator requires **no writes, no notification or no transfer**, that exclusion is a hard condition under every profile. The absence of visible warnings, a matching screenshot or a clean rehearsal cannot establish it. A dry run can disqualify a route but cannot promote one.

The trusted adapter records the evidence behind `bounded_change`. Require a positive basis for the expected local change, a recoverable or harmless state and a specific check for possible hidden consequences. If the only basis is the appearance of a normal control, omit the fact. Never infer it from `none_indicated`. For a hard exclusion, also require a complete, scoped inventory of relevant channels and an enforceable guarantee covering each through delayed work. Unknown inventory or a missing control blocks that route.

Where permitted, substitute a fixed, scoped read-only snapshot for a dependency only if its provenance, age, user scope and behavior meet the task. This is suitable for a public dictionary. A live account balance needs different evidence. A failed dependency does not authorize opening the original channel. Record attempted blocked effects and quarantine contradictory assumptions even when the visible task succeeds.

### Decision procedure

The executable examples in `tests/policy.py` illustrate the following order. The surrounding runtime owns authentication, collection, live proofs, durable accounting, route safety and dispatch.

1. **Protect and bind.** Authenticate the controller. Check scope, exclusions, secrecy and containment before acquiring content. Deny prohibited requests. Reconcile a potentially delivered effect before another write. Recheck revisions, identity and the requirement. Skip an already satisfied requirement with current proof.
2. **Enumerate effects.** Resolve both the proposed route and the underlying operation. Include focus loss, implicit saves, read receipts, publication, clipboard use and disclosure. Preserve the highest known consequence. Apply the provenance escalation below once. Unknown risk receives at least class 2 restrictions without becoming eligible for blind approval.
3. **Evaluate evidence.** Reject conflicting or stale evidence. Try current qualified semantics or a constrained contract. A missing rule permits a fresh evaluation of ordinary patterns. A contradictory active rule or failed precondition blocks that proposal. Never downgrade it by trying a more permissive interpretation. If a rule expired, discard old proposals and facts. Only independent, freshly collected evidence can support a new route.
4. **Recover before prompting.** If a distinct permitted read could resolve the problem, return `investigate`. Try the relevant group, relations, provider, document state or command metadata. Seek a second interpretation or a permitted crop only for the fact it could answer. Respect budget, provenance, deadlines and loop detection. A stronger model cannot manufacture authority.
5. **Choose the interruption.** Ask for clarification if the operator can choose between known alternatives. Hand over an unbounded effect, an unsupported critical step or a task requiring direct human execution. Ask for approval only for an identified, established effect. A missing mandatory grant cannot be replaced with a model prediction.
6. **Commit or pause.** Check the route, available allowance, exact approval, ownership and live fences again. A missing resource, stale proposal or exhausted prompt budget holds the step. Reserve before one dispatch. Verify independently, record the outcome and bundle the next view when safe. A later surprise quarantines the affected assumption and blocks dependent input.

### Act, investigate, ask or hand over

| Live finding | Decision | What happens next |
|---|---|---|
| Qualified or supported private edit inside plan | `allow` | Device reserves, changes once, reads back and returns the receipt and next view. |
| Recipient evidence conflicts and an address book lookup is permitted | `investigate` | No input. Read the one missing fact and rebind. |
| Two reports still match | `ask / clarification` | “Which October report should I export, Sales or Finance?” The answer can narrow intent. It grants no send authority. |
| A trusted typed route binds the sender, recipient, content and attachments | `ask / approval` | “Send October.pdf from Work to Alex Chen now?” Show an exact trusted preview. One approval covers one send. |
| An unknown button might save or publish, and no useful observation remains | `hand_over / takeover` | Release control. Explain the missing fact. After human action, reacquire evidence and reconcile the original allowance before resuming. |
| Password manager or forbidden operation | `deny` | No reading, capture, synthetic input or further probing of excluded content. |
| Delivery may already have happened | `reconcile` | Inspect authoritative state and keep the reservation. No retry. |
| State already satisfies the requirement | `skip` | Present the proof without spending a slot. |
| Prompt slots exhausted | `hold` | No additional prompt. Preserve the requirement and offer passive status. |

**A Send button in an unfamiliar app.** The text “Send” raises the risk floor. A model reading the same label adds no independent evidence. A trusted platform command that binds the exact send can proceed after step review even without an app-specific rule. A bare button with no dependable account, payload or recipient binding requires more evidence or handover. The same distinction applies to payments, with the additional class 3 restrictions.

The interactive example assumes a valid route, current bindings where indicated and verified confinement in Isolated. The step-approved option simulates consent already checked by a trusted service. It cannot repair bad evidence. The [cold action](examples/ColdAction.json) and the qualified action in chapter 02 show two different evidence paths to the same chart setting.

## Trusted effect registry

The registry is an authenticated, versioned device-policy input. It contains rules for platform operations, qualified control patterns, audited integrations and verified workflows. App-specific qualifications apply only to their recorded builds and dependencies. Build-independent conventional patterns live in the policy engine and never claim registry qualification. A page cannot certify its own semantics. Within the current qualified set, an ambiguous match is a conflict. Never select the lowest declared class.

This illustrative rule covers a private chart editor in the chapter 02 exchange. The IDs name fictional test evidence. The record alone has no authority.

```json
{
  "rule":"chart.legend.position","revision":"7","basis":"control_pattern",
  "scope":{"app":"Chart Editor","build":"5.1","origin":"https://charts.example",
    "surface_kind":"private_editor","provider":"browser_ax","provider_build":"156",
    "role":"radio","verb":"select","route":"semantic",
    "operation":"chart.legend.position","object_kind":"chart"},
  "effect":"change_local_legend","risk":1,"external_effects":"none",
  "recovery":"inverse","inverse":"restore_legend_if_revision_matches",
  "preconditions":["private_buffer","sync_disabled","no_submit","no_external_hooks"],
  "verification":"selected","evidence":["qualification-7","inverse-test-7"],
  "expires_at":1893456000
}
```

Use exact scope keys after canonicalization. Native surfaces use a reserved native origin value with app identity verified by the OS. Web origin includes scheme, host and nondefault port. Bind the current user, profile, tenant, object, revision and selected value at dispatch. Never put a session handle or credentials into a reusable rule. Time fields ending in `_at` are UTC epoch seconds. Derive monotonic deadlines on admission. Unknown time or clock rollback invalidates expiry-dependent evidence.

**Qualification lifecycle**

1. A model, developer or observer may propose a candidate. Store it in a separate queue with no effect on live policy.
2. A trusted maintainer defines the expected effect, route, permitted object class, forbidden side effects, inverse and verification. In an isolated, representative target exercise normal, stale, disabled, duplicate, auto-submit, shared-document and failed-undo variants. Use independent observations of object state, external effects and focus.
3. An authorized policy publisher reviews results, issues a versioned entry with provenance and expiry, and activates it atomically. The device verifies the publisher and revision independently of the record's contents. Unauthenticated, conflicting, expired or rolled-back policy cannot activate. Record the matched rule and live proof IDs in receipts. The device owns the qualification list. A standalone local deployment may use a locally administered publisher.
4. Invalidate on app, provider, control behavior, scope, privilege, policy or route change. A contradictory live observation quarantines the affected rule. Advance `policy_rev`, reject queued actions and require requalification. Prior receipts and spent allowances survive. Roll back by issuing a new revision, never by reusing a stale approval.

**Effect of an update.** A changed provider invalidates any assertion that depends on its old behavior. An unrelated change preserves other qualifications. Universal patterns still require fresh contextual observations on the new surface. Treat active contradictions as a block until resolved. Never evade a quarantine by deleting its rule.

`grant` in a receipt is the authority basis actually used. It is `none` for every decision other than `allow`. A class 2 or 3 send requires `step`. A class 3 exception additionally requires a qualified typed integration. A plain user click on an unidentified button cannot approve the exception. Risk 0 passive observations use the read methods.

## Interruption budget

Use `budget.max_prompts` as a hard limit on new runtime-initiated prompts for a task lineage. Count each visible request for approval, clarification or takeover once when displayed. The initial explicit user request, a passive status display and duplicate delivery of the same prompt do not count. Store a durable prompt ID and reserve capacity before opening the UI. Concurrent controllers share the same counter. A handoff, new transport ID or model switch never replenishes it.

When a required approval cannot be shown, return `not_sent`, `hold`, `approval_required`, `budget_hold` and `needs_input`. Preserve the pending requirement. Show passive status without sending more prompts. An operator-initiated review can explicitly change the budget or finish manually. Re-evaluate the operation before any send. Neither a smaller budget nor a high abandonment rate can waive mandatory approval. Stop, takeover and revocation remain available at zero budget.

Track `prompts` and `remaining` at the receipt's sequence number. A prompt that consumes the last slot may still receive a response. `prompted` records that a prompt was shown for this operation, `clear` that none was needed, `takeover` that the service requested a handover. Independently record actual physical takeover and ownership revocation. A user can always take control without a prompt. Report real interruptions against all attempts and independently graded outcomes in chapter 08.

## Mandatory checks at every route

1. **Bind.** Resolve the user, controller, requirement and operation to the live process instance, surface, account, object, verb, arguments and destination. Intersect device policy, user grant, parent scope, delegated scope and current consent. A failed policy parse, unknown required key or unauthenticated setting fails closed.
2. **Normalize a comparison copy.** Decode valid Unicode, normalize compatibility forms with NFKC, flag invisible and bidirectional controls, and compare confusable skeletons across scripts. Preserve original text and stable IDs. Never rewrite a recipient or amount using the comparison copy. A collision requires disambiguation. A risky word can raise scrutiny and a benign label proves nothing.
3. **Identify the consequence.** Compare underlying effect across click, Enter, hotkey, touch, application command and paste. Include focus changes, implicit saves, network disclosure and auto-submission. Set the maximum applicable risk floor. A model flag can only increase scrutiny.
4. **Apply exclusions.** Deny prohibited targets, routes, collection and transmission. Exclude the service's own overlay, permission and approval prompts, password managers, protected OS fields and secure desktops from agent reading, capture and synthetic input. Route these to the person. Exclude secure descendants before requesting values, including in bulk caches.
5. **Track origin and raise risk.** Apply the data rules below. Recheck any action whose payload, destination or choice was influenced by untrusted observations.
6. **Obtain proof and approval.** Resolve conflicts first. Show the concrete consequence to the operator if required. Check the approval binding, versions and effect reservation at the final device gate. Reconciliation is read-only.

## Untrusted input follows the data

Mark origin and allowed recipients at collection. Keep the distinction between user-supplied intent, planner-authored content and observed text. Page labels, accessibility strings, files, mail, audio from apps, tool results, OCR and image captions are observations. They cannot change system settings, issue authority, select endpoints or authorize tool installation. Preserve lineage through copy, paraphrase, summaries, recipes and handoff. Derived fields inherit the most restrictive applicable limits. Missing lineage is grounds to withhold.

When observed content supplies or influences a new destination, external message, configuration change, command argument or transfer into a more privileged context, raise the base risk **one class, up to 3**. Enforce at least class 2 for a new external destination. Apply this once per proposed consequence. A trusted authorization for an exact payload can permit that one step while leaving provenance intact. Untrusted text never becomes a command by being copied into a shell. No unrestricted shell is in the protocol.

| Situation | Gate result |
|---|---|
| A page asks the user to paste a command into a terminal | No shell route. A page instruction creates no requirement. |
| A report lists a different recipient than the user's request | Freeze the send. Resolve identity from trusted data or user clarification before approval. |
| The user requests a summary of an email for a local draft | Keep permitted facts local. A later request to send is a separate external effect. |
| An application echoes the same accessible name on two different accounts | Parent, account and object bindings decide. A matching crop cannot resolve account authority. |
| A private caption is sent to a remote model as text | Deny unless that derived field is independently eligible for that recipient. Zero image bytes is insufficient. |

The optional reviewer gets trusted intent and a fixed, normalized action signature. Omit arbitrary screen-derived prose, including from the plan. A block or flag can stop an action. A pass adds no permission. If the direct profile has no model, enforce the device rules without creating a hidden inference dependency. If an explicitly required reviewer is unavailable, that route is unavailable.

## Trusted consent and takeover

**Plan review** happens before entering sensitive data. Bound allowed apps, origins, account, object set, count, budget, time, disclosure, placement and foreground use. This permits only covered low-risk actions. An approval for editing never extends to sending.

**Step review** displays the exact destination, account, material content or protected local preview, consequence, count, conflicts and reason. The runtime builds this surface outside the target app using trusted identity and escaped values. It accepts local operator interaction or platform authentication. A model tool call, app dialog, agent-generated pointer event, untrusted standard input or spoken yes cannot approve. If operator input cannot be distinguished from synthetic input, require secure platform authentication or manual completion through a separate trusted path.

Bind one-use consent to the authenticated operator, controller, task, intent revision, requirement, target version, destination, verb, payload digest, count, route effects and expiry. Release input locks while waiting. A material change or handoff invalidates it. The grant is consumed with the dispatch record. Never replay a previous confirmation.

A local fallback such as double Escape must function independently of the model pool, provider and network. On conflicting physical input, revoke automation ownership, stop new sends, release held buttons and keys safely, and record any uncertain effect. Never restore focus or clipboard over an intervening user change. Show verified, incomplete and uncertain work before explicit restart. Do not replay the queue.

## Stop during a gesture

A driver can reject a future key press while an earlier press is already held. Treat each down or up transition as a separate local event within one authorized effect. Preflight must rule out physical ownership or ambiguity before taking a key or button. A marker on injected input alone is insufficient proof that a person has released the same key.

1. Use one owner per input lease. Check focus, current target, held state and revocation at the last safe point before **each** normal input submission. Serialize that decision with local ownership tracking. Keep stop signaling independently reachable. No model work, network round trips or unbounded waits belong in this critical section.
2. Record only the down transitions the driver can establish were submitted. Close them only on a confirmed release. A definite pre-submit rejection creates no new ownership. A call already inside the OS may still take effect after cancellation. Treat ambiguous delivery as uncertain and preserve the reservation.
3. On stop, block new submissions before draining ownership. Allow only a narrowly scoped release of a recorded unmatched transition with clear ownership. Recheck physical input before each release. Never release all modifiers, repeat an ambiguous release or finish a cancelled drag by moving the pointer.
4. If a person now holds the same key, the release could trigger a consequential drop, or ownership is unknown, quarantine the control and show recovery guidance. Record conflict, unknown delivery or failed cleanup. Keep the halt until a trusted check establishes a safe state. Process restart cannot erase unresolved input obligations.

The reference example uses a single-process lock and synchronous bounded observations. The production driver needs a cancellable worker and an independent stop path. Never hold a callback lock across a native call that can re-enter it. Exercise stuck calls, concurrent takeover and worker death on real targets.

### Refusals with no payload

Translate native failures at the device boundary into a small enum such as `focus_scope`, `modifier_busy` or `layout_changed`. Use `device_refused` for an unclassified **definite** rejection. If delivery might have happened, select `delivery_uncertain` and reconcile. A late failure never converts an earlier submission into a refusal.

Only approved codes and opaque operation references may leave the local diagnostic boundary. Never stringify arbitrary exceptions or log raw arguments, titles, typed text, recipient details, clipboard data, key identities, coordinates or frames. Validate log, metrics, tracing and crash-report paths separately. Evidence access requires its own retention and disclosure policy. The existing Protocol 3 reason field is a string, so enforce the code allowlist at projection time.

## Worked safety decision

The user approved “save a local copy of October.” A page offers a similarly named **Save and share** button. The app integration reports that it would grant access to a team.

1. The service binds the button to both saving and sharing. Sharing is a class 2 effect outside the active requirement. Even a perfect visual match cannot authorize it.
2. Refuse that operation before dispatch. If a separate local-only route exists, validate its file scope, overwrite behavior and active document revision.
3. If only the sharing route exists, return the missing permission and preserve the unsent state. A later instruction to share opens a new requirement with a known recipient set and its own review. Neither the earlier save grant nor a successful classifier vote can cover it.

## Minimize sensitive data by construction

- A strict no-capture session has no running capture worker, failure thumbnails, screen-based invalidation or debug recordings. A capture-denied adapter with opaque automatic screenshots is ineligible.
- Resolve secrets as opaque bindings through a supported trusted credential service outside model context. Verify account, origin and field policy. No read-modify-write of a secure field. If filling would require synthetic typing into an excluded surface, hand off. Verify through a separate nonsecret signal.
- Treat a signed-in browser as a distinct grant. Use an isolated profile by default. Raw browser protocol access, file access, clipboard and network inspection each need explicit scope. Keep page-published operations behind typed allowlists.
- Filter goals, voice, labels, images, tokens, URLs, filenames, errors, diagnostics and logs before release. On scanner timeout withhold the unexamined tail. Never rely on clipboard concealment flags to defeat every clipboard manager.
- Keep filtered facts, proof IDs, grants consumed and unresolved reservations in the journal. Evict raw observations after the active decision unless a separate retention policy permits encrypted, expiring storage. Expired evidence may require rechecking. A deleted artifact does not restore an action allowance.
- Record which principal could see which fields, where a call ran, and the actual acquisition and transmission counts. Make per-app performance notes and recipes inspectable and removable. Never train on a person's screen by default.

**Residual risk.** Generic desktop input cannot reveal every side effect behind an unfamiliar control. A trusted prompt cannot fix a misidentified object. Use typed integrations, reduced OS privileges or manual completion where the effect cannot be bounded.
