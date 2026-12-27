# Ordered work and exit criteria

These are proposed next steps. Preserve the current baseline. Record each test as passed, failed, blocked or not run with target versions, observed outcome and raw evidence.

## 1. Make service restart safe

Start at lab/device/device.py, link.py, play.py and chart.py. The current initializer creates a fresh table, keeps request IDs and epochs in RAM and assumes one trusted operator. Client handoff is demonstrated. Device process restart remains open.

1. Write a failing restart case against a disposable persistent store. Keep the target alive independently of the service. Kill just before reservation, after reservation, after delivery before settlement and after settlement before reply. Challenge with repeated and fresh IDs from a second client.
2. Persist the authenticated task, complete effect tuple, operation ID, request identity, lease, revocation, reservation, evidence and immutable receipt. Use transactionally exclusive admission. Block a competing route during uncertainty. Repeat stop with the driver stalled and after restart.
3. Reconcile only from authoritative operation state or fenced and drained delivery. A visible zero or timeout cannot release a reservation. Prove useful completion where the receiver supports it. Otherwise retain uncertainty and show the intervention required.
4. Run original and weakened controls. Demand zero duplicates and wrong targets, report omissions separately, and count accepted effects independently of replies. Re-run the frozen schedule against the integrated service under a new cohort name. Never edit the previous manifest to pass.

## 2. Bind the effect inside the receiver

Add a private driver record for recipient semantics, document lifetime, revision, destination identity, serialization, hooks, exclusivity, evidence and invalidation. Reject unknowns for consequential commits. Keep Protocol 3 compatible or negotiate a version explicitly. Test both tab directions, identical titles, close and reopen, edit then restore, replacing a path, callbacks, modal continuation, clipboard and focus. Reproduce Kate’s retained menu versus toolbar distinction. Check disk bytes, sibling drafts and other effects. Qualify one useful write route under a documented contract.

## 3. Port and test real drivers

Use chapters 06, 08, 14 and 16. Run the same two-draft challenge and chart export on macOS AX and Windows UIA with screen capture denied, then with narrowly permitted evidence. Test UIA pattern availability and virtualized rows, AX observer loss, late changes, public document commands, isolation and foreground takeover. Repeat the 1,000-run campaign per candidate pair with independent observers. Reconcile the three GTK overwrite prompts without approving an overwrite. Keep the denied Chromium file picker recorded separately.

## 4. Make deterministic operation earn coverage

Implement opt-in app inventory and launch, update and removal events with periodic reconciliation. Inspect only approved live scopes. Keep structural hints separate from private content and grants. Track process generation, foreground, active window, selected document and focus separately. Measure missed events, churn, lookup latency, background impact and deletion. Never crawl by clicking through live apps.

Run the three-arm cold-start protocol in tests/Cold-start.md on disjoint app families. Report coverage, wrong effects, false class 1, interventions, cost and abstentions per family. Test each of the nine hypotheses in chapter 15 independently. Include recycled rows and hidden effects. Check the accelerator repair on fresh languages before promoting it.

## 5. Test model, harness and perception choices

Start with typed recipes, then catalogs and shortcut metadata, then retrieval or a local chooser. Compare the same planner alone and with helpers. Count absent-item proposals alongside positive matches. Use embeddings only if they improve the held-out tradeoff. A GPU run needs a clear hypothesis, permitted data, user approval and a checkpoint/export plan. No GPU is needed to inspect this package.

Qualify each real model and harness pair through its client. Exercise script, local, hosted and mixed planning, speech negation, partial transcripts, stop, handoff and budgets. Compare semantic-only, artifact geometry, local crop and temporal evidence. Count disclosures and unanswerable cases. Keep remote images off by default.

## Before widening deployment

Use the complete stage matrix in 08-build.md and the safety and negative controls in tests/. Record permitted task population, OS builds, identity boundaries, retention, forbidden operations, costs and tolerable errors with the operator. Missing inputs never widen authority. Report deployment limits even when all fixture checks pass.
