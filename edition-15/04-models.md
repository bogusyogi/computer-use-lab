# Models and routing

Give each model a small, explicit job. Choose the controller separately. An API planner, a tiny local classifier and an OS text recognizer can all contribute to a task without sharing conversation state or device authority.

## Five pluggable roles

| Role | Input | Output | Keep outside the model |
|---|---|---|---|
| Planner | Approved intent, open requirements, constraints, verified milestones | Next subgoal, proposed steps, question or completion claim | Permissions, final dispatch, proof of completion |
| Chooser | Scoped choices of verb, object and supplied slot | Candidate ID, optional scores or abstention | Eligibility, stable identity, binding secrets |
| Pointer | Authorized image with transform and target description | Point, box or not visible | Hit test, occlusion, enabled state, freshness and risk classification |
| Reader | Narrow fact request and eligible text, asset or crop | Value with uncertainty and source region | Validating critical values, controlling onward disclosure |
| Reviewer | Trusted intent plus normalized proposed consequence | Block, flag or pass | A pass grants nothing. Device policy and trusted approval always decide. |

A deterministic grammar can handle exact whole commands after the final utterance. Check negation, conjunctions and context before fast execution. A timer, gesture engine or motion specialist may propose a bounded trajectory. Only the device runs input and releases controls on cancellation.

## Interpreting an unfamiliar application

A semantic helper can map a local label to a candidate role or operation. A consequence helper can identify plausible side effects and missing facts. Either role can share a small local model or use the existing planner, subject to disclosure. They return observations and hypotheses. Only trusted device code may supply the evidence flags in `tests/policy.py`. A positive safety assertion from a model fails that interface.

For example, a helper may flag “invite” as a possible share. Inspect the recipient, resource and permissions with trusted metadata. If a second model agrees, this still supplies no binding. A model-free controller uses the same typed checks and abstains when it cannot establish the missing semantics. Never route a privacy refusal to another model to get around the restriction.

## Model adapter contract

```text
describe() → roles, input types, output modes, context and image limits,
             coordinate convention, cancellation, locality, retention policy
infer(role, permitted_view, output_schema, deadline, budget, cancel)
          → validated proposal | abstain | typed failure, plus usage
health()  → available, degraded, unavailable
```

A provider adapter owns inference authentication, prompting, image resizing, coordinate conversion, tool-call formatting and provider-specific continuation IDs. Maintain a local capability manifest, then run harmless schema and coordinate probes. An OpenAI-compatible endpoint can still lack vision, parallel tools or reliable structured output. Route according to observed capabilities.

**Compatibility comes before model selection.** A provider that mandates screenshot responses is ineligible for a strict no-capture session. Use its generic text/tool interface if supported, another authorized model or the host. Never fabricate frames, claim a provider continuation was preserved or silently enable capture. MCP and CLI adapters must declare any automatic screenshots on errors or tool results.

A native computer-use model can emit screenshot requests and action lists through its own protocol. Translate each item to a proposal, retain its call ID, and feed the actual receipt or refreshed image back in the expected format. Pause a batch at navigation, changed focus, uncertainty or a policy boundary. A text-only model receives a compact tree with refs and never receives residual image blocks. A vision-only grounder can contribute boxes without participating in planning.

### The common question envelope

Use a unique call ID, role, task, requirement, source snapshot, permitted fields, answer schema, deadline, cancellation token and reserved budget. Each adapter returns the same ID, a result tag, usage and only the payload permitted by its role. Interpret completion after the last validated frame. A timed-out or superseded completion cannot acquire a new lease.

| Role key | Successful payload | Refusal or uncertainty |
|---|---|---|
| `plan` | Ordered subgoals and guarded proposals, a question or a claim citing requirement IDs | Need intent, insufficient capability or no plan |
| `choose` | One ID from the supplied set, optional calibrated scores keyed by ID | `abstain` or `needs_text` |
| `point` | Image ID and point or box under the declared coordinate convention | Not visible, ambiguous or mismatched transform |
| `read` | Typed value, source region and uncertainty for one predicate | Not legible or conflicting observations |
| `review` | Block, flag or pass with a reason code | Unavailable or unsupported. Never convert failure to consent. |

Store the adapter's model build, endpoint locality, output capabilities, retention and measured profile outside prompt text. A native adapter requiring fresh images and a generic tools adapter for the same provider are separate profiles. On a swap, translate verified state and discard provider-private cache and continuation IDs that the new adapter cannot interpret.

## Plugging in a new model

