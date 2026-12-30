# When was that status true?

[Earlier callback reader](READER.md) · [Read-only panel](../journey/report_panel.mjs) · [Python observation source](../journey/report_feed.py) · [Plan](../field/panels/PLAN.md) · [Recount](../field/panels/results.json) · [Raw jobs](https://github.com/bogusyogi/computer-use-lab/tree/cde233358c5c185b1ea889c762b0a2b3f3bba4cf/field/panels/raw)

**An approval reply belongs in history. For current status, render an observation with a job, stream lifetime, observed sequence and time of the check.** The demonstration supplies the first three plus timing durations. It does not include a trusted wall-clock timestamp. A request callback alone can discard an older read when another read has started. It has no way to learn about an unseen change.

## What changed while the request was outstanding

The existing [report workflow](REPORT-FLOW.md) ran 12 separate jobs with fresh worker processes, sandboxed offline Chromium 156, a cooperating receiver and a temporary file plus sibling. Two actual Node 24 clients read over anonymous pipes. A separate Python process opens the SQLite record, samples the current report view and checks shape and semantics. It terminates and is replaced once per job. One client receives each observation notice before a delayed answer. The other misses every notice. No client has a command to mutate the job. No remote transport or real account ran.

Of **172 observation pairs**, 81 stayed stable, 66 changed before the release check, 24 invalidated an in-flight read through a transport rebind or host replacement and one changed after the last check. In **51 of 66** early changes the conversation generation and Stop count remained unchanged. The receiver already recorded an Archive before the job showed verified Archive in 29 samples. These samples include the unresolved scenario.

| Client and acceptance rule | Delayed answers displayed / 172 | Stale at release / 66 | Wrong at display, including late change | Stale complete messages | Fresh follow-up correct / 172 |
|---|---:|---:|---:|---:|---:|
| Notices delivered, handle only | 148 | 66 | 67 | 2 | 172 |
| Notices delivered, sequence floor | 82 | 0 | 1 | 1 | 172 |
| Notices delivered, direct recheck | 82 | 0 | 1 | 1 | 172 |
| Notices missed, handle only | 148 | 66 | 67 | 2 | 172 |
| Notices missed, sequence floor | 148 | 66 | 67 | 2 | 172 |
| Notices missed, direct recheck | 82 | 0 | 1 | 1 | 172 |

All policies retained the 81 stable answers and suppressed both rebind types. Each new request is issued on the current binding and the harness supplies the next read separately. The totals compare matched views of one execution per case. They do not count 1,032 independent jobs. The 712 underlying checked host reads served all arms, with a median 2.99 ms, p95 9.15 ms and maximum 35.93 ms in the reader process. Validation and local database opening are included. Browser and client round trips are outside that duration.

## What an observation cannot promise

1. In [the ordinary case](../field/panels/raw/ordinary.json) both effects were present. The lab removed the local Archive proof, left the browser and note intact, and then restored the proof. The delayed “complete” had lost its justification. A notice or direct check caught it. A later intervention repeated the loss immediately **after** the release read. All policies displayed the prior completion once. A new read correctly showed that reconciliation was needed.
2. The service recorded six verified full jobs, four disclosed Archive-only jobs and two with neither effect. All 12 matched the old independent effect contract, including three worker exits. No duplicate or false service completion occurred. [The restored view](../field/panels/raw/restore.json) still left one job uncertain. A stale panel claim and a false action receipt are distinct.
3. A sequence identifies adjacent distinct projections **seen by this observer**. A change and reversal wholly between reads is invisible. Unrelated job activity does not advance the report. Restart replaces the observation origin. Keep the older [report-view/1](../journey/report-view.schema.json) nested unchanged. A displayed stamp does not grant an action.
4. A practical client should label the point of observation, clear a stale panel on reconnect or known change and request a bounded refresh. A lost subscription needs an explicit direct read or a qualified validity bound. The demonstration measures the read boundary. It does not assess what a person heard, how a real desktop was redrawn or whether access was authenticated.

## Reproduce

Recorded receipts require Python with assertions. The [row writer](../field/panels/jobs.py) stores the host lifetime as its local ordinal, then sequence, generation, Stop, phase, two effect outcomes, recommendation, permissions and a digest of the complete redacted view. Each client has handle, notification and direct-check results in that order. A null display means suppressed. The [recount](../field/panels/check.py) also grades independent receiver history, file state and sibling preservation.

```sh
set -eu
d=field/panels
python3 -B "$d/check.py" "$d/raw" | cmp - "$d/results.json"
python3 -B "$d/test_feed.py"
node --permission --allow-fs-read=./field/panels/contract.mjs \
  --allow-fs-read=./journey/report_reader.mjs --allow-fs-read=./journey/report_panel.mjs \
  field/panels/contract.mjs < field/allowance/views.json
```

Six Python cases and one Node contract program passed, including two reads of identical state around an observed change, crossed job IDs, disconnected clients, inconsistent repeated sequence, consumed and missing callbacks, duplicate delivery and an invalid view. The [producer](../field/panels/read_host.py) requires Python jsonschema. A fresh joined run additionally needs Linux, Playwright 1.62, sandboxed Chromium, Node 24 and the default local lab adapters.

```sh
out=$(mktemp -d)
python3 -B field/panels/jobs.py "$out/raw"
python3 -B field/panels/check.py "$out/raw" > "$out/observed.json"
```

## Account lifetime and response deadline

[Paired client receipts](../field/panels/scope.jsonl) use the stored pending, verified and final frames. Run `node field/panels/scope_test.mjs > fresh-scope.jsonl` from the root. Each frame had two eligible responses and seven holds. Both readers retained 6/6 eligible displays and suppressed all three superseded observations. The original reader has no account or clock input and accepted the other 18 ineligible displays. The [wrapper](../field/panels/scope.mjs) held all 21. The six additional conditions per frame were arrival at or beyond the deadline, clock regression, mismatched response account, mismatched verification account and leaving then returning to the original account.

The host must supply trusted account context on both reads and explicitly rebind on every transition. The 100 ms deadline is a test boundary only. Request duration cannot establish the age of a cached picture or detect changes after the last read. Keep the observation sequence visible. These are simulated callback decisions using three frames from one job. No account or live browser was opened.
