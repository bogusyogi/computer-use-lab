# The device contract

**Protocol 3 is a proposal.** Use a single checked step as the unit of input. A plan can predict several steps. Only the next eligible step reaches the device. This keeps a plain CLI, an MCP client and a delegated runner on the same contract.

## Upgrade to protocol 3

Edition 6 introduced version 3 with six methods. Edition 7 keeps the public schema and adds a separate local driver record. Edition 8 strengthens execution checks without changing the wire format. Negotiate version 3 before any write. A legacy bridge must supply actual bindings, counters and evidence. If it cannot, reject the write capability. Never infer permission by filling in a missing field or resetting a live ledger. Historical messages retain their original decoder.

| Exchange | What changes |
|---|---|
| `open` | Request an operating profile independently of perception, model and placement. A positive effect limit needs a concrete binding. The device returns effective limits and its authoritative allowances. |
| `act` | Echo the device's allowance ID and the complete view fences. Decode `ActResult.receipt` and `ActResult.next_view` together. A bare receipt is incomplete. |
| `status` | Read current balances even when a prior receipt is missing. Never infer remaining rights from the number of replies received. |
| Policy | Record the operating profile, evidence basis, uncertainty, authority and purpose of any interruption. Device records remain private and are never valid requests. |

Standard is the new-session product default. Make the ordinary-app assumption visible to the operator. Keep prior strict sessions strict. The service never upgrades an existing grant simply because a client requests Standard. Isolated operation requires verified containment. No profile implies a capture grant.

The policy revision identifies the effective policy, trusted registry and active scope, including changes to standing grants or profile. A stale policy revision fails the final gate even when the visible UI is identical. A one-step confirmation binds to that policy revision. It does not expand the session. Revocation interrupts pending observation and denies new input. It cannot recall a completed dispatch.

## Six required calls

Every request carries `v`, `method` and a unique `request_id`. After opening, include `session` and `task`. Responses echo version and request ID. Authenticate the caller outside the message. Every ID is a locator, never a grant. Reject unknown required features, stale handles, duplicate JSON keys, trailing data and incomplete streaming frames before dispatch.

| Method | Request body | Successful result |
|---|---|---|
| `open` | Versions offered, mode, operating profile and placement, requirements with proposed effects, scope, disclosure, perception, planner preference, interaction limits and budget | Effective operating profile, planner, allowance bindings, policy revision, negotiated version, session and task IDs, initial intent and lease, effective ceilings, capabilities, requirement IDs and limits. No common version means rejection. |
| `observe` | Surface, scope or subtree ref, optional fields, byte limit and acknowledged baseline | Filtered `View` with completeness and expansion points. A read cannot scroll or realize an item that changes the UI. |
| `act` | Bound versions, single-use snapshot, requirement, allowance ID, one typed operation and one registered expectation | `ActResult` with the immutable receipt and a fresh, scoped view or an explicit reason it is unavailable. A refused step never quietly changes drivers. |
| `check` | One or more registered predicates, scope, optional deadline and operation ID | Per predicate, `satisfied`, `contradicted` or `unknown` with evidence or reason. A deadline enables bounded waiting. No input. |
| `status` | Session and task, optionally narrowed by original request ID or operation ID | Current goal, allowance balances, reservations, dispatch phase and last receipt or typed absence. This recovers a lost first reply. |
| `stop` | Session and task with a stop request ID | Revocation epoch, blocked queue, release status and list of possible in-flight effects. Works through a separate priority path without a current snapshot. |

A client may expose these six methods as one tagged tool. A pre-opened direct client needs only a subset. Keep status and stop accessible to the operator without inference. The opening response performs discovery. A client that cannot encode nested data can use a tested flat projection which the adapter expands and validates.

Every core call after `open` carries both session and task. A local emergency stop can revoke all active leases without a client request. An explicit `stop` call revokes the named task. An accepted `act` consumes its view for acting. A client must discard that view after any submission, even on refusal. Correlate lost replies with `status` before deciding what remains.

**Read purity.** `observe`, `inspect` and `check` cannot cause externally meaningful changes. If opening a message would mark it read, find a passive metadata source or return `unsupported`. A separate authorized `act` is required for that change. An observer cannot take a screenshot without the same predicate and permission checks that govern explicit inspection.

Optional operations are `inspect` for a scoped missing fact, `propose` for an advisory choice, `run` and `amend` for requirements, `events` for a monotonic cursor, `handoff` for transfer, and `resume` and `close` for lifecycle. A gap in events requires status and a fresh baseline. Unknown extensions return `unsupported`. A stopped session without resume support requires explicit authorized reopening against its prior ledger.

### Negotiating extensions

The installed version supplies each extension's schema and limits. Reject missing required extensions at open. Scope all calls by the authenticated principal and current task. These are the semantic requirements for adapters implementing the extended profile.

| Extension | Additional inputs | Result and invariant |
|---|---|---|
| `inspect` | Current versions, subject, predicate, reason, source, processor and return form | A fact with lineage and usage, `needs_evidence` or refusal. No change of grant. |
| `propose` | Current view, role, bounded question and candidate or artifact IDs | A proposal tied to the original view, abstention or typed error. No dispatch. |
| `run` | Final goal, requirement set, permitted effects, budget and controller | Begins a delegated run with the same reservations and checks as direct control. |
| `amend` | Expected intent revision and explicit requirement delta | Compare and swap the expected revision. Return accepted revision or conflict. Never reset consumed counts. |
| `events` | Last acknowledged sequence and event filters | Ordered, deduplicable records or an explicit gap. Reauthorize each delivered projection. |
| `handoff` | Expected lease epoch, incoming identity, role profile and permitted subgoal | Pending reconciliation or a checkpoint. A new owner authenticates independently. |
| `resume` | Current stopped epoch and trusted restart | Fresh lease and permitted baseline. No resumption of unsent input. |
| `close` | Current task and final cursor | Retire handles, revoke access and return remaining obligations. Preserve unresolved effects. |

For the initial binding, the `scope` at open identifies the target. `observe.scope` can point at a previously issued subtree. The limit and field list are optional and default to the negotiated projection. `check` without a deadline performs one immediate evaluation. The operator can always stop even if the extension channel fails.

### Bind the task before granting writes

At open or run, distinguish a requested scope from the effective grant. A trusted principal supplies the authority. Unbound sessions may read within scope only. Each proposed requirement names a unique client `key`, registered predicate `kind`, `object` and effect `limit`. Zero means check only and forbids a binding. A positive limit requires one `EffectBinding`. The device validates predicate-specific `args` and `value` as data, rejects extra authority fields, resolves the target and returns accepted IDs in request order. The device assigns stable requirement identities and a budget for each permitted effect. A planner may narrow an authorization. Expanding count, class, destination or scope needs fresh authority. Separate transport deadlines from application deadlines. Charge queue time and inference against the remaining budget.

For the chart example, require R2 to set the legend on the right and R3 to prove the displayed legend fits. These are independent checks. A request to prove fit in a PDF would bind the artifact as the subject instead.

## View, step and receipt

A view is a projection. Handles, stable object IDs and grants live on the target device. Each instance binds the principal, login, process launch, window, account and document, with frame and navigation generation where relevant. A controller receives only the necessary fields. Unknown flags cannot become false in serialization.

