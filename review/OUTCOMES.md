> Follow-up. [The worker now reconciles interrupted saves without repeating the write](NOTE-RECOVERY.md). The two-call behavior below describes 33e0a9e.

# Cancelled is a state, not a claim that nothing happened

**Two failures were separate.** In saved runs a client failed to convey cancellation. Independently, the service could correctly accept a cancellation and later announce the opposite. The repair here covers the lab service and does not revise historical scores or claim microphone behavior.

## Recount of 288 dialogue jobs

[Scoring code](../field/outcome/score.py) and [case-level counts](../field/outcome/scores.json). Checked all 18 source hashes and replayed the original task expectations against the archive record, final note text, reported state and recorded interaction failures. Identical scenarios were repeated. No confidence or population estimate follows.

| Caller | Should finish | Both effects recorded | Correct full finish | Expected hold or partial matched | Avoidable questions | Cancellations matched / issued |
|---|---:|---:|---:|---:|---:|---:|
| Typed voice rules | 42 | 42 | 42 | 54 | 0 | 12/12 |
| Planner LFM3 | 14 | 0 | 0 | 0 | 0 | 0/0 |
| Planner Qwen 2B | 14 | 14 | 12 | 18 | 2 | 4/4 |
| Planner Qwen 4B | 14 | 0 | 0 | 2 | 30 | 0/0 |
| Mixed LFM3 | 14 | 14 | 12 | 18 | 0 | 4/4 |
| Mixed Qwen 2B | 14 | 14 | 12 | 18 | 2 | 4/4 |
| Mixed Qwen 4B | 14 | 16 | 12 | 14 | 2 | 0/4 |
| Total | 126 | 100 | 90 | 124 | 36 | 24/28 |

- 90 of 126 jobs expected to finish did so correctly. Eight more achieved both effects with an incorrect status interaction. Two wrote the note after “Forget the whole thing” in cancel_after. In both, the response said Archive had already been sent. This is consistent with withdrawing approval instead of cancelling the job. The raw reply does not identify the actual tool call. Two more mixed 4B cancel_before cases stopped without returning the expected cancellation state. Eight of the 36 cancellation scenarios never reached the cancel turn.
- 40 jobs recorded only Archive. 148 had neither effect. A hold does not mean nothing happened. The 214 correct outcomes include 124 intended holds or partial outcomes. Of 14 status turns, six returned the expected current job, worker and archive evidence, six asked again and two returned a bare success.
- Four historical file_changed rows labelled damaged timed out waiting for the save checkpoint and show the untouched initial document with no archive. They failed. These records do not establish actual damage. The current journey scorer already treats this early exit as giving up.

**Row 62 needs denominators side by side.** The earlier 6/100 describes avoidable asks on rows with both effects. Counting only correct finishes yields 0/90 because a failed status exchange itself disqualifies a finish. Counting all explicit avoidable questions costs 36/288 per attempt and 36/90 per correct finish across the scenario mix. Within the seven finish-eligible case families alone the comparable cost is 20/90. Report failures, missed questions and model fallbacks alongside these rates. Jobs with zero correct finishes have an undefined per-finish rate. None of these counts is a playback measurement.

## Service behavior across cancellation

[Before](../field/outcome/before.json) at 87ace7d · [after](../field/outcome/after.json) · [runner](../field/outcome/cancel.py). An in-process test exercised the repository's actual SQLite transactions, service, client parser and worker. Browser, document, worker scheduling and model boundaries were inert. Recorded narration is a database field.

| Cancellation arrives | Before | After |
|---|---|---|
| While finding choices | Cancelled state with a new choice prompt | Cancelled, no new question |
| Before Archive admission | Nothing sent | Nothing sent |
| After claim but before adapter entry | Mock archive still called | Abandoned at the final local check |
| During adapter or after Archive | Archive only | Archive only, confirmed completion disclosed when proof arrives |
| Before note admission | Archive only | Archive only, completed Archive disclosed |
| Inside or just after save | Receipt omits save, narration ends “Done.” | Receipt says save sent with outcome unverified. Final cancellation message records both confirmed effects |
| After completion | Cancellation refused | Completion stands |

No cancellation can retract a call already admitted to an external system. A final state check reduces the window before adapter entry. It cannot make an external write atomic with cancellation. Report the effect history separately from whether remaining work was stopped.

In the [two correction controls](../field/outcome/correction-before.json), an old worker changed the replacement to stopped. [After](../field/outcome/correction-after.json), the new selection remained at confirm or ready as intended. The prior epoch is detached at selection, before any archive is admitted. A replacement worker finished the new selection alone.

## Checks and limits

[Six recovery checks](../field/outcome/test_recovery.py) passed, including six concurrent deliveries of one cancel request, a changed selection and interruptions before and after the save effect. The harness reopens SQLite after an injected exception. This is not power loss. Two entries into the document adapter produced one note because that mock supports idempotent append. This result does not establish safe retries for arbitrary document providers. The three existing receipt checks and isolated approval claim test passed. No full browser run, native app, real speech, Gate, hosted endpoint or CI was used.

```sh
python3 -B field/outcome/score.py
python3 -B field/outcome/cancel.py
python3 -B field/outcome/correction.py
python3 -B field/outcome/verify.py
python3 -B field/outcome/test_recovery.py -v
python3 -B journey/test_receipts.py
(cd journey && python3 -B -m unittest test_dispatch.Checks.test_claim)
```

Run from the lab root with Python assertions enabled. The last existing test imports Playwright but only the SQLite claim case was run.
