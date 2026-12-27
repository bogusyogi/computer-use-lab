# Decision record

Edition 8 keeps Protocol 3 and adds local checks for the evidence behind first-contact and recovery decisions. D26–D32 define the driver, stream and continuity refinements. Chapter 09 separates upstream evidence from the stronger requirements adopted here. The chapters define one contract. This record explains the choices and what could change them.

## Decisions that affect compatibility

| ID | Ruling | Why and when to revisit |
|---|---|---|
| D01 | Keep the six-call device interface and the typed step and receipt. One checked effect per call. | The consolidated handbook reduced integration cost. Single-step admission avoids unclear batch outcomes. A batch can remain an adapter optimization. |
| D02 | Bind each write to a stable requirement, object, destination and allowance. | Revision 3 explains why counting after success cannot prevent a race or a repeated action against a new selection. Keep the ledger across transfers. |
| D03 | Keep delivery, observed change, predicate and task proof separate. | The three receipt axes describe a step. The goal block prevents a successful substep from closing the wrong task. |
| D04 | Preserve scoped absence, unknown reasons and live dependencies. | A positive target can become ambiguous even when the original handle survives. A growing tree alone cannot decide freshness. |
| D05 | Use actual target and consequence to assign risk. Normalize comparison text, track origin and keep approval outside all models. | The handbook's risk classes make enforcement testable. A classifier may veto but cannot authorize. |
| D06 | Start with capture off. Enable an approved region per missing fact. Keep image export and timed capture separately granted. | The review suggested visual comparison on all high-risk actions. A crop cannot prove an account, a transaction or consent. Use stronger proof on every sensitive step and compare pixels only when they answer an unresolved question. |
| D07 | Use per-surface statistics as read-order hints. | Proposed 40% and 90% boundaries and the half-second cutoff have no workload calibration. Revisit after measuring error and delay per fact. |
| D08 | Decide placement at open and enforce background-only operation as a strict ceiling when requested. | A VM may lack the live draft. A native action may raise a modal. A different placement requires a fresh binding. |
| D09 | Keep partial speech read-only and stop independent. | A negation can arrive late. Fast feedback can use prepared observations and previews. |
| D10 | Default to a host planner if present. Qualify local helpers and tool shapes with the actual harness. | Planner quality, refusal behavior and formatting change with the client. Local-first is a measured option. |
| D11 | Trial a borrowed driver behind device-owned policy and verification. Prove two distinct native write paths before protocol freeze. | Different platform semantics expose portability errors early. No private OS API is required. |
| D12 | Retain compact, permitted evidence and unresolved records. Avoid keeping complete views by default. | A recoverable task needs identity and proof. A long-lived desktop recording creates a different privacy burden. |

## Seven decisions in Edition 5

| ID | Binding decision | Inspect | Target tests |
|---|---|---|---|
| D13 | **Revised by D20.** The qualified route retains its rule, live preconditions, recovery and verification. Earlier editions required this route for every class 1 step. | 05 · `RegistryEntry` | T21–22 |
| D14 | Record risk, certainty and authority independently. Plan approval cannot establish semantics. Step grants remain exact and single-use. | 02 and 05 · `Gate` | T23–24 |
| D15 | Default to strict perception. Allow authenticated per-app and per-origin profiles. Time series, assets and image export each need distinct grants. | 03 · `ProfileBinding` and `SamplingGrant` | T25–26 |
| D16 | Keep the host in direct control. Without one, use an exact workflow first, then filter and rank qualified planners. Admit the possibility of no planner. | 04 · `PlanPreference` and `PlannerResult` | T27–28 |
| D17 | Prefer documented, non-disruptive routes and an authorized isolated placement when state is equivalent. A shared pointer needs an explicit foreground lease. | 06 · `Route` | T29–30 |
| D18 | Learn read order and reliability within exact qualified scopes. Keep promotion and authority outside learning. Reset hints independently of spend. | 01 and 08 · `LearningHint` | T31–32 |
| D19 | Enforce a task-wide prompt limit. Evaluate errors, actual consequences, friction and verified outcomes together. | 05 and 08 · `Budget` and `Interruption` | T33–34 |