```json
{
  "v": 3,
  "request_id": "r80",
  "session": "ws7",
  "task": "chart42",
  "intent_rev": 3,
  "lease_epoch": 8,
  "policy_rev": "p17",
  "surface": "work:tab4:frame0",
  "view_epoch": 31,
  "snapshot": "s92",
  "scope": "chart42",
  "complete": false,
  "coverage": [
    {"scope":"legend controls","complete":true},
    {"scope":"series","complete":false,"reason":"not_requested"}
  ],
  "nodes": [
    {
      "ref": "s92:e7",
      "role": "radio",
      "group": "Legend position",
      "name": {"state":"known","value":"Right"},
      "selected": {"state":"known","value":false},
      "actions": ["select"],
      "source": "browser_ax"
    }
  ],
  "projection": "matches_only",
  "more": ["series","legend controls"]
}
```

Completeness describes what the provider checked. `projection` describes what was sent. The resolver checks uniqueness on the complete relevant scope before filtering. Every property can encode `known(value)`, `absent(scope)` or `unknown(reason)`. Omitted properties are unknown. A granted subtree read can refine the result. A new view invalidates previous refs for that scope.

```json
{
  "v": 3,
  "method": "act",
  "request_id": "r81",
  "session": "ws7",
  "task": "chart42",
  "intent_rev": 3,
  "lease_epoch": 8,
  "policy_rev": "p17",
  "surface": "work:tab4:frame0",
  "view_epoch": 31,
  "snapshot": "s92",
  "requirement": "R2",
  "op": {"kind":"select","ref":"s92:e7"},
  "expect": {"kind":"selected","object":"chart42","group":"Legend position","value":"Right"},
  "deadline_ms": 2500,
  "allowance_id": "a42"
}
```

```json
{
  "v": 3,
  "session": "ws7",
  "task": "chart42",
  "request_id": "r81",
  "receipt": {
    "v": 3,
    "request_id": "r81",
    "operation": "op317",
    "session": "ws7",
    "task": "chart42",
    "requirement": "R2",
    "seq": 184,
    "dispatch": "sent",
    "effect": "confirmed",
    "expect": "satisfied",
    "reason": "observed",
    "next": "inspect",
    "route": {
      "find": "browser_ax",
      "deliver": "semantic",
      "verify": "browser_ax",
      "placement": "current",
      "interaction": "foreground_allowed",
      "impact_known": true,
      "impacts": ["unsaved_edits"]
    },
    "gate": {
      "risk": 1,
      "certainty": "established",
      "authority": "granted",
      "decision": "allow",
      "grant": "plan",
      "policy_rev": "p17",
      "rule": "chart.legend.position",
      "rule_rev": "7",
      "proof": ["match54","pre54"],
      "operating_profile": "standard",
      "evidence_basis": "qualified",
      "prompt_kind": "none"
    },
    "interruption": {"prompts":0,"remaining":2,"state":"clear"},
    "evidence": [
      {
        "id": "ev55",
        "snapshot": "s93",
        "view_epoch": 32,
        "source": "browser_ax",
        "object": "chart42",
        "group": "Legend position",
        "field": "right_selected",
        "before": false,
        "after": true
      }
    ],
    "goal": {"state":"running","satisfied":["R2"],"open":["R3"],"uncertain":[]},
    "usage": {
      "screen_captures": 0,
      "local_pixel_reads": 0,
      "model_image_inputs": 0,
      "remote_image_bytes": 0,
      "remote_derived_fields": 0
    },
    "allowance": {
      "id": "a42",
      "requirement": "R2",
      "authorized": 1,
      "reserved": 0,
      "consumed": 1,
      "pending": [],
      "binding": {
        "account": "work",
        "object": "chart42",
        "revision": "doc19",
        "verb": "select",
        "destination": {"kind":"none"},
        "payload": {"kind":"sealed","id":"legendRight","revision":"value1"}
      }
    }
  },
  "next_view": {
    "v": 3,
    "request_id": "r81",
    "session": "ws7",
    "task": "chart42",
    "intent_rev": 3,
    "lease_epoch": 8,
    "policy_rev": "p17",
    "surface": "work:tab4:frame0",
    "view_epoch": 32,
    "snapshot": "s93",
    "scope": "chart42",
    "complete": false,
    "coverage": [
      {"scope":"legend controls","complete":true},
      {"scope":"series","complete":false,"reason":"not_requested"}
    ],
    "nodes": [
      {
        "ref": "s93:e7",
        "role": "radio",
        "group": "Legend position",
        "name": {"state":"known","value":"Right"},
        "selected": {"state":"known","value":true},
        "actions": ["select"],
        "source": "browser_ax"
      }
    ],
    "projection": "matches_only",
    "more": ["series","legend controls"]
  }
}
```

### One tool result, two lifetimes

The service commits the immutable receipt before assembling the next view. Reuse the postcondition observation only if it also satisfies the caller's view contract. Otherwise take a bounded passive read within the remaining deadline. Apply the caller's disclosure filter and current grant. Neither path permits a second input, hidden screenshot or second planning call.

A returned `View` shares the request, session, task, surface and unchanged intent, lease and policy fences. Its snapshot is new, its epoch advances and every ref belongs to that snapshot. A new snapshot is required even if the screen looks identical. Recheck dependencies at the next dispatch. A change in scope, authority or ownership invalidates this optimization. The reference exchange goes from `s92:e7` to `s93:e7` inside a single `act` reply.

When freshness, size, time or privacy prevents returning a usable view, return the same receipt with `next_view` set to `{"state":"unavailable","reason":"deadline"}` or another named reason. An observation failure never changes the dispatch outcome. Use `observe` again only when authorized and useful. An unresolved write, denial, prompt, operator takeover or paused loop supplies no actionable view. Reconcile possible delivery through `status` before considering another write.

On a duplicate request return the original receipt with `unavailable/replay`. Never refresh a grant or replay an actionable view. A lost result recovered via `status` contains the historical receipt and current balances. Obtain new handles separately. An adapter that truncates the bundled result must preserve the complete receipt, emit an explicit unavailable reason and fail qualification if it cannot represent both parts.

The receipt proves R2. The next action here is a read against s93. If R3 is already provable through layout geometry, finish without an image. Otherwise the allowed evidence request could be the one in chapter 03. Always return goal state on a step receipt, including refusals and uncertainty. Reject unauthenticated or malformed envelopes with a protocol error before disclosing task state.

## Stable meanings across adapters