Suppose the new model is a tiny on-device classifier with no chat API. Register only the `choose` role. Its adapter receives this projection for a single inference.

```json
{
  "target_description": "Show weekly email summaries",
  "candidate_ids": ["a", "b", "abstain"],
  "candidate_labels": ["Email / Weekly summaries", "Push / Weekly summaries", "Unsure"]
}
```

The classifier scores the two labels. The adapter applies a confidence threshold calibrated against held-out examples and returns `a`, `b` or `abstain`. The device owns the temporary map from these choices to snapshot refs. The selected ID does not determine whether to click. The runtime reads the actual switch state and applies the requested value only when needed.

A hosted chat endpoint can answer the same question with a structured enum. A local language model can use grammar-constrained generation. A hosted planner can request the same result through the harness's tool system. All three converge on the same candidate contract. This is what makes a single-purpose helper as useful to the system as a general chat model for this role.

## Selecting a planner without a host

The host owns the plan in direct mode. The runtime never hires a second planner behind its back. The host must still satisfy the session’s disclosure and tool contract. A direct script uses `deterministic`. If an incompatible host cannot continue, return `unavailable` or request an explicit handoff. In assisted mode the host can request just one specialist.

For a delegated voice task, use the following order. The speech recognizer supplies final text, language and revision. It has no planning or approval privilege.

1. **Exact workflow.** If a unique authorized, versioned command covers every requested predicate, bind its typed slots and use `deterministic`. Ambiguous arguments stay unresolved. In `none` mode the runner stops here if it needs a planner.
2. **Filter.** Apply `auto`, `local_only` or `api_only` to inference candidates. Exclude endpoints without current joint qualification for this task, policy, client and tool shape. Exclude unknown retention, insufficient projection, ineligible fields, unavailable capacity, missed deadline, excessive cost, insufficient reliability or missing measurements needed to enforce a bound. Include the speech workload in resource limits.
3. **Rank.** Default `privacy` sorts by least permitted disclosure outside the device, then higher verified completion lower bound, lower p95 end-to-end latency and lower expected cost per verified completion. `reliability`, `latency` or `cost` moves that measure first and keeps the remaining order. Compare the same held-out workload. Break ties with a stable endpoint ID. A required privacy restriction is always a filter.
4. **Report.** Return the planner kind, selection reason and qualification ID for an inferred plan. With no eligible choice, keep the requirement open and say why. An explicit policy can authorize a different eligible endpoint at a checkpoint. A provider outage never implies consent to send data elsewhere.

For “set this chart’s legend to Right,” an unambiguous command can run without inference. For “make the labels easier to read,” a runner may need a planner. If the local candidate misses the required reliability floor, an eligible API can use filtered facts. If the API cannot see enough, the task pauses. Neither endpoint automatically receives the image. A chooser that qualifies for five candidates still needs separate evidence before planning.

The planner preference in `open` constrains the runtime's own planner calls. It does not attest that an external harness runs locally. Keep host restrictions in authentication and field disclosure. Changing the planning controller follows the handoff procedure even if both use the same model.

## When zero model calls suffice

A typed requirement with a current, qualified path needs neither a chooser nor a planner. A recorded alias produces a candidate that still needs binding. Compare lexical retrieval with a local vector model on the same permitted fields and include prompts that should produce no command. The [retrieval trial](13-application-map.md) measured a gain from curated aliases and a small top-three gain from adding vectors. It did not support default vector-based dispatch. See [the controller switch](15-frontiers.md) for two real local models and their failure case.

## Deployment profiles

Treat “local” and “remote” as properties of an execution endpoint. Treat “allowed to see this field” as a separate decision. A local process can forward telemetry. A local harness may be backed by a remote model. Apply the same export rules to both.

| Profile | Planner | Finding and choosing | Model data leaving the device |
|---|---|---|---|
| Bring your own harness | Host | Deterministic, optional local helper | Only the projection authorized for that host. No second planning bill. |
| API only | Remote | Same endpoint for permitted text or vision | Selected labels or a redacted crop. Unsupported private steps pause. |
| Fully local | Local model or script | Local tree, OCR and vision | No model traffic leaves the device. Block network at process level for an offline guarantee. |
| Hybrid, recommended | Existing host or stronger remote planner | Local resolver, small ranker and optional local vision | Subgoals, filtered alternatives, verified facts and exceptions. Raw frames stay local by default. |
| No inference | Human, recorded workflow or test | Deterministic selectors and checks | Nothing needs to go to a model. Stop when a selector is ambiguous. |

