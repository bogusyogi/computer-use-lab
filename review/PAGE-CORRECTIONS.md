# Which “other one”?

The [channel comparison](CHANNELS.md) extends the onset check to a pair of page results and a report conversation. The evidence below describes the earlier stage.

The old queue looked for the last successful click anywhere. A new speaker could redirect a previous caller’s page. A correction to an accepted report could become Back and a click in that page. After a failed navigation, the lookup could skip over the failure and resurrect an old choice.

## Evidence

[Pre-change plan and scenarios](../field/navigation/PLAN.md) at `c39d87e`. [Original queue](../field/navigation/before.json) and [revised queue](../field/navigation/after.json). The fixture uses the typed Stream, SQLite and synthetic records of prior selections. It disables the scheduler. The revised fixture uses a real digest for the synthetic landing URL. Rechecking the frozen implementation with that change left its baseline byte-identical.

| Observation across 23 deliberately selected schedules | Before | After |
|---|---:|---:|
| Unwanted admissions of Back plus a result selection | 15 | 0 |
| Ambiguous changes to a report when a page choice was also present | 2 | 0 |
| Correct page corrections admitted | 2 of 2 | 2 of 2 |
| Correct report correction admitted | 1 of 1 | 1 of 1 |
| Schedules matching expected queue and report state | 6 of 23 | 23 of 23 |

No page moved. Admission is the outcome measured here. These targeted cases cannot estimate a field error rate.

[Seventeen additional typed pairs](../field/navigation/questions-after.json) come from the existing stream fixture. Of those, 14 plain browser commands remained admitted. Adding a question mark to the same 14 texts previously [admitted all of them](../field/navigation/questions-before.json) and now asks on all 14. Three noncommands remained ignored. **Cost** was three extra questions on three deliberate searches where the question mark was part of the query. Quoted search content and uncertain speech need distinct typed slots in a real client. Prosody and recognition errors were not tested.

The [report handoff replay](../field/navigation/handoff.json) also changed. Removing a redundant lookup moved two Stream changes from a client question to a refused service proposal, matching Voice. The two jobs ended in exactly the same states as [before](../field/handoff/jobs-after.json) in all 36 schedules. Both callers now exposed the attempted change in the two races. Count these separately from accepted detours.

## Contract

1. A successful queue call ending in a click returns an opaque selection reference to that stream. An affirmative, an identity alone or a global history search cannot recover it. A pending report and a page selection together require clarification for an ordinal or relative choice. With a report attached, a relative report change stays in that domain even after the job ends. A user can give an explicit page command.
2. [Queue admission](../journey/navigation.py) requires the exact last row, the original reference, a matching successful click, exactly two results and navigation evidence. It rechecks the service incarnation, Stop counter and a 30-second host interval from initial queueing. The interval is a lab bound. Receipt replay uses the original request identity. Eight concurrent requests with distinct IDs admitted one pair.
3. The service records dependencies. A failed or unknown parent holds dependent moves, including the second half of a correction. A separate explicit navigation starts an independent chain. Stop still cuts all waiting steps. Legacy queued rows without context are dropped. On worker replacement, a step already in progress is unknown. A completed Back followed by a held click leaves the page changed.
4. The [adapter](../journey/adapters.py) checks the target tab and both history entries before Back. Before the alternative click it compares the original history identity and a digest of both ordered links with their URLs, text, label, target, download, disabled and title fields. It compares the URL and the list again in the same page task as invoking the link. A mismatched destination after navigation is unknown. A recorded browser exception alone never proves non-delivery.

## What still needs a browser

The [17 tests](../field/navigation/test_navigation.py) cover queue ownership, lost workers, expiry between steps, snapshot data, changed links, competing submissions, structured arguments, punctuation and the two handoff races. The page function passed a JavaScript syntax check. The adapter was not connected to Chrome. Run back-forward cache, lost tab, target replacement, redirects, page changes at invocation, Stop during Back and the complete stream suite on a disposable browser before treating this as qualified.

History checks do not lock a tab, attest page behavior, prove visibility or make link navigation harmless. The implementation still trusts its shared-key laboratory clients and an ordinary browser command can have wider effects. A runtime change alone cannot silence an old process that is still alive. A late untagged “other” can still be attributed to the most recent pair within one stream. The [utterance-onset mechanism](VOICE-STOP.md) currently covers report jobs only. Retain the host gate and require app-side evidence for consequential actions.

Run `python3 -B field/offline.py --only navigation` for the admission checks. The full `python3 -B field/offline.py` ran 25 of 25 programs successfully with external application adapters disabled. The audit hook catches accidental network, process and signal calls in the selected child scripts. It is not an isolation boundary.