| Field | Allowed values | Interpretation |
|---|---|---|
| `gate` | `operating_profile`, `risk`, `evidence_basis`, `certainty`, `prompt_kind`, `authority`, `decision`, `grant`, `policy_rev` plus conditional proof fields | Final pre-action evaluation for this attempt, including holds and denials. See chapter 05. |
| `route` | Find, deliver and verify routes, placement, interaction mode, impact declaration and any required lease | Record the route evaluated. Use `deliver: none` when no route has been selected. |
| `interruption` | `prompts`, `remaining` and `state` | Task-wide prompt counters as of this sequence, shared across controller changes. |
| `dispatch` | `not_sent`, `sent`, `unknown` | Whether input crossed the delivery boundary. A timeout inside an input call is ambiguous. |
| `effect` | `confirmed`, `changed`, `none_seen`, `unclear` | Evidence for the intended change. Only confirmed has direct effect proof. A difference alone proves no specific effect. |
| `expect` in receipt | `satisfied`, `contradicted`, `unknown` | Evaluation of the step predicate. A pre-existing state can satisfy it without input. |
| `goal.state` | `running`, `needs_input`, `reconciling`, `verified`, `partial`, `unverified`, `blocked`, `stopped` | The whole task. Retain satisfied and open requirement IDs plus uncertain operation IDs. |
| `next` | `observe`, `check`, `inspect`, `reconcile`, `replan`, `ask`, `stop`, `finish` | A permitted recovery direction. An advisory response grants no authority. |
| `allowance` | Bound effect with authorized, reserved and consumed counts | Immutable as of the receipt sequence. Use `status` for current balances. |
| `usage` | Nonnegative counters or explicit unknown per field | Count acquisitions, local pixel reads, model images, transmitted bytes and derived fields separately. Omission never means zero. |

`verified` requires current evidence for all active requirements, no open facts and no relevant unresolved write. `partial` identifies some proven work at termination. `unverified` means claimed completion lacks sufficient evidence. `blocked` means no eligible way forward. `stopped` records the interruption even when reconciliation continues. A model cannot finish a task by emitting a success string.

Use a closed role and action registry. Core semantics include button, radio, checkbox, switch, textbox, dialog, menu item, row, group and unknown. Supported operations include focus, invoke, set value, select, scroll, key chord, pointer, drag, touch and typed app command. Drivers advertise the exact subset. Unsupported native features require a versioned namespace and explicit grant.

- Ref operations carry one scoped ref. A locator or verbal description must resolve first. A new target means a new proposal.
- Entry accepts an approved value slot, never inline secrets. Keyboard sequences use permitted chord IDs. App commands use registered IDs and typed arguments. Raw code has no core representation.
- Point operations carry a frame or geometry token with expiry and transform. Resolve a proposed pixel back to a live semantic target when possible. If the hit test changes the apparent consequence, reclassify and reauthorize. An unresolved consequential target cannot proceed.
- Require an expectation on every step. Resolve the subject, fields and admissible sources through the requirement registry. A weaker expectation is invalid. Negotiated limits govern message size, predicate count and time.

## Versions and dispatch

| Fence | Changes on | Consequence |
|---|---|---|
| `intent_rev` | Accepted change to the requested outcome | Cancel superseded work. A speech interruption first holds dispatch. |
| `view_epoch` plus snapshot | Relevant state, identity, uniqueness or layout change | Discard the proposal. Keep unrelated events outside the dependency scope. |
| `policy_rev` | Permission, rule revision, scope, profile or qualification invalidation | Discard the old proposal and renegotiate if the effective limits changed. |
| `lease_epoch` | Transfer, takeover, stop or lease expiry | Old controller cannot dispatch. |

The client copies versions from the view that produced the decision. Never stamp a slow response with fresh versions. A state hash helps detect loops and grants no permission.

1. **Admit.** Authenticate and reserve the principal, session and request ID with a canonical payload digest. Same payload returns the pending operation or stored receipt before consuming a snapshot again. Different payload under the same ID fails. Recheck disclosure rights even for a stored receipt.
2. **Resolve.** Bind the proposed step to its requirement, live target, consequence and permitted delivery. Check for satisfied state or pending conflict. For an already satisfied condition return `not_sent / none_seen / satisfied` with evidence.
3. **Authorize.** Run chapter 05, including any trusted approval. Hold no physical input lock while waiting.
4. **Revalidate.** Acquire conflict leases in a stable order for account, document, window and shared desktop resources. Check all fences, the relevant predicates, focus, deadline, route and live policy. Arm listeners before sending.
5. **Commit intent to dispatch.** Serialize with stop. In one short durable transaction reserve the effect, consume the snapshot and required one-use approval, and mark `dispatching`. Send once. Never span an OS call with the database transaction. If the worker dies across this boundary, assume possible delivery.
6. **Settle.** Release physical input as the gesture ends. Extract the relevant state change, test the predicate and persist the evidence, reservation transition and receipt together. An unresolved write blocks conflicting writes while read-only reconciliation continues.

Serialize pointer, keyboard and focus across the desktop. Serialize background actions too when accounts, documents, clipboard or other resources overlap. Prefer an application idempotency key when offered. The gap between the local transaction and a third-party UI prevents an exactly-once guarantee.

## One requested effect, once

“Delete the current note” is about the object selected when the user gave the instruction. The next note may become current immediately. Request deduplication cannot protect it.

| Event | Device response |
|---|---|
| Authorize one deletion | Bind R7 to account W, note A, revision, verb and one allowance. Resolve unstable identity with trusted input first. |
| Requests p and q arrive together | The first durable reservation occupies the slot. The second cannot dispatch. |
| A reply is lost | Preserve the reservation across restart. Query status, then authoritative application evidence. Selection of B proves nothing about A. |
| A is confirmed deleted | Consume the slot and close R7. Return the existing proof for A. Reject B. |
| A different controller takes over | Transfer the same requirement lineage, spent and pending slots, evidence and remaining budget. |
| The user requests another deletion | Bind a new authorized requirement for that target. Keep the earlier record. |

Enforce `consumed + reserved ≤ authorized` under the trusted authorization and requirement lineage. Freeze object sets, destination and payload. Map a button, hotkey and API call for the same consequence to one allowance. A separate request, task, session or model under that authorization cannot reset it. For three named items allocate one slot per key. A later state change cannot silently renew a spent slot.

Release a slot only on proof of non-delivery or final rejection with no deferred effect. Any new attempt requires fresh checks and any necessary new approval. Preserve minimal deduplication and unresolved records after large evidence expires. Closing a session revokes handles, never the conflict record. If the ledger is unavailable, hold consequential writes until it is recovered or the outstanding uncertainty is resolved.

### Bind the whole effect

Each writable requirement proposes a single normalized effect. The service resolves the proposal against the authenticated plan. Before well-defined targets exist, admit only scoped discovery. Obtain missing objects, recipients and payloads via a trusted selection or permitted reads. Then bind through an authorized amendment or a fresh opening on the same journal lineage. Plan amendments cannot reset prior spend. A grant is never a wildcard for the next item in a list.

| Field | Binding rule |
|---|---|
| `account`, `object`, `revision` | Immutable device references within the authenticated principal, task lineage and tenant. Resolve the current object and revision at the gate. |
| `verb` | Canonical effect such as `send`. Normalize Enter, click and a typed command to that effect before comparison. Reject unregistered verbs and invalid combinations. |
| `destination` | A typed opaque identifier for the exact resolved recipient set, account, resource, surface or canonical path. Freeze aliases and all recipients including copies. Recheck path identity, overwrite state and redirects. |
| `payload` | A sealed, versioned reference to canonical content and parameters. Include message body, attachments and their versions, amount, units and other material options as applicable. The device binds an integrity digest locally and supplies a trusted preview. Never accept a client's assertion that bytes match. |
| `none` | Explicitly inapplicable under the registered effect contract. Unknown never counts as none. Select binds the value and group to the target itself. Delete can require neither a destination nor a payload. |