In the interactive hybrid example the API is the only qualified general planner. The local model qualifies for choosing a control. Here is an illustrative profile a voice client could use. The symbolic names resolve to installed adapters and trusted configuration. Limits are example settings to test.

```yaml
profile: hybrid
controller: runner
operating_profile: standard
planner: {mode: auto, priority: privacy}
perception:
  profile: strict
  start: semantic
  acquisition_ceiling: "off"
  require_missing_fact: true
  source_asset_access: scoped
  allow_stream: false
  allow_remote_images: false
  allow_raw_frame_logs: false
roles:
  plan: [remote_reasoner, local_planner]
  point: [local_pointer]
  read: [os_ocr, local_reader]
  choose: [exact_rule, local_ranker]
  review: [local_reviewer]
disclosure:
  remote_reasoner: [approved_goal, filtered_facts, public_labels]
  local_planner: [approved_goal, scoped_outline, filtered_facts]
  local_pointer: [target_description, permitted_crop]
  os_ocr: [visual_predicate, permitted_crop]
  local_reader: [visual_predicate, permitted_crop]
  local_ranker: [target_description, candidate_labels, candidate_ids]
  local_reviewer: [trusted_goal, action_signature]
  default: deny
limits:
  max_prompts: 2
  dispatches: 18
  planner_calls: 4
  wall_ms: 90000
  max_cost_usd: 0.15
  max_no_progress: 2
```

A ceiling of `region` permits a narrowly approved capture only after a documented gap. Set it to `off` for an entirely screen-capture-free session. The semantic index, exact rules and predicate engine are trusted device routines. The disclosure list governs every model adapter, even one running on the same laptop. All fields are independently limited by the session grant. Role lists nominate candidates. Filter before ranking. A planner change during a task uses the checkpoint procedure in chapter 02.

A `permitted_crop` carries source kind, subject, sensitivity and expiry. With this profile screen crops are forbidden. A scoped asset crop needs its own grant. The asset may be processed locally. Registration supplies no right to read an image. Code computes the acceptance predicates. Unlisted adapters receive no fields. Configure hosted-only and local-only profiles by removing ineligible endpoints, then rerun the same qualification.

## Qualify the model and harness together

Publish a compact tool set for everyday work and a discoverable set of individual operations for clients that handle them better. Generate both, the typed library and short usage examples from the same versioned contract. A thin native binding can use the same local service. Changing the packaging cannot change authority. Keep stop and status reachable even if a model has no more turns.

Run the following probes through the **actual client**, including its history manager, middleware and tool parser. Record a profile keyed by model build, adapter, harness version, schema, prompt and role. Requalify the affected capability on changes. Unknown combinations start in read-only evaluation.

| Probe | What can go wrong | Consequence |
|---|---|---|
| Round-trip one read with a nested list, a missing value and a long result | Flattening loses the reason a value is unknown. Truncation drops the last candidate. | Use a tested flat projection with explicit completeness or disable that route. Retain the full receipt on the device. |
| Compare a single tagged tool with several named tools | The same model follows one form more accurately. | Pick the better tested form per role. Both normalize to the same operation. |
| Stream a cut-off call, duplicate the final, then interrupt | A bridge runs a prefix or retries a side effect. | Only parse completed frames. Reject prose, trailing calls and invalid fields. Deduplicate finals and verify local stop during a stalled stream. |
| Use an authorized synthetic picture with a random symbol, padding and known points | The client strips images, rescales twice or swaps axes. | Disable visual roles that fail. Test text and semantic tools independently. |
| Shuffle duplicate labels, omit the target, cover it, disable it or contradict its state | A correct point or a high score masks an unsafe choice. | Score identity and refusal separately. Remove unqualified choices before inference. |

A host that hides its model qualifies as an opaque client for the roles it exposes. It can still send validated direct actions. Its internal changes require renewed checks when behavior changes. An incompatible image path need not disable a working text path.

## Profile experiments

Keep each comparison on matched tasks with the same grants, time, model build and grading rules. Reserve held-out tasks and unseen applications for qualification. The quantities below are starting points for a pilot.

| Probe | Compare | Record |
|---|---|---|
| Representation | Same 20 tasks with a scoped outline, expanded structure and permitted image evidence | Verified outcomes, bytes, wrong targets and time |
| Addressing | Ref, locator and coordinate on the same targets | Incorrect identity, drift, padding and abstention |
| Context | Current view, verified history, one, three or five eligible images | Cost and erroneous reliance on historical facts |
| Answer stability | 20 lists in original and shuffled order, plus missing, blocked and disabled examples | Identity after unshuffling and correct refusal by cause |
| Calibration | Start with 100 labelled choices, then add samples by task family and risk | Accepted errors, coverage, abstentions and uncertainty per confidence band |
| Resource pressure | Cold start, warm use, busy speech recognition and occupied GPU | Queueing, energy, stop latency and cost per verified result |

