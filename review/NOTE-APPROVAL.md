# The deadline covers each new write

The original report confirmation binds an item, report service, document and reference. The worker checked its deadline only at Archive. If it restarted before adding the note, that second write could happen after expiry. I adopted a conservative interpretation of the existing time limit. It applies at each new write admission. A later read can establish what an earlier write already did.

[Pre-change plan](../field/allowance/PLAN.md) at `969fde8` · [before](../field/allowance/before.json) · [after](../field/allowance/after.json). All ten schedules ran on a real SQLite service with mocked providers. The fixture moved the stored deadline or varied the stored approval. No machine clock, file belonging to a user or real report was changed.

| Fixture | Old result | New result |
|---|---|---|
| Ordinary run, restart with a valid grant | Both effects | Both effects |
| Withdraw before starting or while the worker waits | Ready until the worker ran | Immediately stopped, zero effects |
| Expiry before Archive | Held | Held |
| Expiry before the note or during a restart before the note | A new note in both | Archive only in both |
| Missing or changed approval after Archive | A new note in both | Archive only in both |
| Already admitted note, reply lost, grant expires | One note, checked on read | One note, checked on read |

## Renew only the unfinished effect

The [worker](../journey/service.py) records the new note admission inside the same transaction as checking the approval. The strong path requires prior archive proof. After simple expiry with intact evidence the trusted host may call `Service.note_offer(job)`. It locally presents the exact object, destination, reference and operation to the person. Only a new explicit human decision should call `Service.approve_note(offer, request, seconds)`. These are host methods. The generic client and a fresh spoken yes cannot invoke the review operation. There is no real trusted presentation UI or speaker authentication in this lab.

The [review logic](../journey/note_authority.py) checks the challenge, original content and file basis again. A renewed approval that expires before use yields a different challenge. An unknown, attempted or already verified save gets no new write path. Missing authorization or mismatched archive proof cannot be repaired by a yes. An exact retry with the same request ID replays the answer without a second write. Cancelling the whole job and withdrawing an unused grant remain distinct. An operation already admitted may still finish.

Nine [note checks](../field/allowance/test_note.py) passed, including eight competing approvals, changed targets after Archive, expiry of the replacement, cancellation, withdrawal, lost receipts and rollback. Fifteen listener tests and six outcome recovery tests passed. This is a conservative lab choice. The weak and browser-direct comparison arms are historical controls. No production approval library, native document adapter, real browser flow or hardware-backed clock was qualified.

## Same operation, different note

[Plan](../field/reportflow/REPEAT.md) · [paired logs](../field/reportflow/repeat.jsonl) · [transaction cuts](../field/reportflow/repeat_cut.jsonl)

Across two job roles the fixed-note receiver returned recorded for 6/6 changed replays. It accepted 16 excess operations across 26 calls, counting one excess per race. It only stores IDs. These are operation counts and cannot establish the text actually delivered. It was designed for a fixed note.

The comparison receiver checks the job, document, recipient and exact text before reporting a previous success. It requires a current, unexpired, unwithdrawn grant for a fresh append. It consumed the grant and inserted the note together. It reported zero false matches in six changed replays, retained both originals, accepted two exact lookups, refused 14 changed or unauthorized new operations and admitted one of two competing repeats per role. No excess notes appeared on independent reopen. All trials use generation two after one resume, a simulated clock and a one-use grant. The process creating the grant is trusted. There is no live approval interface here.

Two SQLite statement interruptions after grant update or note insertion rolled back the entire transaction. Both reopens showed the original only and an unused grant. With a discarded committed reply the reopen showed two notes and a used grant. Submitting the same operation after inspection left exactly two notes in all three trials. This depends on one transactional store and cannot be inferred for a desktop click.

```sh
python3 -B field/reportflow/repeat.py > fresh-repeat.jsonl
python3 -B field/reportflow/repeat_cut.py > fresh-repeat-cut.jsonl
```

## Beyond the second generation

The paired experiment supplied a fixed generation of two. The receiver now requires the caller's expected generation and compares it to the active job inside the write transaction. Over [five successive generations](../field/reportflow/generations.jsonl) it recorded five distinct notes once each, recognized each exact replay and held 30 invalid requests including unknown jobs. An absent grant and four unused grants from earlier generations were refused. Each stopped job held a further request. Run `python3 -B field/reportflow/generations.py > fresh-generations.jsonl`. This is one notebook across four resumes, with no competing user or external provider.