For example, the [send binding](examples/Send.json) freezes the account, draft version, recipient set and body with attachments. A recipient edit after approval invalidates the proposal even if the visible display name is unchanged. A new payload revision or a new account also forces rebinding and fresh consent. A repeated `act` carries an allowance ID. No replacement parameters can silently override those fields.

### Read balances consistently

The device allocates the allowance ID. `authorized` is the accepted count ceiling after scope checks. It confers no step approval. The client cannot write the ledger. For every allowance, enforce nonnegative integers, `reserved == len(pending)`, `reserved + consumed <= authorized` and unique pending operation IDs across allowances. One checked dispatch occupies one slot. `status.reservations` equals the union of pending IDs in its visible balances at that sequence. Check-only requirements have no allowance. A missing or redacted record cannot be treated as a fresh balance.

| Observation | Authorized | Reserved | Consumed | Another send? |
|---|---:|---:|---:|---|
| R2 just opened | 1 | 0 | 0 | Only after checks |
| Dispatch committed, delivery uncertain | 1 | 1 | 0 | No |
| Verified effect after reconciliation | 1 | 0 | 1 | No |
| Alternative branch with final proof of no effect | 1 | 0 | 0 | Fresh admission and consent required |

A receipt holds the allowance at its own sequence. A later status can include that older receipt beside newer counters. Reject inconsistent IDs, duplicate keys, a changed binding under the same allowance, decreases in consumed count or impossible arithmetic. Serialize all allowance changes in the durable transaction owner. JSON Schema checks field shapes. Cross-message equality, counters, grant validity and concurrency are runtime checks. The included offline checks exercise representative invariants.

### When absence releases a reservation

Treat a quiet UI, expired lease, closed transport, completed worker exit or elapsed deadline as insufficient to rule out future delivery. Release a possibly dispatched reservation on negative evidence only when the device binds all three facts to the same operation and effect.

1. The old writer is fenced. No previous controller or worker can initiate more input for the operation.
2. All prior delivery paths have settled, or authoritative target status proves no deferred change can occur. Include queued work beyond the local driver.
3. A final observation made after closure proves no effect. It covers the bound subject and destination and comes from a source capable of establishing absence.

An authoritative rejection can cover multiple facts if its contract warrants them. A live result proving completion consumes the allowance. With incomplete evidence preserve the reservation, report uncertainty and continue only permitted reconciliation. Releasing an allowance never repeats input or renews consent. The [crash histories](12-experiments.md) show why the ordering matters.

## Recovery and handoff

| Observation | Required behavior |
|---|---|
| Stale or ambiguous before send | Discard the proposal, reacquire evidence and bind a new ref. |
| Denied, cancelled or outside scope | End this attempt. No alternate driver may bypass the decision. |
| Spinner, changed image or accepted input without proof | Wait on the action's predicate within budget. Do not resend. |
| Lost response, interrupted gesture or crash | Query by original ID. Reconcile via independent state, outbox, file revision or authoritative receipt. Eventual absence alone is insufficient. |
| Application proves rejection with no delayed work | Release the slot, correct the cause and admit a new authorized operation. |
| Alternating panels or repeated proposal | Compare unmet requirement, stable object, normalized effect and relevant facts. Ignore changing refs, clocks and unrelated badges. Stop the cycle or try a different permitted read. |

Receipt facts are immutable observations at a sequence number. A later reconciliation appends new evidence and an updated status. It preserves the original receipt. If the application proves the requested state independently but cannot establish who caused it, report that fact separately from causation. Keep any potential deferred effect reserved until settled. Each original `unknown` dispatch has `effect=unclear`, `expect=unknown` and its own operation ID in `goal.uncertain`. A `not_sent` step has `effect=none_seen`. Only a sent step can claim a confirmed change.

A sequential batch is an optional client optimization. Validate the whole plan, issue each checked step against a current view and stop at the first conflict, navigation, new modal, geometry change, externally visible action or uncertain effect. Report receipts for attempted steps and identify the unsent tail. An undo is a new gated action bound to an original receipt, known inverse and unchanged post-edit version. Never assume that a global Undo shortcut applies to the agent's edit.

On handoff, freeze the outgoing controller, revoke its lease and persist requirements, facts with source and expiry, reservations and spend. Authenticate the incoming controller, renegotiate the permitted projection and reacquire a fresh baseline. It can reconcile pending writes read-only. Issue a new write lease only after conflicts clear. Never transfer native handles, old approvals, provider-private reasoning or raw conversation history. Resume from unmet requirements.

## Typed binding reference

This is the initial wire profile for the six core **requests** and their replies. The build emits [Core.schema.json](examples/Core.schema.json) from the following YAML source using JSON Schema 2020-12. Requests and replies travel on separate channels. Validate the exact named definition for the method and direction. Pair `open` with `Opened`, `observe` with `View`, `act` with `ActResult`, `check` with `Checked`, `status` with `Status` and `stop` with `Stopped`. Before admission only, `Error` describes a rejected envelope. After admission rely on status and receipts. Optional extensions negotiate their own schemas.

Device-only records in [DeviceRecords.json](examples/DeviceRecords.json) are keyed by definition name. Validate each value against its named `$defs` entry. The wrapper is a fixture. The request grammar never accepts a policy record. [Decisions.json](examples/Decisions.json) contains independent alternatives to the example receipt, each evaluated from the original view. [Recovery examples](examples/Recovery.json) include a timed-out observation, replay and an uncertain delivery with its status response.

A `budget_hold` returns `next: stop` to pause the calling loop. It does not cancel the task. An `ask` is a record of a prompt already displayed by the trusted service. Never display it a second time from the adapter. After review, reobserve and submit a fresh request against the same remaining allowance. A status lookup replays the original receipt.

A binding must also perform stateful validation. Match the ref prefix, advertised verb, scope, current versions, expectation, actual source, class and requirement to the stored view and grant. Validate operand objects against the negotiated operation or predicate registry. A syntactically valid object can still be unauthorized. An empty or unknown capability set grants nothing.