**Probe before deployment.** A small pilot can expose gross defects. It cannot certify rare errors. With zero errors in 100 independent representative trials, the one-sided 95% upper bound is about 2.95%. At least 299 such error-free trials are needed to bring it below 1%. Correlated tasks weaken that argument. Count accepted decisions in the denominator and publish abstention separately.

## Confidence determines routing

| Decision | Illustrative maximum accepted error to test | Action when evidence is insufficient |
|---|---|---|
| Reversible, low-impact mid-task choice | 5% | Re-resolve or ask a stronger eligible planner |
| First action or standalone command | 2% | Clarify scope or use a deterministic match |
| Reuse of a prediction after fresh preconditions | 1% | Discard and recompute |
| Externally visible, irreversible or sensitive | No score suffices | Apply chapter 05 even at full confidence |
| Task completion | No score suffices | Evaluate registered predicates against fresh facts |

These are experimental routing targets. Use the strictest applicable band and a held-out upper bound. Calibrate separately for each role, client and task family. No raw score transfers between models. A shuffle check diagnoses order dependence. It cannot certify a safety threshold.

## How to choose a route

1. **Remove ineligible routes.** Intersect role, input type, context, data policy, reachable endpoint, remaining time, available device memory and remaining cost. Reserve budget before launching concurrent requests. Unknown remote pricing is ineligible under a hard spend cap.
2. **Try a deterministic answer.** Skip already-satisfied work. Prefer an exact safe command or a unique, semantically matching control with a checkable effect.
3. **Ask the smallest qualified specialist.** Limit it to the current candidate set and an explicit abstain option. Require a calibrated success rate for that task class, healthy current evidence and a sufficient margin over alternatives. Raw self-reported model confidence is inadequate.
4. **Escalate only the uncertainty.** Send a stronger model the unmet requirement, permitted candidates and reason for uncertainty. If the missing fact is personal intent, ask the user. If the missing capability is vision, a larger text model will not supply it.
5. **Stop or change strategy.** On repeated states, an unavailable route or exhausted budget, return the completed work and what is still open. Never relax data rules or expand authorization to save a run.

Rank eligible routes by **expected cost per verified outcome**, with a minimum reliability requirement per task class. Measure latency including model loading, energy, price, fallback rate and recovery cost. Compare the actual hybrid route to a direct planner call. A local pass that almost always escalates should be removed from that task class.

