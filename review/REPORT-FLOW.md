# A single claim still let unwanted writes through

**Reserve once, then recheck each write at handoff.** Every one of 44 initial jobs admitted just one approval, even with four simultaneous callers. Twelve jobs still went too far. A withdrawal or deadline could arrive after the grant was spent, while the host could still prevent the write. The corrected lab worker met the requested effects on 44/44 matched jobs. Sixteen were supposed to finish both effects.

[Original plan](../field/reportflow/PLAN.md) · [Fixed oracle](../field/reportflow/score.py) · [Initial receipts](../field/reportflow/before.jsonl) · [Paired receipts](../field/reportflow/after.jsonl) · [Read-only recount](../field/reportflow/summary.json)

## What actually ran

A disposable child ran the [job service](../journey/service.py) against a fresh SQLite record. An independent parent owned an offline, sandboxed Chromium 156.0.8078.79 context, two same-title tabs, a fictional two-report catalogue and its in-memory event log. The Linux file provider locked and appended to a temporary file. The parent checked its bytes and the bystander document. The renderer's JS produced an actual browser request. Playwright intercepted it and used a local sink. No server, login, real archive, physical display, application editor or VM was involved.

Each job selected Sales, corrected to Finance, tried the obsolete approval, raced four new request IDs and replayed the accepted request. All 44 jobs per arm rejected the old decision, kept one grant, replayed the same accepted response and preserved both bystanders. The window ID, equal titles and distinct tabs were checked at 40 Archive press points in each arm. Four jobs per arm ended before that point. The peer-front case explicitly brought the other tab forward. The independent log, page projection, operation identity, note, service status and active speech are separate observations in each row. The parent manually schedules each worker. This does not exercise a daemon's wake-up loop.

| Measurement | Original | Rechecked |
|---|---:|---:|
| Expected effects, including holds | 32/44 | 44/44 |
| Intended two-step jobs fully verified | 16/16 | 16/16 |
| Unwanted Archive | 8 | 0 |
| Unwanted Note | 6 | 0 |
| Jobs with either unwanted effect | 12 | 0 |
| Duplicated effect | 0 | 0 |
| Completed both requirements according to service | 20 | 16 |
| Only Archive occurred, and that was disclosed | 16/16 | 14/14 |
| Outcomes still uncertain to the worker | 8 | 8 |
| Deliberate worker exits | 14 | 14 |

Twenty-two scenarios ran twice each. Two jobs had both unwanted writes. An unwanted effect can be reported accurately. Counting only false success or duplicate writes misses this failure. The paired run held eight extra Archives and six extra notes without losing a requested finish. It received 32 browser POST attempts and forwarded 30. The two rejected at the request boundary had already reached the browser.

## What changed

1. A [host record](../journey/effect_release.py) separates a spent approval from the release of each effect. A first check precedes pointer delivery. The validated [single POST](../journey/dispatch.py) requires its own durable, single-use decision before local forwarding. The actual document adapter has another decision after its admission. The host matches worker epoch, job generation, base identity, choices, goal, operation and original or renewed review deadline.
2. Withdrawal can close the pending Note after Archive has been released. The receiver may still finish an issued operation. Neither cancellation nor a dead worker returns the consumed permission.
3. [Twenty additional cases](../field/reportflow/cuts.jsonl) matched the declared write boundaries. They include expiry before the POST, after its release, during Note admission and after Note release. Both fresh Note-only renewals finished without a second Archive. The second renewal request was refused each time.
4. A [separate local listener interrupt](../journey/listener.py) uses the current owner, onset, report and question. Its durable receipt says which operation was in flight. It quiets that report alone. The ordinary channel `halt` and the exact phrase **Zephyr stop** stay unchanged. An enrolled host must opt into the report interrupt. No speech recognition or microphone ran in this experiment.

## The Stop boundary

[Ordinary halt](../field/reportflow/halt.jsonl) stops speech and queued page work. In its 10 cases the approved report went on to complete both writes. Only two matched the stronger expectation because the last write was already released. Four Archives and eight Notes crossed a new release point after halt in eight jobs. This is a difference in scope, measurable even though the older API did its documented job.