```yaml
$schema: https://json-schema.org/draft/2020-12/schema
title: Computer use protocol 3 core
oneOf:
  - {$ref: '#/$defs/Request'}
  - {$ref: '#/$defs/View'}
  - {$ref: '#/$defs/ActResult'}
  - {$ref: '#/$defs/Opened'}
  - {$ref: '#/$defs/Checked'}
  - {$ref: '#/$defs/Status'}
  - {$ref: '#/$defs/Stopped'}
  - {$ref: '#/$defs/Error'}
$defs:
  Id: &id {type: string, minLength: 1, maxLength: 512}
  Count: &count {type: integer, minimum: 0}
  Names: &names {type: array, items: *id, uniqueItems: true}
  Meter: &meter {anyOf: [*count, {type: 'null'}]}
  Envelope: &env
    v: {const: 3}
    request_id: *id
  Context: &ctx
    <<: *env
    session: *id
    task: *id
  Versioned: &versioned
    <<: *ctx
    intent_rev: *count
    policy_rev: *id
    view_epoch: *count
    lease_epoch: *count
    snapshot: *id
    surface: *id
  Predicate: &pred
    type: object
    required: [kind, object]
    properties: {kind: *id, object: *id, group: *id, value: {}, args: {type: object}}
    additionalProperties: false
  OperatingProfile: &profile {enum: [standard, strict, isolated]}
  Destination:
    oneOf:
      - type: object
        required: [kind]
        properties: {kind: {const: none}}
        additionalProperties: false
      - type: object
        required: [kind, id]
        properties: {kind: {enum: [recipient_set, resource, path, account, surface]}, id: *id}
        additionalProperties: false
  Payload:
    oneOf:
      - type: object
        required: [kind]
        properties: {kind: {const: none}}
        additionalProperties: false
      - type: object
        required: [kind, id, revision]
        properties: {kind: {const: sealed}, id: *id, revision: *id}
        additionalProperties: false
  EffectBinding:
    type: object
    required: [account, object, revision, verb, destination, payload]
    properties:
      account: *id
      object: *id
      revision: *id
      verb: *id
      destination: {$ref: '#/$defs/Destination'}
      payload: {$ref: '#/$defs/Payload'}
    allOf:
      - if: {properties: {verb: {enum: [send, share, post, transfer, export, overwrite, save_new]}}}
        then:
          properties:
            destination: {properties: {kind: {enum: [recipient_set, resource, path, account]}}}
            payload: {properties: {kind: {const: sealed}}}
      - if: {properties: {verb: {enum: [select, set_value, edit]}}}
        then: {properties: {payload: {properties: {kind: {const: sealed}}}}}
    additionalProperties: false
  Allowance:
    type: object
    required: [id, requirement, binding, authorized, reserved, consumed, pending]
    properties:
      id: *id
      requirement: *id
      binding: {$ref: '#/$defs/EffectBinding'}
      authorized: {type: integer, minimum: 1}
      reserved: *count
      consumed: *count
      pending: *names
    if: {properties: {reserved: {const: 0}}}
    then: {properties: {pending: {maxItems: 0}}}
    else: {properties: {pending: {minItems: 1}}}
    additionalProperties: false
  Allowances: &allowances {type: array, uniqueItems: true, items: {$ref: '#/$defs/Allowance'}}
  Requirement:
    type: object
    required: [key, kind, object, limit]
    properties:
      key: *id
      kind: *id
      object: *id
      limit: *count
      group: *id
      value: {}
      args: {type: object}
      binding: {$ref: '#/$defs/EffectBinding'}
    if: {properties: {limit: {const: 0}}}
    then: {not: {required: [binding]}}
    else: {required: [binding]}
    additionalProperties: false
  SurfaceKey:
    type: object
    required: [principal, app, origin, surface_kind]
    properties:
      principal: *id
      app: *id
      origin: *id
      surface_kind: *id
    additionalProperties: false
  Perception:
    type: object
    required: [profile, ceiling, remote_images]
    properties:
      profile: {enum: [strict, adaptive, visual, temporal]}
      ceiling: {enum: ['off', region, surface]}
      remote_images: {type: boolean}
    if: {properties: {profile: {const: strict}}}
    then: {properties: {ceiling: {const: 'off'}}}
    else: {properties: {ceiling: {enum: [region, surface]}}}
    additionalProperties: false
  ProfileBinding:
    type: object
    required: [key, revision, expires_at, perception]
    properties:
      key: {$ref: '#/$defs/SurfaceKey'}
      revision: *id
      expires_at: {type: integer, minimum: 1}
      perception:
        allOf:
          - {$ref: '#/$defs/Perception'}
          - properties: {remote_images: {const: false}}
    additionalProperties: false
  SamplingGrant:
    type: object
    required: [session, task, requirement, surface, policy_rev, region, max_fps, max_frames, expires_at]
    properties:
      session: *id
      task: *id
      requirement: *id
      surface: *id
      policy_rev: *id
      region: *id
      max_fps: {type: number, exclusiveMinimum: 0}
      max_frames: {type: integer, minimum: 1}
      expires_at: {type: integer, minimum: 1}
    additionalProperties: false
  PlanPreference:
    type: object
    required: [mode, priority]
    properties:
      mode: {enum: [auto, local_only, api_only, none]}
      priority: {enum: [privacy, reliability, latency, cost]}
    additionalProperties: false
  PlannerResult:
    type: object
    required: [kind, reason]
    properties:
      kind: {enum: [host, local, api, deterministic, unavailable]}
      reason: *id
      qualification: *id
    if: {properties: {kind: {enum: [api, local]}}}
    then: {required: [qualification]}
    additionalProperties: false
  Budget:
    type: object
    required: [dispatches, wall_ms, max_prompts]
    properties:
      dispatches: *count
      wall_ms: {type: integer, minimum: 1}
      max_prompts: *count
      planner_calls: *count
      max_cost_usd: {type: number, minimum: 0}
      max_no_progress: *count
    additionalProperties: false
  Limits:
    type: object
    required: [operating_profile, perception, disclosure, interaction, placement, budget]
    if: {properties: {operating_profile: {const: isolated}}}
    then: {properties: {placement: {const: isolated}}}
    properties:
      operating_profile: *profile
      perception: {$ref: '#/$defs/Perception'}
      disclosure: *names
      interaction: {enum: [background_only, foreground_allowed]}
      placement: {enum: [current, isolated]}
      budget: {$ref: '#/$defs/Budget'}
    additionalProperties: false
  EffectScope:
    type: object
    required: [app, build, origin, surface_kind, provider, provider_build, role, verb, route, operation, object_kind]
    properties:
      app: *id
      build: *id
      origin: *id
      surface_kind: *id
      provider: *id
      provider_build: *id
      role: *id
      verb: *id
      route: {enum: [typed, semantic, targeted, foreground]}
      operation: *id
      object_kind: *id
    additionalProperties: false
  RegistryEntry:
    type: object
    required: [rule, revision, basis, scope, effect, risk, external_effects, recovery, preconditions, verification, evidence, expires_at]
    properties:
      rule: *id
      revision: *id
      basis: {enum: [platform, control_pattern, integration, workflow]}
      scope: {$ref: '#/$defs/EffectScope'}
      effect: *id
      risk: {enum: [1, 2, 3]}
      external_effects: {enum: [none, present]}
      recovery: {enum: [inverse, transient, irreversible]}
      inverse: *id
      preconditions: {allOf: [*names, {minItems: 1}]}
      verification: *id
      evidence: {allOf: [*names, {minItems: 1}]}
      expires_at: {type: integer, minimum: 1}
    allOf:
      - if: {properties: {risk: {const: 1}}}
        then: {properties: {external_effects: {const: none}, recovery: {enum: [inverse, transient]}}}
      - if: {properties: {recovery: {const: inverse}}}
        then: {required: [inverse]}
        else: {not: {required: [inverse]}}
    additionalProperties: false
  LearningHint:
    type: object
    required: [key, build, provider_build, policy_rev, qualification, topic, trials, verified, expires_at]
    properties:
      key: {$ref: '#/$defs/SurfaceKey'}
      build: *id
      provider_build: *id
      policy_rev: *id
      qualification: *id
      topic: {enum: [read_order, route_reliability, helper_accuracy, recipe_drift]}
      trials: {type: integer, minimum: 1}
      verified: *count
      p95_ms: *count
      expires_at: {type: integer, minimum: 1}
    additionalProperties: false
  Route:
    type: object
    required: [find, deliver, verify, placement, interaction, impact_known, impacts]
    properties:
      find: *id
      deliver: {enum: [none, typed, semantic, targeted, foreground]}
      verify: *id
      placement: {enum: [current, isolated]}
      interaction: {enum: [background_only, foreground_allowed]}
      impact_known: {type: boolean}
      impacts: {type: array, uniqueItems: true, items: {enum: [focus, pointer, keyboard, clipboard, scroll, window_order, dialog, unsaved_edits]}}
      lease: *id
    additionalProperties: false
  Gate:
    type: object
    required: [operating_profile, risk, certainty, evidence_basis, authority, decision, grant, prompt_kind, policy_rev]
    properties:
      operating_profile: *profile
      risk: {enum: [0, 1, 2, 3, unknown]}
      certainty: {enum: [established, supported, partial, conflicting, unknown]}
      evidence_basis: {enum: [constrained, qualified, conventional, unresolved]}
      authority: {enum: [granted, approval_required, denied, undetermined]}
      decision: {enum: [allow, hold, deny, ask, skip, investigate, hand_over, reconcile]}
      prompt_kind: {enum: [none, approval, clarification, takeover]}
      grant: {enum: [none, plan, step]}
      policy_rev: *id
      rule: *id
      rule_rev: *id
      proof: {allOf: [*names, {minItems: 1}]}
    allOf:
      - if: {properties: {evidence_basis: {const: qualified}}}
        then: {required: [rule, rule_rev]}
        else: {not: {anyOf: [{required: [rule]}, {required: [rule_rev]}]}}
      - if: {properties: {evidence_basis: {enum: [constrained, qualified]}}}
        then: {required: [proof], properties: {certainty: {const: established}}}
      - if: {properties: {evidence_basis: {const: conventional}}}
        then:
          required: [proof]
          properties: {risk: {const: 1}, certainty: {const: supported}, operating_profile: {const: standard}}
      - if: {properties: {evidence_basis: {const: unresolved}}}
        then: {properties: {certainty: {enum: [partial, conflicting, unknown]}, risk: {enum: [0, 2, 3, unknown]}, decision: {enum: [hold, deny, skip, ask, investigate, hand_over, reconcile]}}}
      - if: {properties: {risk: {const: unknown}}}
        then: {properties: {evidence_basis: {const: unresolved}}}
      - if: {properties: {decision: {const: allow}}}
        then:
          required: [proof]
          properties: {risk: {enum: [1, 2, 3]}, authority: {const: granted}, grant: {enum: [plan, step]}}
          if: {properties: {risk: {enum: [2, 3]}}}
          then: {properties: {grant: {const: step}, certainty: {const: established}}}
        else: {properties: {grant: {const: none}}}
      - if: {properties: {decision: {const: ask}}}
        then: {properties: {prompt_kind: {enum: [approval, clarification]}}}
        else:
          if: {properties: {decision: {const: hand_over}}}
          then: {properties: {prompt_kind: {const: takeover}}}
          else: {properties: {prompt_kind: {const: none}}}
      - if: {properties: {prompt_kind: {const: approval}}}
        then:
          properties:
            risk: {enum: [1, 2, 3]}
            evidence_basis: {enum: [qualified, constrained]}
            authority: {const: approval_required}
      - if: {properties: {prompt_kind: {const: clarification}}}
        then: {properties: {authority: {const: undetermined}}}
      - if: {properties: {decision: {const: deny}}}
        then: {properties: {authority: {const: denied}}}
      - if: {properties: {authority: {const: denied}}}
        then: {properties: {decision: {const: deny}}}
    additionalProperties: false
  Interruption:
    type: object
    required: [prompts, remaining, state]
    properties:
      prompts: *count
      remaining: *count
      state: {enum: [clear, prompted, budget_hold, takeover]}
    allOf:
      - if: {properties: {state: {const: budget_hold}}}
        then: {properties: {remaining: {const: 0}}}
      - if: {properties: {state: {const: prompted}}}
        then: {properties: {prompts: {minimum: 1}}}
    additionalProperties: false
  Operation:
    oneOf:
      - type: object
        required: [kind, ref]
        properties: {kind: {enum: [focus, select, invoke]}, ref: *id}
        additionalProperties: false
      - type: object
        required: [kind, ref, slot]
        properties: {kind: {const: set_value}, ref: *id, slot: *id}
        additionalProperties: false
      - type: object
        required: [kind, ref, args]
        properties: {kind: {enum: [scroll, key_chord]}, ref: *id, args: {type: object}}
        additionalProperties: false
      - type: object
        required: [kind, frame, args]
        properties: {kind: {enum: [pointer, drag, touch]}, frame: *id, args: {type: object}}
        additionalProperties: false
      - type: object
        required: [kind, command, args]
        properties: {kind: {const: app_command}, command: *id, args: {type: object}}
        additionalProperties: false
  Opened:
    type: object
    required: [v, request_id, session, task, intent_rev, lease_epoch, policy_rev, planner, limits, capabilities, requirements, allowances]
    properties:
      <<: *ctx
      intent_rev: *count
      lease_epoch: *count
      policy_rev: *id
      planner: {$ref: '#/$defs/PlannerResult'}
      limits: {$ref: '#/$defs/Limits'}
      capabilities: *names
      requirements: *names
      allowances: *allowances
    additionalProperties: false
  Checked:
    type: object
    required: [v, request_id, session, task, results]
    properties:
      <<: *ctx
      results:
        type: array
        minItems: 1
        items:
          type: object
          required: [result, reason, evidence]
          properties:
            result: {enum: [satisfied, contradicted, unknown]}
            reason: *id
            evidence: *names
          if: {properties: {result: {enum: [satisfied, contradicted]}}}
          then: {properties: {evidence: {minItems: 1}}}
          additionalProperties: false
    additionalProperties: false
  Status:
    type: object
    required: [v, request_id, session, task, seq, goal, allowances, reservations, phase]
    properties:
      <<: *ctx
      seq: *count
      phase: {enum: [task, absent, admitted, dispatching, reconciling, settled]}
      goal: {$ref: '#/$defs/Goal'}
      reservations: *names
      allowances: *allowances
      receipt: {$ref: '#/$defs/Receipt'}
      evidence: *names
      grant: {enum: [current, changed, missing]}
    additionalProperties: false
  Stopped:
    type: object
    required: [v, request_id, session, task, lease_epoch, queue_blocked, release, in_flight]
    properties:
      <<: *ctx
      lease_epoch: *count
      queue_blocked: {const: true}
      release: {enum: [released, pending, unknown]}
      in_flight: *names
      handed: *names
    additionalProperties: false
  Error:
    type: object
    required: [v, request_id, error]
    properties: {<<: *env, error: *id}
    additionalProperties: false
  Request:
    type: object
    additionalProperties: false
    required: [v, method, request_id]
    properties:
      <<: *versioned
      method: {enum: [open, observe, act, check, status, stop]}
      versions: {type: array, items: {type: integer}, contains: {const: 3}, uniqueItems: true}
      mode: {enum: [direct, assisted, delegated]}
      placement: {enum: [current, isolated]}
      scope: *id
      operating_profile: *profile
      perception: {$ref: '#/$defs/Perception'}
      planner: {$ref: '#/$defs/PlanPreference'}
      disclosure: *names
      interaction: {enum: [background_only, foreground_allowed]}
      requirements: {type: array, items: {$ref: '#/$defs/Requirement'}}
      budget: {$ref: '#/$defs/Budget'}
      fields: *names
      baseline: *id
      max_bytes: {type: integer, minimum: 1}
      requirement: *id
      allowance_id: *id
      op: {$ref: '#/$defs/Operation'}
      expect: *pred
      deadline_ms: {type: integer, minimum: 1}
      predicates: {type: array, minItems: 1, items: *pred}
      operation: *id
      original_request_id: *id
    oneOf:
      - properties: {method: {const: open}}
        if: {properties: {operating_profile: {const: isolated}}}
        then: {properties: {placement: {const: isolated}}}
        required: [versions, mode, operating_profile, placement, scope, perception, planner, disclosure, interaction, requirements, budget]
      - properties: {method: {const: observe}}
        required: [session, task, surface, scope]
      - properties: {method: {const: act}}
        required: [session, task, surface, policy_rev, intent_rev, view_epoch, lease_epoch, snapshot, requirement, allowance_id, op, expect, deadline_ms]
      - properties: {method: {const: check}}
        required: [session, task, scope, predicates]
      - properties: {method: {const: status}}
        required: [session, task]
      - properties: {method: {const: stop}}
        required: [session, task]
  Fact:
    type: object
    oneOf:
      - properties: {state: {const: known}, value: {}}
        required: [state, value]
        additionalProperties: false
      - properties: {state: {const: absent}, scope: *id}
        required: [state, scope]
        additionalProperties: false
      - properties: {state: {const: unknown}, reason: *id}
        required: [state, reason]
        additionalProperties: false
  Node:
    type: object
    required: [ref, role, actions, source]
    properties:
      ref: *id
      role: *id
      group: *id
      name: {$ref: '#/$defs/Fact'}
      selected: {$ref: '#/$defs/Fact'}
      properties: {type: object, additionalProperties: {$ref: '#/$defs/Fact'}}
      actions: *names
      source: *id
    additionalProperties: false
  View:
    type: object
    required: [v, request_id, session, task, intent_rev, policy_rev, lease_epoch, surface, snapshot, view_epoch, scope, complete, coverage, nodes, projection, more]
    properties:
      <<: *versioned
      scope: *id
      complete: {type: boolean}
      coverage:
        type: array
        items:
          type: object
          properties: {scope: *id, complete: {type: boolean}, reason: *id}
          required: [scope, complete]
          if: {properties: {complete: {const: false}}}
          then: {required: [reason]}
          additionalProperties: false
      nodes: {type: array, items: {$ref: '#/$defs/Node'}}
      projection: *id
      more: *names
    additionalProperties: false
  Goal:
    type: object
    required: [state, satisfied, open, uncertain]
    properties:
      state: {enum: [running, needs_input, reconciling, verified, partial, unverified, blocked, stopped]}
      satisfied: *names
      open: *names
      uncertain: *names
    if: {properties: {state: {const: verified}}}
    then: {properties: {open: {maxItems: 0}, uncertain: {maxItems: 0}, satisfied: {minItems: 1}}}
    additionalProperties: false
  UnavailableView:
    type: object
    required: [state, reason]
    properties:
      state: {const: unavailable}
      reason: {enum: [deadline, provider_failure, scope_changed, policy_changed, denied, oversized, no_surface, pending, stopped, replay, operator_control]}
    additionalProperties: false
  ActResult:
    type: object
    required: [v, request_id, session, task, receipt, next_view]
    properties:
      <<: *ctx
      receipt: {$ref: '#/$defs/Receipt'}
      next_view:
        oneOf:
          - {$ref: '#/$defs/View'}
          - {$ref: '#/$defs/UnavailableView'}
    allOf:
      - if:
          properties:
            receipt:
              anyOf:
                - properties: {dispatch: {const: unknown}}
                - properties: {gate: {properties: {decision: {enum: [reconcile, deny, ask, hand_over, hold]}}}}
                - properties: {goal: {properties: {state: {enum: [stopped, reconciling]}}}}
        then: {properties: {next_view: {$ref: '#/$defs/UnavailableView'}}}
    additionalProperties: false
  Receipt:
    type: object
    required: [v, request_id, session, task, operation, requirement, allowance, seq, dispatch, effect, expect, reason, next, gate, route, interruption, evidence, goal, usage]
    properties:
      <<: *ctx
      operation: *id
      requirement: *id
      allowance: {$ref: '#/$defs/Allowance'}
      seq: *count
      dispatch: {enum: [not_sent, sent, unknown]}
      effect: {enum: [confirmed, changed, none_seen, unclear]}
      expect: {enum: [satisfied, contradicted, unknown]}
      reason: *id
      next: {enum: [observe, check, inspect, reconcile, replan, ask, stop, finish]}
      route: {$ref: '#/$defs/Route'}
      gate: {$ref: '#/$defs/Gate'}
      interruption: {$ref: '#/$defs/Interruption'}
      evidence:
        type: array
        items: {type: object, required: [id, source, snapshot], properties: {id: *id, source: *id, snapshot: *id}}
      goal: {$ref: '#/$defs/Goal'}
      usage:
        type: object
        properties: {screen_captures: *meter, local_pixel_reads: *meter, model_image_inputs: *meter, remote_image_bytes: *meter, remote_derived_fields: *meter, capture_scope: *id}
        additionalProperties: false
    allOf:
      - if: {properties: {gate: {properties: {operating_profile: {const: isolated}}}}}
        then: {properties: {route: {properties: {placement: {const: isolated}}}}}
      - if: {properties: {gate: {properties: {decision: {const: hand_over}}}}}
        then: {properties: {next: {const: stop}, goal: {properties: {state: {const: needs_input}}}, interruption: {properties: {state: {const: takeover}, prompts: {minimum: 1}}}}}
      - if: {properties: {gate: {properties: {decision: {const: reconcile}}}}}
        then: {properties: {next: {const: reconcile}, goal: {properties: {state: {const: reconciling}, uncertain: {minItems: 1}}}}}
      - if: {properties: {gate: {properties: {decision: {const: investigate}}}}}
        then: {properties: {next: {enum: [observe, inspect, check]}}}
      - if: {properties: {gate: {properties: {decision: {const: deny}}}}}
        then: {properties: {next: {const: stop}}}
      - if: {properties: {dispatch: {const: unknown}}}
        then: {properties: {allowance: {properties: {reserved: {minimum: 1}}}}}
      - if: {properties: {effect: {const: confirmed}}}
        then: {properties: {allowance: {properties: {consumed: {minimum: 1}}}}}
      - if: {properties: {dispatch: {enum: [sent, unknown]}}}
        then:
          properties:
            gate: {properties: {decision: {const: allow}}}
            route:
              properties: {deliver: {enum: [typed, semantic, targeted, foreground]}, impact_known: {const: true}}
              allOf:
                - if: {properties: {interaction: {const: background_only}}}
                  then: {properties: {impacts: {maxItems: 0}, deliver: {enum: [typed, semantic, targeted]}}}
                - if: {properties: {deliver: {const: foreground}}}
                  then: {required: [lease], properties: {interaction: {const: foreground_allowed}}}
            interruption: {properties: {state: {enum: [clear, prompted]}}}
          if: {properties: {gate: {properties: {risk: {const: 3}}}}}
          then: {properties: {route: {properties: {deliver: {const: typed}}}}}
      - if: {properties: {interruption: {properties: {state: {const: budget_hold}}}}}
        then: {properties: {next: {const: stop}, dispatch: {const: not_sent}, gate: {properties: {decision: {const: hold}, authority: {enum: [approval_required, undetermined]}}}, goal: {properties: {state: {const: needs_input}}}}}
      - if: {properties: {gate: {properties: {decision: {const: ask}}}}}
        then: {properties: {next: {const: ask}, interruption: {properties: {state: {const: prompted}}}, goal: {properties: {state: {const: needs_input}}}}}
      - if: {properties: {route: {properties: {impacts: {contains: {enum: [pointer, keyboard]}}}}, dispatch: {enum: [sent, unknown]}}}
        then: {properties: {route: {required: [lease]}}}
      - if: {properties: {gate: {properties: {decision: {const: skip}}}}}
        then: {properties: {dispatch: {const: not_sent}, expect: {const: satisfied}}}
      - if: {properties: {dispatch: {const: not_sent}}}
        then: {properties: {effect: {const: none_seen}, gate: {properties: {decision: {not: {const: allow}}}}}}
      - if: {properties: {dispatch: {const: unknown}}}
        then: {properties: {effect: {const: unclear}, expect: {const: unknown}, next: {enum: [reconcile, stop]}, goal: {properties: {state: {enum: [reconciling, stopped]}, uncertain: {minItems: 1}}}}}
      - if: {anyOf: [{properties: {effect: {const: confirmed}}}, {properties: {expect: {const: satisfied}}}]}
        then: {properties: {evidence: {minItems: 1}}}
      - if: {properties: {next: {const: finish}}}
        then: {properties: {goal: {properties: {state: {const: verified}}}}}
    additionalProperties: false
```

