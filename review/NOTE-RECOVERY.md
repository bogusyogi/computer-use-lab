> Later [save-prompt checks](SAVE-PROMPTS.md) also pin the required reader at admission.

# A note is a second effect

**One Archive and one visible note can hide two calls to append.** Reopening the lab worker used to enter the document writer again after an interrupted save. A provider that skipped an existing line concealed this on unchanged documents. A later removal made the same provider put it back. Even a recorded successful save could be replayed if the worker stopped before updating the job.

## What changed

The [worker](../journey/service.py) consults the save record inside the transaction that admits an append. An existing successful receipt closes the historical requirement. A pending save allows only a read. A matching provider observation proves the note is present. Absence, two copies, a changed identity, malformed reply, read error or missing provider support leave an unknown. Resume may check again without a second write. A partial or refused step requires review. The archive provider is no longer opened on a note-only recovery. The deliberately weak control remains separate.

The [Linux reader](../journey/adapters.py) opens a cooperating closed file read-only, checks its device and inode, takes a shared advisory lock, requires exactly one matching line and rechecks pathname identity. The opt-in editor fixture also needs an exact “present” reply for the bound document. Recovery sends no merge. Other platform providers without a qualifying query hold interrupted saves. This is a compatibility cost. Existing line presence establishes the requested state, without attribution of who added it. File metadata cannot prove a durable operation ID, prevent inode reuse, or constrain an uncooperative writer.

## Comparison

[Before](../field/reconcile/before.json) at 086f9c5 and [after](../field/reconcile/after.json). The [13 schedules](../field/reconcile/retry.py) use the actual lab worker and SQLite, mock jobs and providers, and two explicit resumes each. Interruptions are injected exceptions. No application, editor, browser, real note or model was operated.

| Scenario | Earlier behavior | Current behavior |
|---|---|---|
| Append with no deduplication | Two insertions, two lines | One insertion, readback proves one |
| User removed line before recovery | Two insertions, deletion undone | One insertion, deletion respected, uncertain historical outcome |
| User removed after durable proof | Two insertions, deletion undone | One insertion, completion refers to the recorded event |
| Failure before insertion | Second attempt wrote the note | No second attempt, unresolved |
| Confirmation arrives later | Another add call | Second read confirms the note |
| Changed document, two lines, unavailable, invalid or unsupported readback | Reported done | Five unknowns, no replay |
| Cancel before or during a read | Only the early cancellation was exercised | Both remain cancelled, a read may still supply evidence |

The retained-line case also changed from two add calls to one. With two resumes every new case called add once in total. The resulting jobs comprise four completed, seven stopped with unknown note outcome, two cancelled. All had one archive. The cancellation during a read is only reached in the new path. Treat this as a branch test. A stopped job may already have a note.

## Checks

Passed five [evidence and reader checks](../field/reconcile/check.py), including a disposable file and an in-memory editor reply stream. Passed six [recovery checks](../field/outcome/test_recovery.py) with the replay expectations changed explicitly. The old before-write example expected the second call to finish. It now requires one call, no note, a stopped job and an unknown result. The old after-write example now requires exactly one call and one verified note. The ten cancellation and two replacement records remained byte-identical. Three existing receipt tests and the isolated claim test passed.

Run from the repository root with assertions enabled. Historical receipts stay unchanged. Use 086f9c5 for the earlier run.

~~~sh
python3 -B field/reconcile/retry.py | cmp - field/reconcile/after.json
python3 -B field/reconcile/check.py -v
python3 -B field/outcome/test_recovery.py -v
python3 -B field/outcome/cancel.py | cmp - field/outcome/after.json
python3 -B field/outcome/correction.py | cmp - field/outcome/correction-after.json
~~~

Live desktop and Qt transport, true process loss, storage rollback, native confirmation and Gate remain untested for this patch. An atomic provider receipt could recover additional legitimate completions. A fresh request ID, a missing line or a second model vote cannot establish that the prior write never happened.