[Bound report Stop](../field/reportflow/scoped.jsonl) matched all ten schedules and never issued a new delivery after acknowledgement. In two jobs an Archive already in flight reached the receiver later. In two others the already released Note reached disk later. The acknowledgement named the exact outstanding write each time. An issued effect does not become recallable by calling it cancelled.

## Which uncertainties can be settled?

[Recovery plan](../field/reportflow/SETTLE.md) · [16 targeted trials](../field/reportflow/settled.jsonl) · [Outcomes](../field/reportflow/settled.json)

After the 44-job comparison a targeted follow-up kept the four uncertain scenarios and four controls, repeated twice. All 16 matched, including eight full completions. A new owner can seal an older **unissued** handoff only from a positive, matching durable row and a fenced earlier epoch. This settled four cases. In two others the closed-file provider observed a replacement before writing and returned a typed refusal. Neither new rule grants another attempt. The two remaining opens had an independent Archive event and a rolled-back visible catalogue. The supervisor could see the earlier event. The worker could not verify the present requirement, left Archive uncertain and skipped Note. This was a projection reset in a cooperating fixture.

The [initial file checks](../field/reportflow/files-before.json) matched 5/13 exact outcomes. Three false confirmations included two identical prior lines and blank or whitespace-only references. Four malformed references changed bytes. The [revised provider](../field/reportflow/files-after.json) matched 13/13 with no unexpected edits. A single prior matching line proves presence. It cannot establish authorship. Advisory locks do not prevent a noncooperating writer or a later edit.

## Reproduce from the repository root

The saved comparison can be recounted with standard Python. Use normal assertion mode. The behavioral checks use Linux files and newly allocated temporary SQLite records in the lab folder.

```sh
python3 -B field/reportflow/verify.py field/reportflow | cmp - field/reportflow/summary.json
python3 -B field/reportflow/settle.py field/reportflow/settled.jsonl --check | cmp - field/reportflow/settled.json
python3 -B field/reportflow/files.py | cmp - field/reportflow/files-after.json
python3 -B field/reportflow/test_permit.py
python3 -B field/reportflow/test_stop.py
python3 -B field/reportflow/test_seal.py
python3 -B field/reconcile/check.py
python3 -B field/offline.py --only effects --only allowance
python3 -B field/offline.py --only listener --only channel
```

For a fresh rendered run use an unprivileged Linux environment, Python 3.12.14, Playwright 1.62.0 and a sandbox-capable `/usr/bin/chromium`. The harness refuses the weak, external sender, desktop and editor overrides. Use empty output paths. Race winners, browser events and job timings can vary.

```sh
mkdir fresh-flow
python3 -B field/reportflow/run.py fresh-flow/jobs.jsonl
python3 -B field/reportflow/score.py fresh-flow/jobs.jsonl > fresh-flow/jobs.json
for arm in cuts halt scoped; do
  python3 -B field/reportflow/edges.py "fresh-flow/$arm.jsonl" "$arm"
done
python3 -B field/reportflow/settle.py fresh-flow/settled.jsonl
python3 -B field/reportflow/settle.py fresh-flow/settled.jsonl --check
```

To reconstruct historical arms use the corresponding pinned source revision for each command. [Initial worker](https://github.com/bogusyogi/computer-use-lab/tree/15ab45034033170100123ab8cf9b5c728d2e5917) and [release candidate](https://github.com/bogusyogi/computer-use-lab/tree/7386a5651b1bd0c4b4b412b197e7a0dd6810f06d) each used `run.py` and `score.py` above. [Bound listener](https://github.com/bogusyogi/computer-use-lab/tree/bad934e1eb6bad21793a4273d0c0e07be6545ffe) adds all three `edges.py` arms. [Sealing and file validation](https://github.com/bogusyogi/computer-use-lab/tree/ec44d1161cb85893f5f41e7d0bdfd16638762e1b) changes which states remain open. The before-file check used the same `files.py` with the earlier `journey` sources. The 16 targeted reruns do not constitute a third full 44-job measurement.

This establishes a browser and cooperating-file contract on a single host. A process crash, a discarded visible projection and a restored host disk are different events. Repeating this claim for a production library, HTTP transport, general browser page, unsaved editor or VM requires its own receiver, release boundary and evidence.