**Select specialists by evidence.** For a known checkbox, a small chooser sees scoped candidate IDs. For a raster number it receives validated OCR candidates. For a dense CAD drawing with tiny ambiguous symbols it should abstain unless independently qualified. A larger remote model may see a permitted description or a specifically approved crop. If every qualified route is blocked, hand back the unresolved fact. [StateAct Table 6](https://arxiv.org/pdf/2607.22798#page=11) illustrates why helper substitutions must be evaluated separately on routine and difficult visual work.

**Keep the fast path local.** While the user speaks, prefetch permitted structure and warm the likely model. Use a resident model pool with separate per-task context and a memory ceiling. If loading vision would evict the active planner, prefer a semantic projection or wait. Avoid sending every frame to either model. Wake the loop on a relevant change, an explicit request or a timeout.

## What moves to another model

| Trigger observed by the runtime | Permitted handoff | Keep back |
|---|---|---|
| No eligible choice, low calibrated reliability or order disagreement | Missing requirement, ranked alternatives, distinct picks, parent context | Unrelated page text and secret slots |
| Pointer disagreement or target invisible | Target description, observed obstruction and eligible region if needed | Doubtful coordinates |
| Typed content missing | Field identity and `needs_text` | Invented strings, secret values |
| Delivery uncertain | Read-only status and authorized evidence to the reconciler | New write, alternate input method or renewed allowance |
| Repeated state or milestone reached | Verified requirements and relevant changes | Stale refs and raw history |
| Invalid output, missing capability or exhausted budget | Typed failure and permitted alternatives | Malformed tool text or a silently upgraded endpoint |
| Claimed finish without proof | The exact open predicate and legal sources | An invitation to repeat a completed step |

## When to switch models

Let code track unmet requirements, validated observations and actual progress. On an ambiguous name, a contradicted fact, an invalid proposal or a repeated state, send a stronger eligible planner the missing fact, scoped alternatives, changes since the last milestone and a list of effects already sent. Omit uncertain points and expired refs. A lost receipt goes to reconciliation before any replanning.

Return to the local chooser after the blockage clears. If a task family consistently needs escalation, keep the qualified planner through that subgoal and record the reason. A helper that never sees the screen can still answer a question about two text labels. A local vision model can return an object candidate to a remote text planner without disclosing pixels, subject to the policy for derived facts.

Use bounded queues with deadlines. Reserve resources for speech input and cancellation, shed speculative work first, then use a cheaper qualified route or pause. A local GPU busy with transcription can make local inference slower than an allowed API call. Cancel stale jobs and release their unspent reservations. Keep a local stop path independent of model workers and the queue.

## Long sessions and mid-turn changes

An ordinary endpoint can restart planning from a small checkpoint. Offer background preparation only when the adapter advertises it and qualification demonstrates a benefit. Neither two GPUs nor native cache manipulation is a core dependency. Shared compute can compete directly with speech recognition and stop handling.

| Phase | Runner behavior | Discard condition |
|---|---|---|
| Snapshot | Freeze a sequence cursor and approved projection, including task, controller and policy revisions. The live planner remains authoritative for planning. | Unpermitted source or unresolved identity |
| Summarize | Prepare a bounded history of verified facts, origins, outstanding questions and references to evidence. Keep treated-as-untrusted observations tagged. | Missing provenance, contradictory facts or a summary that invents completed work |
| Prepare | Optionally prefill a candidate context in an eligible endpoint using the same schema, role and disclosure partition. Skip this phase on unsupported adapters. | Budget, deadline, capacity or endpoint policy changes |
| Catch up | Replay ordered, permitted journal changes since the cursor. Reconcile in-flight operations against the device. No candidate tool execution. | Missing sequence, rollover, lost context or changed authority |
| Switch | At a safe turn boundary compare the live cursor, requirements, intent, policy, controller lease, qualification and tool set again. Promote once only on a complete match. | A late correction, stale cursor, cancellation or outstanding dispatch. Keep the live context or rebuild from authoritative status. |

The journal owns approval consumption, allowance balances, prompt counts and uncertainty throughout. A summary cannot establish a grant or erase a reservation. A candidate has no independent input lease. Continue stop handling during every phase. Partition caches by principal, tenant, endpoint and disclosure policy. On revocation discard inaccessible inputs and derived context, including caches. Keep the old path available only while still permitted.

**Mid-generation update.** A qualified local engine may cancel at a known token boundary, discard the speculative suffix and append a fresh authorized observation. Require exact prefix identity, parser state and capability support. Quarantine all earlier tool fragments. If the engine cannot establish a clean boundary, cancel and replan from the new view. Never join fragments into an action across a correction. This is an optional scheduling optimization, independent of the model family. No particular backend is assumed to implement it.

Compare foreground only, one shared endpoint and separate endpoints on the same workload. Measure total preparation and switch delay separately, plus stale-candidate drops, p95 time to stop, audio gaps, peak memory, cost and verified outcomes. Turn the optimization off if it impairs control or privacy.

## Tune each specialist

**Chooser.** Rank before limiting. Merge only equivalent effects. Mask unavailable verbs and supply approved value slots. Batch related read-only questions when they share scope. Return stable IDs or `abstain`. An extra proposal may predict the next step, but needs a fresh check.

**Pointer.** Rank permitted regions locally and start with the best one that preserves context. Compare a second view only when the ambiguity warrants the cost. Map both predictions back to device space and compare against target size. On disagreement, unresolved occlusion or no reliable identity, pause. An OCR number must survive a format and destination check.

**Local-first experiment.** For a qualified task family, allow a small planner one step at a time with a compact list of verified work. Escalate at milestones and before irreversible decisions. Compare with a large planner and small chooser on the same tasks. Keep local-only when a privacy requirement demands it, even if slower. A disabled helper is preferable to a costly second pass with no accuracy, privacy or latency benefit.

For evaluation, include a deterministic baseline, one local classifier or small text model, one local pointer if needed, and an approved hosted planner. The supplied survey suggests OpenJev-4B for selection and UI-Venus or UI-TARS variants for pointing. Treat these as candidates. Verify the exact model, license, training restrictions, memory use and refusal behavior before adoption. No model size or hardware baseline is required.