The defaults are design decisions. Whether they meet a deployment's error, cost and interruption limits is an empirical question. The two-native-write requirement in D11 remains in force even if one adapter ships later.

## Edition 6 rulings

| ID | Decision | Why | Tests |
|---|---|---|---|
| D20 | Standard permits bounded conventional actions at first contact. Strict needs qualified or constrained evidence. Isolated verifies confinement. | The prior registry requirement made every unqualified app effectively read-only. Residual risk must be visible. | T35–36, T39 |
| D21 | Investigate first. Clarification chooses intent, approval binds an established effect, handover returns execution to the person. | An unknown effect cannot be approved blind. | T37–38 |
| D22 | Type canonical effect bindings and allowance balances. Preserve counts across controllers. | A request ID or mutable recipient name is insufficient. | T40 |
| D23 | Return receipt and next view together. Commit the receipt first and report unavailable observations explicitly. | Remove one ordinary model round trip without giving a retry a second write. | T41–42 |
| D24 | Restore the 1,000-run exit criterion and Cua background results with their evidence limits. | A driver needs observed fault tolerance. Platform support varies. | T43 and chapter 07 |
| D25 | Run cold, learned and qualified conditions against the same held-out tasks. | Separate first-contact usefulness from the benefits of setup. | T44 and C01–C10 |

## Edition 7 rulings

| ID | Ruling | Review trigger | Tests |
|---|---|---|---|
| D26 | Require pre-acquisition protection, per-frame exclusion proof where needed and independent focus identity. | Platform contract or capture architecture changes | T45–46 |
| D27 | Recheck each input transition. Release only known owned transitions. Keep non-prefix evidence and closed refusal codes device-local. | New driver, gesture or telemetry sink | T47–49 |
| D28 | Bind visual actions to the exact observed generation, frame, layout, clock and operator state. | New transport, clock source or transform | T50 |
| D29 | Withdraw damaged speech, preserve negatives and treat heuristic overlap as preview only. | New recognizer, language or packet policy | T51 |
| D30 | Pin tools and verify complete traces. Require independent process confinement for a confined worker. No partial-call dispatch. | Harness, transport or schema change | T52–53 |
| D31 | Use targeted AST and schema checks alongside runtime tests of cancellation and privilege boundaries. | New execution path or language | T54 |
| D32 | Allow optional context preparation and qualified local continuation behind the adapter. Journal and safety checks always stay on the device. | Endpoint, resource budget or context algorithm changes | T55–56 |

No new public methods or additional required wire fields. Earlier clients that cannot support a specific optional behavior must decline it. Keep AX/UIA-first operation and capture off by default. Neither frame rate, always-on video, backend-specific KV operations nor a particular hardware topology is required.

## Edition 8 rulings

| ID | Ruling | Evidence that could change the route | Tests |
|---|---|---|---|
| D33 | Bind the effective subject through execution. Test a single-document window before requiring separate processes. | A competing window, tab or modal redirects the command, or the provider offers an addressed operation. | T57–58 |
| D34 | Permit bounded active accessibility and preserve the precision limit of each source. | Provider exposes an authoritative data table or navigation changes persistent state. | T59–60 |
| D35 | Prefer one coherent crop for a visual predicate. Combine partial regions only within an immutable frame. | A cheaper provider supplies coherent regions with measured exposure and identical proof. | T61–62 |
| D36 | Enforce hard exclusions during live action. Treat rehearsal as negative evidence only. | A more capable, independently verified boundary can safely provide a required dependency. | T63–64 |
| D37 | Keep effect reservations across retries. Release on absence only after future delivery is excluded. | Authoritative operation status can settle the question directly. | T65–66 |

