# Fresh wording, known answers and missing inference

**Keep the context checks for further experiments. Do not infer a live planner win.** The earlier [288 replays](DIALOGUE.md) used repeated wording. This follow-up froze [two answer sets](../field/transfer/PLAN.md) at f61f724. The expected responses were specified separately from the callers using the job contract. A single author wrote the new text and keys and knew both sets when designing the candidate. These are controlled language regressions. There was no independent human review, microphone or live model.

1. [First 72](../field/transfer/BASELINE.md), before tuning, at d8daeab. Voice proposed 11 false changes. The recorder refused eight. It accepted three stale choices, including one relative to another job's prompt. GuardedPlanner resolved 24 and needed a model for 48.
2. [Lock](../field/transfer/LOCK.md) at bc3c4bb. The candidate scored 71 on development, then 72 after a named-choice repair. The second set was still unrun.
3. [Second 72](../field/transfer/B.tsv), [every proposal](../field/transfer/B-once.json), [breakdown](../field/transfer/B-families.json). First and only evaluation of this candidate on B. The candidate passed the six predeclared screening checks. The unusually high result warrants a test on someone else's wording.

| Suite B | Exact / 72 | Direct status / 12 | Status incl. repeated yes / 15 | Needed clarification given / missed / unresolved | Correct choices + renewed questions / 10 | Extra questions | False proposals | Model unavailable |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| Voice | 24 | 1 | 1 | 11 / 7 / 0 | 4 | 39 | 9 | 0 |
| GuardedPlanner | 16 | 1 | 3 | 5 / 0 / 13 | 0 known | 0 known | 0 known | 56 |
| Previous proposal rule | 25 | 5 | 8 | 17 / 1 / 0 | 0 | 38 | 0 | 0 |
| Contextual | 72 | 12 | 15 | 18 / 0 / 0 | 10 | 0 | 0 | 0 |

On the same 16 cases handled without a model by both original callers, Voice got 11, GuardedPlanner and Contextual each got 16. The candidate's observed advantage over GuardedPlanner is coverage. We do not know how the missing inference would have turned out. Voice made 39 unnecessary asks, or 54.17 per 100 constructed cases. For GuardedPlanner the comparable range is 0 to 59.72 if each unresolved non-question case costs up to one reply. None of those extra replies was observed as sound.

**Three accepted detours again.** In B rows 49, 50 and 53 Voice treated “other” as a fresh change despite a different generation, a different selection, or a switch from A to B. The job ID on row 53 matched the current job but the preceding question did not. The model boundary intercepted all three on GuardedPlanner. The other six Voice proposals were refused. The contextual adapter checked which question was current and issued a clarification in all three. Status calls increased from nine in Voice and 12 on the resolved guarded path to 51 across the full candidate set. No time or energy savings can be inferred.

**Decision.** Keep identity and freshness checks independent of the text model. An explicit select needs a unique current option. A relative correction needs the prior question too. Revalidate generation when the change is submitted. Propose a new approval after selection. Distinguish a question about cancellation, a request to stop speaking, a withdrawn approval and cancellation of the job. Every effect in this study was mocked. The candidate is isolated from the live service.

**Blocked comparison.** [Local assets and historical runner](../field/transfer/BASELINE.md#can-a-live-local-comparison-be-run). Three named GGUF targets, no corresponding weights or local runtime, no configured endpoint. Static embeddings are a different experiment. The frozen scorer and old model results remain unchanged.

## Reproduction

From the repository root with Python 3.11+ and assertions enabled, compare stdout to the committed receipts. Only final turns are measured. No ASR, latency or playback data was invented.

```sh
python3 -B field/transfer/test_context.py
python3 -B field/transfer/candidate_only.py
python3 -B field/transfer/evaluate.py B --candidate
python3 -B field/transfer/report.py field/transfer/B-once.json
```
