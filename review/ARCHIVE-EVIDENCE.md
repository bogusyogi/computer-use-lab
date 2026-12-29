# The report was archived. Was it this operation?

A report that says “archived” might reflect another person’s action. If the user asked for this agent to perform an effect, a dependent note needs evidence of the requested operation. A job merely asking whether the report is archived has a different completion condition.

## Failure and repair

[Plan](../field/archive/PLAN.md) and [original output](../field/archive/before.json) at a800039. In six of 13 mocked schedules, the lab worker wrote a note and reported success with zero archives from the job. A foreign archive appeared after a refused send, before handoff, or after an uncertain delivery. Three other reads returned a string, number or record instead of the documented boolean. In two more schedules the worker dispatched even though the report was already archived or lacked an established open state.

[Revised results](../field/archive/after.json) preserve one archive and one note for ordinary completion, interruption after the effect and late confirmation. All ten other cases stop with no note. Initial refusals never turn into a new dispatch, and a recorded refusal is not reconsidered on the basis of a later visible state. A timeout stays uncertain. Each case has two explicit resumes.

[In-progress jobs](../field/archive/history.json) require the actual operation receipt at first note admission. Reopening with a matching durable record admitted one note. With a legacy or mismatched record both held. Jobs with an already admitted note retain the separate [read-only note recovery](NOTE-RECOVERY.md) contract.

## How the lab represents an effect

- The [worker](../journey/service.py) derives the operation label from the job, generation, site, full report record and destination that its existing approval checks bind. The normal path verifies an open report before dispatch. Its single-post adapter adds the operation label to the approved empty laboratory POST. The label correlates the reply. It grants no authority.
- The cooperating [fixture receiver](../journey/archive_receipt.py) serializes acceptance per report and operation, exposes the marker on the report only while archived, and retains its own event list across a simulated view reset. The worker requires a positive provider check. It stores operation proof with the step, then verifies the evidence again when admitting a new note.
- The earlier weak and browser-direct comparison arms deliberately lack this attribution. Keep them confined to the synthetic fixture. The [receiver](../journey/journey.py) is in memory. It accepts one bound archive per report for this study. It cannot represent a new intentional unarchive and subsequent rearchive. In a real system the resource owner must also enforce revision, account, entitlement, receipt lifetime and current intent. See the [provider study](PROVIDER.md).

## What actually ran

Four [offline checks](../field/archive/test_claims.py) passed. The in-memory transport carried the marker and refused a second identical request through that adapter. Eight concurrent proposals with different labels for one fixture report resulted in one acceptance. The receiver rejected a subsequent tagged reapplication after restoring the visible state alone. The store, worker and handler tests use temporary SQLite and mocked providers. Earlier 21 prompt cases, nine legacy save replies, three reader transitions, 36 handoffs, 13 interrupted notes, ten cancellations and two replacement schedules retained their results. Six recovery tests, three receipt tests and the isolated approval claim passed.

The new live browser path was syntax checked only. No browser, server, network request, native app, real model or CI ran. A page attribute is not an independent trustworthy receipt from an arbitrary website. The design assumes the cooperating application controls the fact. A real provider must prove it independently of an untrusted document, or report unknown. The former live browser scores predate this change.

~~~sh
python3 -B field/archive/claims.py | cmp - field/archive/after.json
python3 -B field/archive/history.py | cmp - field/archive/history.json
python3 -B field/archive/test_claims.py
~~~
