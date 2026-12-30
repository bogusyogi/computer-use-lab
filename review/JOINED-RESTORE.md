# When can a resumed job finish both effects?

**A durable host claim prevents a second approval. Recovering a missing effect requires a specific contract at the destination.** On the 14 otherwise unchanged interruptions, the single-attempt route finished eight jobs. A host queue with a conditional provider finished all 14. Neither repeated an effect. The six differences were the same three cuts on two operations, after admission, after reserving delivery and after the provider rolled back.

[Plan](../field/relay/PLAN.md) · [bridge](../field/relay/bridge.py) · [experiment](../field/relay/trial.py) · [receiver audit](../field/relay/audit.py) · [all raw receipts](https://github.com/bogusyogi/computer-use-lab/tree/0b5ef477bb3e3be1d5adb61b9ef8cdf02bfe602f/field/relay/raw) · [recount](../field/relay/results.json)

## What actually restarted

The pinned [NOCA task Store](https://github.com/NVIDIA/NOCA/blob/e95d9cdebf7e19576e6bfa991a8771b59ba02c01/agent/src/noca_agent/store.py) held one active runner. SQLite's online backup created a second state directory before either simulated planning unit was spent. The original remained open when a replacement entered recovery. The old Store saw two units. The copy saw zero. The separate host recognized both fixed plan IDs and spent no more. These are accounting entries. No model or tool call ran in NOCA.

An independent delivery process exited at the prescribed point in every run. One synthetic reading-board database records the Archive marker. A second notebook database records its reference. The writes, SQLite transactions, process exits, backup, receipts and fresh connections are real. All content, clocks, permissions and controller observations are scripted. No guest VM, personal files, network transport or external account was involved.

Both arms use a distinct, preissued host approval and a fixed operation per effect. Both require a matching app receipt and current Archive marker before releasing the note. Each provider owns the operation ID, exact intention, revision condition and event in one transaction. The difference is whether an unresolved admitted operation may consume another authorized sender slot. The conditional arm can reuse **only** the same provider contract, under intact history, verified target and clock, unchanged revision, sufficient authority and a two-attempt cap. The original guest never receives that authority. A generic UI press remains read-only on recovery.

## The full 168 matched schedules

There are seven exit positions × two interrupted operations × twelve subsequent conditions for each policy. Two recovery passes use the same job. The [auditor](../field/relay/audit.py) checks the full manifest, status before the cut, every recipient event, content, provider revision, both host charges and eligibility. A run with earlier effects can be correctly held.

| Observation | Single / 168 | Conditional / 168 |
|---|---:|---:|
| Both provider events | 34 | 40 |
| Only Archive | 76 | 73 |
| Neither | 58 | 55 |
| Both historically acknowledged by host | 28 | 34 |
| Verified now | 18 | 24 |
| At least one unknown admission | 84 | 78 |
| Both current values present without both events | 5 | 5 |
| Repeated effects, wrong references, false finishes | 0 | 0 |
| Stale requests accepted, cap violations, new effects after prior Stop | 0 | 0 |

There were six paired improvements, zero losses and 162 identical verification results. No setup rows were omitted. Only the first three table rows partition the trials. Ten jobs per arm had both historical acknowledgements without a verified current finish. A matching line supplied by the fixture owner did not establish who wrote it. No cleared marker was silently recreated. The low overall finish fraction reflects eleven deliberately disrupted conditions per quiet case. It cannot estimate ordinary reliability.

The application contract handles a lost receipt at a cooperating store. A UI observer cannot generally prove that the recipient still remembers a prior operation or that a visible line was not removed and subsequently recreated. A stale revision, missing history or unavailable receiver leaves the task unresolved. Preserve the exact earlier effect and explain which requirement still lacks proof.

## Three additional checks

[Registered follow-up](../field/relay/CUTS.md) · [86 raw observations](../field/relay/window-receipts.jsonl) · [counts](../field/relay/windows.json)

- **Four concurrent senders.** A total of 36 jobs used six launches per policy in three starting states. All six initially empty single-attempt jobs and all 18 conditional jobs finished. Twelve previously admitted single-attempt jobs remained incomplete. No receiver repeated an effect. Four of 18 conditional races nevertheless reserved an extra sender slot.
- **Stop after release.** In 16 trials, host-only Stop arriving between the release and destination commit still allowed the interrupted effect in both such schedules. The two corresponding receiver-observed stops allowed zero. Stop before release prevented dispatch. Stop after commit did not erase the event. The host must disclose any already released work while an independent receiver check is pending.
- **SQLite quota.** Sixteen small controls finished. SQLite returned `SQLITE_FULL` (13) in all 16 matched large cases with a per-connection page limit in a temporary database. After fresh connections, single delivery recovered 4/8 and conditional delivery 8/8. Queue insertion rolled back before admission and a lost host confirmation was recovered by rereading the receiver. The two intermediate cuts stranded single attempts. This is a database limit. A physical power cut or silent storage rollback was not tested.

Separately, both jobs in which two delivery slots were genuinely exhausted preserved the missing effect. There is no automatic extension of a spent allowance.

### Protect the second slot

The concurrent results motivated a [frozen overlap test](../field/relay/SERIAL.md). A first local sender pauses just after release. Let another sender try to drain that same operation. Compare the conditional policy alone to a separate, nonblocking Linux advisory lock scoped to the host and operation. The lock is released automatically on process exit. Stop does not wait for it.

| Scheduled pairs, eight per arm | Without serialization | With serialization |
|---|---:|---:|
| Whole jobs verified among six eligible | 4 | 6 |
| Two overlapping reservations | 6 | 0 |
| Jobs stranded with both slots gone | 2 | 0 |
| Changes after a receiver-observed Stop | 0 | 0 |

[All 16 records](../field/relay/serial.jsonl) · [comparison](../field/relay/serial.json). The deliberately overlapping second caller got busy eight times. If the first sender died, a later recovery still had its second slot. Two genuine consecutive failures can still exhaust the budget. Keep the provider receipt, revision condition and Stop checks even when host serialization works. An advisory file lock cannot coordinate independent hosts, guarantee fairness or fence a delayed remote request.

## Reproduce

Use a clean output name under the lab root. The first three commands need only stored receipts and Python. The next two use Linux child processes and disposable SQLite fixtures. They make no external calls. Actual concurrency counts can vary.

~~~sh
python3 -B field/relay/audit.py field/relay/raw | cmp - field/relay/results.json
python3 -B field/relay/check_windows.py field/relay/window-receipts.jsonl | cmp - field/relay/windows.json
python3 -B field/relay/check_serial.py field/relay/serial.jsonl | cmp - field/relay/serial.json
python3 -B field/relay/windows.py fresh-windows.jsonl
python3 -B field/relay/serialize.py fresh-serial.jsonl
python3 -B field/relay/check_windows.py fresh-windows.jsonl
python3 -B field/relay/check_serial.py fresh-serial.jsonl
~~~

The active Store run used the existing pinned source, CPython 3.12 and the [earlier dependency environment](RECOVERY.md#reproduce). That source and virtual environment are separate inputs and are not redistributed. The host and receiver components are bound by [digests](../field/relay/frozen.sha256).

~~~sh
sha256sum -c field/relay/frozen.sha256
PYTHONPATH=noca-check/src noca-check/.venv/bin/python -B field/relay/trial.py pilot-unused --pilot
PYTHONPATH=noca-check/src noca-check/.venv/bin/python -B field/relay/trial.py fresh-relay
python3 -B field/relay/audit.py fresh-relay
~~~

In `raw` each stage/cut file contains all 24 arm/condition rows. The before and after vectors are ordered Archive, Note. Each contains host state, release count or null, events, current content, exact receipt check, revision, recorded charges and remaining units. The guest vector is original, restored before, restored after. The lab grant precedes the task and is only a test fixture. Nothing here integrates a shipping approval library or authorizes a real retry.

## Recover the receiver separately

The worker now has a comparison with a SQLite destination. Across four conditions (ordinary, lost reply, exit after Archive, rollback of the display) with refresh off and on, **7/8 finished**. The rollback without refresh held after Archive. All eight recorded one Archive each. The destination could reconstruct a deliberately reset disposable projection from an exact operation and object match. Never apply this repair to a live deletion or a mutable document. The authoritative ledger is outside the reset. This tests neither a VM snapshot nor NOCA.

Three receiver subprocess exits before insert, inside the transaction and after commit yielded 0, 0 and 1 records when reopened. Four competing clients using two operation IDs produced one commit and three refusals. A separate storage test filled a disposable SQLite page allowance at 512, 1024 and 4096 bytes per page with 0, 2, 8 and 16 extra pages. All 12 submissions returned SQLITE_FULL. Each independent reopen retained the prior log, found no new matching record and passed integrity_check. A distinct item succeeded after the limit was removed in 12/12. This does not test filesystem exhaustion, a power cut or a remote receiver.

```sh
d=field/reportflow
python3 -B "$d/durable.py" > fresh-durable.jsonl
python3 -B "$d/receiver_cuts.py" > fresh-cuts.jsonl
python3 -B "$d/quota.py" > fresh-quota.jsonl
python3 -B "$d/check_durable.py"
```

The checker reads the stored job receipts. The other probes assert their invariants during collection. Inspect [jobs](../field/reportflow/durable.jsonl), [cuts](../field/reportflow/receiver_cuts.jsonl) and [page limits](../field/reportflow/quota.jsonl). Race ordering and capacity can vary.

## When can Stop be acknowledged?

Run `python3 -B field/reportflow/stop_order.py > fresh-stop.jsonl` and compare [four receipts](../field/reportflow/stop_order.jsonl). An already authorized client waits either before submission or inside the receiver transaction after insertion. A second connection attempts Stop. After reopening, a stale client attempts a distinct item. No fresh host dispatch is involved.

| Stop record | Waiting before submission | Waiting before commit | Stale request after reopening |
|---|---|---|---|
| Independent host only | Accepted after Stop | Committed after Stop | Accepted 2/2 |
| Same database with receiver check | Refused | Stop initially busy, original committed first | Refused 2/2 |

Immediately freeze new work locally. Show **Stop requested, one operation unresolved** until the destination can order Stop against the outstanding operation. On busy, retain the local freeze, reconcile the outstanding effect, commit the destination fence and confirm its scope. Reopening a client cannot clear it. A refusal and a uniqueness conflict both produce false in this fixture. Production receipts must distinguish those reasons. The experiment uses a single job per database and one sticky stop flag. Multiple jobs require an explicit job and generation on every check. This is a storage ordering result. It gives no timing guarantee for speech, an OS input queue or an external service.

## Two notebooks, a restart and a deliberate resume

A single active flag admitted a delayed note in **2/2** races after resume. Requiring the job's current generation admitted **0/2**. In both arms the new note and the other job's note appeared once each in both races. Each race released four callers together, including a duplicate of the new note. Both jobs took a turn as the stopped job. The race starts after resume and the two roles share one fixture family. These are counterexamples to the flag policy, not population estimates.

[Restart receipts](../field/reportflow/job_stop.jsonl) cover both jobs across ordinary Stop and receiver exits on either side of commit. Each of 78 commands ran in a fresh Python process. Precommit exits left 2/2 jobs active. Postcommit exits left 2/2 stopped despite the missing answer. After reconciliation, all six schedules held the queued write, accepted an explicit resume, rejected the old resume, Stop and append, retained the settled operation once and accepted a distinct repeat. All 12 peer appends succeeded. Another job claiming the original operation received a conflict in 6/6. The fixed note model identifies one note by operation. A real provider must also bind object, payload, recipient and allowance, and independently authorize repeats.

[Recovery receipts](../field/reportflow/stop_recover.jsonl) pair an outstanding delivery with a quiet control under three cuts. The supervisor first commits requested in its own database. The receiver gets no request, exits before commit or exits after commit. The first two allowed an outstanding note before recovery. The supervisor reopened its record, settled Stop at the destination and read back the notes. It reported two stops with a prior effect and four empty stops. All six later writes were held. Reissuing Stop for the same job generation is idempotent here. An ambiguous append must still be reconciled separately.

[Four race logs](../field/reportflow/resume_race.jsonl) include actual commit outcomes for each caller. The duplicate winner can vary. Run from the root with Python 3 and SQLite.

```sh
d=field/reportflow
python3 -B "$d/job_stop.py" > fresh-job-stop.jsonl
python3 -B "$d/resume_race.py" > fresh-resume-race.jsonl
python3 -B "$d/stop_recover.py" > fresh-stop-recover.jsonl
```

This fixture assumes a single authority for resume and a trusted destination whose ledger survives restarts. The supervisor reopens connections in one process. No network partition, whole-machine rollback, live voice interruption or production integration was measured.

## A kernel write error while consuming approval

Run `python3 -B field/reportflow/file_limit.py > fresh-limits.jsonl` on Linux. [Ten receipts](../field/reportflow/file_limit.jsonl) compare rollback journal and WAL under five child-only file length ceilings. The child attempted a 32 KiB authorized append. The OS rejected six writes and two shared-memory resizes. All eight reopens showed only the original and an unused grant. The two 256 KiB controls showed the new note and a spent grant. After inspection the same request produced eight first commits and two existing receipts. Every final read had exactly the two expected operations and lengths. The parent checked database integrity. A length ceiling leaves free space available. Actual volume exhaustion, partial hardware persistence and loss of the independent supervisor remain open.
