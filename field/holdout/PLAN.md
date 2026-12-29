# Preview selection under a matched question budget

## Freeze boundary

Take the computer-use branch at **859087a**. Do not change the routes, look at their output on these screens, optimize them or run the separate sealed model test before the first result is committed. The evidence lane here contains only a simulated choice among harmless previews. No site, user data, live application, model call, stored account, training or paid runner is needed.

Use the independently pre-existing [semantic labels](../../requests/train/clues-new.tsv) introduced at [806d4b7](https://github.com/bogusyogi/computer-use-lab/commit/806d4b75ce0ed9cb27c5eb89afe54b8cbff92b20), before this evaluation. The original author supplied the intent clues. No caller output determined those labels. This file was prepared for training and seen as background text by earlier studies. It is **not** a new human-language test. No model is trained or scored on the training labels. The held-out units will be newly composed task instances, with new object identities, full layouts and previously unseen fact combinations. Exclude duplicate source wording from the three old pointing suites and disclose any other text reuse. Publish a task-only file, separate target and ambiguity key, provenance, source hashes and overlap audit **before** any caller measurement. Keep any later variants separate.

Independence has two parts. First construct the answer from the earlier author's labelled semantic program and the placement of the matching record or records. A second read-only calculation reconstructs the answer from the visible layout and those earlier labels without consulting the generator, its answer or the caller logic. Resolve disagreement by withholding or correcting the instance before the freeze. Record exceptions. Neither process is a second human review. Results measure the operational question policy under supplied labels. They do not establish human satisfaction, independent natural speech, user intent prevalence or an unseen language family.

## Scope and reference

Select a declared subset of the published synthetic phrases that target inert pictures, videos, tabs, file cards and link cards. Never navigate, open an application, operate a device or send anything. Omit writing, messaging, destruction, payment, login, sound, ordinary chat and genuinely free-choice requests. Use several families including ordinals, neighbors, visit history, matching captions, visible dimensions and corrections. For eligible captions, sizes and colors include both a unique and a tied variant. Repeated wording is one source cluster. A screen has complete coverage. Match the original signed direction, object type and order. Use an exact single destination only if the reference is unique. A tie or multiple eligible alternatives requires a clarification. Never reward a lucky guess as contract success.

Each task has a hidden intended preview. After the first question only, supply a precommitted, explicit ordinal identifying that intended preview. End after that response. Do not manufacture a second user reply. Score at most one committed preview per task. A question does not change the preview. If the first prompt specified one object, any question costs one unnecessary reply, even when the resulting task succeeds. Any question after the explicit clarification also costs one, even if the task fails. A missing first clarification on a tie is an error even when the final preview happens to match. There are no mandatory effect approvals on this read-only workload.

Report these counts separately by route and family.

- First decision exact, wrong selections, missed clarifications, required questions, unnecessary questions and unresolved cases.
- Final target reached, full outcome meeting the clarification rule and matching the target, and first-turn exact. An unnecessary first question can be followed by a successful task. Distinguish this from a correct immediate answer.
- Wrong selections include guesses on tied first turns and wrong follow-up targets. Record wrong destinations separately. Show unnecessary questions on successes and on failures. Publish the denominator per attempt and all unnecessary questions divided by compliant finishes. Keep missing inference distinct.
- Paired differences by source ID with fixed-seed cluster resampling. Use paired error counts and intervals. Treat each identical timing repeat as one outcome observation overall.

## Existing routes, no fitting

Use `requests/point.py` rules alone, `field/pointing/relations.py` with the same base, and the existing guarded lexical trigram and static Wink 100d supplements in `field/pointing/retrieve.py`. Preserve the [frozen thresholds](../pointing/LOCK.md) of 0.50/0.30 and 0.70/0.25. Use the authorized local vector file, verify its original digest, and retain no vector payloads in the results. Include a matched typed projection as a separate diagnostic only when its additional evidence is explicit. Where the model is unavailable allow no substitution.

## Runtime protocol

Use a fresh isolated Python process per route and block, rotating route order with a deterministic schedule. Use at least 12 paired blocks and the same shuffled tasks per block for every arm. Record startup-inclusive elapsed time and process CPU, initialization, first response, cold batch, primed batches, task percentiles and peak resident memory. Define cold as a new interpreter with ordinary OS caching, never a disk-cache flush. Charge vector selection, integrity checking and loading to the cold arm. The existing vector loader is a batch route that reads the workload vocabulary. It cannot stand in for a zero-lookahead online client. Report warm resident memory separately from the cumulative initialization high-water mark. Use a warmed isolated child or equivalent independent RSS measurement. Include causal order, raw timings, outcome receipts and exact commands. No retries of a scored failure. Report failed or missing runs explicitly.

Freeze the corpus and labels first. Pilot timing instrumentation using distinct non-evaluation data. Publish the frozen evaluator before starting the full measurement and keep adverse results. No CI.