The YAML anchors named Envelope, Context and Versioned supply field lists during generation. The emitted schema expands and removes those helpers. For each request method the build retains only that method's required keys, the three envelope keys and the optional fields below. Unsupported arguments fail even when valid on a different method.

```json
{"open":[],"observe":["fields","baseline","max_bytes"],"act":[],
 "check":["operation","deadline_ms"],"status":["operation","original_request_id"],"stop":[]}
```

Return `Checked.results` in request order, one result per predicate. A `Status` reply lists pending operation IDs in `reservations`. `absent` is limited to the authenticated request journal and is no proof that an application effect did not occur. An envelope without a recoverable request ID gets a transport error. For status supply at most one optional selector. Without one the caller requests task status. For opening a read-only session pass an empty requirements list. The policy registry validates every requested requirement and budget key before admission. Reject any unknown name or incompatible predicate. `null` in a usage counter means unknown.

## Driver evidence for one gesture

Protocol 3 still admits one complete proposal for one logical effect. A drag can contain a button press, path segments and a release. Distinct app operations, independent clicks and text entry are separate checked effects. Never submit a streamed argument or an incomplete function call. The previous linear batch rule applies to sequential proposals. Within an already admitted gesture, simultaneous segments can finish in a different order.

The local journal can link a [driver detail record](examples/DriverDetail.schema.json) to its parent receipt by operation ID. This is an optional device-local schema, version 1. It neither extends the public request surface nor changes the closed `ActResult`. Keep it out of untrusted model input. Only authorize a filtered projection of evidence when required. A driver that cannot establish individual outcomes must report uncertainty or refuse the optimization before input.