The [experimental record](12-experiments.md) includes the failures that motivated these decisions. No additional permissions, model requirements or public wire fields result from them.

## Edition 9 rulings

| ID | Decision | Failure to challenge |
|---|---|---|
| D38 | Store authorized descriptors and tested paths separately from transient live objects. | Relaunch, change profile, close a window and recycle its ID. |
| D39 | Discover structured application commands alongside accessibility. | A setting changes without a matching menu flag. A window and app share a label. |
| D40 | Use aliases and embeddings only for candidate retrieval. | A negative command still ranks highly. An old alias points at a different owner. |
| D41 | Treat events as invalidations. Reconcile availability, focus and recipient separately. | A minimized window still claims to be visible. A provider misses lifecycle events. |
| D42 | Prefer a typed path without inference when possible. Rehearsal and learned recipes cannot certify effects. | Leave the layout unchanged and alter the resulting write. |

These are local constraints. Protocol 3 stays unchanged. The [nine studies](15-frontiers.md) and [component review](16-components.md) support different kinds of claims.

## Edition 10 · Generated bindings

The [tool compiler](17-generated-tools.md) produces candidate records before publishing any callable interface. D43 separates discovery from qualification. D44 requires explicit rebinding on transfer to another app. D45 retains only hints across revisions. Production bindings must route through the device gate and the same durable effect ledger as the six core calls. The native lab uses disposable state and process-local controls.

## What the evidence does and does not support

| Earlier proposal or claim | Decision and evidence |
|---|---|
| Over 90% of GUI tasks are covered by accessibility, or fewer than 5% of steps need vision | Decline any universal estimate. Metadata, detection, step use and end-to-end completion have different denominators. See chapter 07. |
| A benchmark arm labeled AX is a no-capture test | Check acquisition on the device. ComponentBench gives both arms images. Browser tools can collect images behind text results. |
| One model size, memory figure or response time fits all local systems | Treat as a hardware experiment. Measure transcription contention, warm and cold latency, energy and all escalation calls. |
| A successful appearance check proves a write | Require an authority for the requested fact. A file may have the right appearance and the wrong account, data or version. |
| A second agent citing the same number verifies it | Use agreement as a transcription clue. Follow the primary table, workload, grader and modality. |
| An unsigned background trick or private driver route should be a core dependency | Prefer documented APIs and supported isolation. Report a capability gap when neither can safely reach the live state. |

## Source trail

| Input | Contribution carried forward | Where to inspect it |
|---|---|---|
| Codex evidence review and Revision 3 | Fact-specific vision, effect reservations, handoff, joint qualification, measurements and nine fixtures | 02, 03, 04, 07, 08 |
| Duet original and supplied consolidation | Six calls, receipt terminology, risk classes, escalation, implementation order, licenses, platform caveats and comparison ledger | 02, 04, 05, 06, 08, 09, 11 |
| Grok design via the two consolidations | Three-valued evidence, identity, Unicode comparison, guarded undo and loop recovery | 02, 03, 05 |
| Gem design via the two consolidations | Masked choices, bounded providers, permission hosts, specialist split and background options | 03, 04, 06 |
| Subsequent Fable critique | Keep a typed contract, model and platform details, primary evidence and one editable text source | 02, 04–07 and the generated reader |

## Deployment choices still open

A first deployment selects its authorized task population, OS and app versions, controller, endpoint retention terms, acceptable error and cost, and which operations are forbidden altogether. Missing values do not expand permissions. Keep capture off until explicitly granted. Standard applies only within authorized ordinary work. Missing task authority permits no writes. Freeze thresholds only against held-out workloads with uncertainty reported. No schedule or cross-platform parity claim is implied.

## D46 · Select routes by recipient

[The two-editor challenge](18-transfer.md) separates a foreground shortcut from an action addressed to an application. Preserve the original subject through execution. Never retry through another route while delivery remains uncertain.
