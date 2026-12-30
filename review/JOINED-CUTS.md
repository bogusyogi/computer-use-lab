# What happens when Archive disappears mid-job?

[Queue](QUEUE.md) · [Recovery contract](JOINED-RESTORE.md) · [16 job receipts](../field/reportflow/join_cuts.jsonl) · [Recount](../field/reportflow/join_cuts.json)

Four callers raced to approve each fictional report in a sandboxed, offline Chromium context. The worker selected the second of two similar objects. The host handed the browser request to a separate SQLite process. That process exited before insertion, with the transaction open, just after commit, or normally. In every case the browser received no answer. The host reopened the ledger and checked the operation as well as the report. Each row below contains one job per column.

| Receiver | Missing reply only | Worker also exits after dispatch | Cancel after submission | Edit before saving |
|---|---|---|---|---|
| Before insert | Held | Held | Cancelled | Edit never reached |
| Inside transaction | Held | Held | Cancelled | Edit never reached |
| After commit | Finished | Finished | Archive only | Finished with edit |
| Normal exit | Finished | Finished | Archive only | Finished with edit |

All 16 jobs admitted one approval each, replayed its answer, rejected the obsolete selection and issued one Archive request. Six finished. Two cancellations retained a confirmed Archive without a note. Eight left no effect in the independent record. The service retained uncertainty in those eight because it cannot infer final absence from a negative read. Both edits that occurred survived. The sibling document and peer tab stayed intact. Four worker exits and twelve receiver exits overlap in three jobs.

This is a controlled ordering study with a fresh disposable ledger per job. It cannot establish how a third-party server behaves after lost replies. The same application supplied the approval gate in every cell. See [the original control comparison](REPORT-FLOW.md) for the earlier isolated measurements.

## Reproduce

The receipts above precede the cancellation wording fix. For the original messages use [the original source](https://github.com/bogusyogi/computer-use-lab/tree/0953e64f030b53c8435d3a873e1860f49d70d7ee). The effect check ignores message wording. Use the existing Linux Playwright and sandboxed Chromium setup with no desktop overrides.

```sh
d=field/reportflow
python3 -B "$d/join_cuts.py" > fresh-cuts-browser.jsonl
python3 -B "$d/check_join.py" fresh-cuts-browser.jsonl
```

## A separate editor process

[Ten editor receipts](../field/editor/join_receiver.jsonl) · [Recount](../field/editor/join_receiver.json) · [Earlier editor comparison](EDITOR.md)

In each job the receiver died after commit and the browser reply disappeared. A separate offscreen Qt process held two unsaved drafts. We ran both tab positions with reordering, worker exit after saving, a blocking dialog after the disk write, a lost editor reply and cancellation before saving. Each job had one confirmed Archive. The six jobs with reordered tabs, worker exits or lost editor replies finished with exactly one reference on disk and in the intended draft. Two dialogs left only the disk copy updated. Two cancellations left both notes unchanged. All ten retained the peer draft, sibling file and clipboard. No duplicate or false completion appeared. Two jobs recorded focus movement. This does not qualify background use.

```sh
python3 -B field/editor/join_receiver.py > fresh-joined-editor.jsonl
python3 -B field/editor/check_receiver.py fresh-joined-editor.jsonl
```

The editor requires the existing Linux system Python and Qt setup. Its test data and communication stay inside the disposable lab. It is not a native TextEdit or Windows result.

## Cancellation messages after late evidence

In both Archive-only cancellations the service reported a proven Archive in the final goal but its active message still asked the listener to check whether Archive completed. The same disagreement reproduced at the Save boundary in a service test. The cancellation response at the moment of the request remains historical. As later evidence arrives, the service now refreshes the matching active speech record inside the transaction updating the step. It cannot retract words already played. Neither hush nor spoken Stop creates another message.

[Four follow-up browser jobs](../field/reportflow/late_status.jsonl) crossed a receiver exit inside the transaction or after commit with an explicit hush or no hush. The two hushed jobs stayed silent. The remaining messages correctly distinguished verified from uncertain Archive. The original note remained unchanged in all four. This measures speech records, with no synthesized or live playback.

```sh
python3 -B field/reportflow/test_cancel_voice.py
python3 -B field/reportflow/late_status.py > fresh-status.jsonl
python3 -S -B field/reportflow/late_status.py fresh-status.jsonl
```

The wider offline run initially matched 38 of 40 expected outputs. The two differences were seven active narration strings across the [cancellation](OUTCOMES.md) and [reconciliation](NOTE-RECOVERY.md) fixtures. The comparison required equality of every other field. The two affected programs passed with the corrected expected messages, and the saved outcome verifier passed. The unchanged 38 were not rerun. These checks exercise service records, not audio output.