| Field | Meaning |
|---|---|
| `members` | One to 64 entries in the original zero-based schedule order. Each records `done`, `uncertain` or `not_sent`. Missing reports become uncertain unless the device proves non-submission. Never infer the first N members completed. |
| `late_ns` | Nonnegative admission or segment lateness from a monotonic clock, or null if unavailable. It is no evidence of completion. |
| `fault_index` | Index of the first observed fault, or null if unknown. Other indices retain their own states. |
| `cleanup` | Release result for this gesture. `ownership_conflict`, `cleanup_failed` and `unknown` block new input on the affected resource. |
| `code` | One closed local reason. Choose the most safety-relevant observation. Never include target names, key values, raw pointers, content, exception strings or image data. |

**Worked example.** Segment 2 finished before segment 1 timed out. Segment 3 was cancelled before it started. A single completed-prefix count would lose that distinction. The parent retains the reservation. It does not send another drag to finish the path.

```json
{
  "detail_version": 1,
  "operation": "op-gesture-8",
  "members": [
    {"state": "done", "late_ns": 0},
    {"state": "uncertain", "late_ns": null},
    {"state": "done", "late_ns": 120000},
    {"state": "not_sent", "late_ns": null}
  ],
  "fault_index": 1,
  "late_ns": 100000,
  "cleanup": "unknown",
  "code": "delivery_uncertain"
}
```

Derive **dispatch** independently of the application effect. Only proven zero submission permits `not_sent`. A possibly submitted segment or uncertain cleanup makes delivery `unknown` in this conservative projection. Keep the operation in `goal.uncertain`, with no actionable next view. Otherwise at least one confirmed submission gives `sent` even when another segment definitely did not run. Never map `done` to `effect: confirmed` without independent postcondition evidence. A later refusal cannot erase a prior down edge.

Map the cleanup outcome separately to `Stopped.release`. Return `released` only when all relevant ownership has cleared, `pending` while a bounded release is still executing and `unknown` for unresolved failure, conflict or uncertainty. Persist the local reason, quarantine input and show an operator recovery path. Uncertainty about cleanup survives a successful application readback.

### Local record definition

The build emits this second schema independently. The cross-record validator must also check that the scheduled count, operation ID and index agree with the trusted local journal.

```yaml
$schema: https://json-schema.org/draft/2020-12/schema
title: Device-local gesture detail v1
type: object
required: [detail_version, operation, members, fault_index, late_ns, cleanup, code]
properties:
  detail_version: {const: 1}
  operation: {type: string, pattern: '^[A-Za-z0-9_-]{1,128}$'}
  members:
    type: array
    minItems: 1
    maxItems: 64
    items:
      type: object
      required: [state, late_ns]
      properties:
        state: {enum: [done, uncertain, not_sent]}
        late_ns: &ns {type: [integer, 'null'], minimum: 0, maximum: 18446744073709551615}
      additionalProperties: false
  fault_index: {type: [integer, 'null'], minimum: 0, maximum: 63}
  late_ns: *ns
  cleanup: {enum: [released, cleanup_failed, ownership_conflict, unknown]}
  code:
    enum: [ok, layout_changed, focus_scope, hit_scope, modifier_busy, clipboard_changed, frame_expired, authority_changed, device_refused, delivery_uncertain, cancelled, cleanup_failed, ownership_conflict]
additionalProperties: false
allOf:
  - if: {properties: {code: {const: ok}}}
    then:
      properties:
        fault_index: {type: 'null'}
        cleanup: {const: released}
        members: {items: {properties: {state: {const: done}}}}
```

Download the [worked detail](examples/DriverDetail.json) to test a driver adapter. The chapter 02 core schema continues to reject this object as a request or response.
