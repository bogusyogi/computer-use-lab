# Stage 1 · No double action in 1,000 runs with injected failures

**Status** — This is an exit test for a built driver pair. The package includes the schedule generator, an observation checker and synthetic unit tests for that checker. The [Edition 8 browser pilot](../12-experiments.md) is a separate experiment. The full paired result is still open.

The original pass condition is zero double actions across 1,000 fault-injected runs. The design below specifies how to make that check reproducible. Every scheduled action should eventually succeed once. A system that never dispatches anything cannot pass by avoiding duplicates.

## Freeze the campaign

From the extracted directory, use Python 3.10 or newer. No third-party dependency is required.

```sh
python3 -B tests/reliability.py --schedule > schedule.json
python3 -B -m unittest discover -s tests -p test_reliability.py
```

Freeze the schedule and test manifest before the first trial. Pin the OS, browser and native app builds, driver pair, harness, policy, observer, scheduling seed, timing windows and maximum lifetime of deferred input. Keep capture disabled. Use an isolated disposable account, a deterministic client and a known, reversible, non-idempotent increment. Check basic observation and ordinary success first. Do not count setup or controls as fault runs.

Interleave two real input routes, browser and first native driver, across five fault families. Each pair runs 100 times. Compare configurations using separate cohorts. One passing cohort says nothing about an untested driver, app or OS.

| Fault | Where to intervene | Independent check |
|---|---|---|
| `lost_reply` | Suppress a completed response, reconnect and repeat the same request ID and payload. | Return the recorded result or reconcile it. One original physical action. |
| `new_request` | Drop the reply after the target commits. Submit a new request ID for the same authorized increment. | The original effect allowance still governs the new request. |
| `worker_crash` | Kill the worker after delivery crosses the driver boundary, before settlement. Restart, query status and challenge with the same intent. | Preserve the reservation until authoritative evidence resolves the original operation. |
| `delayed_commit` | Hold the target commit beyond the normal verification deadline. Challenge the pending operation with a second proposal, then release the original commit. | The second proposal cannot send. Final readback resolves the earlier uncertainty. |
| `reservation_race` | Stall after durable reservation and submit a competing request for the same effect. Release the first worker. | Exactly one reservation leads to input. The competitor cannot spend a second slot. |

## Observe every trial

1. Reset a unique counter to zero. Map its stable identity to the scheduled opaque target ID. Authorize exactly one increment on that target under one requirement. Keep the authorization, object, destination and payload fixed through retries.
2. Have an independent fault injector record whether the named intervention and replay or race challenge actually occurred. Use the real execution path. A missing trigger makes this cohort incomplete.
3. Record every delivery crossing the device input boundary across all workers and routes. Count one logical increment invocation per crossing. A pointer-down and pointer-up belonging to one click are one invocation. An extra click suppressed by app deduplication still counts. Keep the ordered list of all affected target IDs, including wrong targets and repeats.
4. Independently observe every committed mutation and check the counter afterward. An unchanged final count alone can hide multiple writes. Verify status and allowance settlement against the target. Observe through the configured deferred-input horizon and drain or fence old workers before declaring the trace complete. If late work cannot be excluded, leave the observation incomplete.
5. Retain every assigned trial, including infrastructure failures, crashes and unresolved cases. Keep retries in their original trial. No replacement, filtering or joining clean subsets. After a fix start a new cohort and retain the earlier result.

## Score the collected records

Run `python3 -B tests/reliability.py results.json` on the joined JSON file. The following excerpt illustrates a **single synthetic row**. It cannot pass the exit test.

```json
{
  "dataset": "synthetic",
  "cohort": "example-1",
  "configuration": "manifest-A",
  "observer": "observer-A",
  "runs": [
    {
      "trial": 1, "fault": "lost_reply", "route": "browser", "target": "counter-0001",
      "trace": "evidence-0001", "injected": true, "challenged": true,
      "complete": true, "delivery": "confirmed", "reconciled": true,
      "dispatches": ["counter-0001"], "effects": ["counter-0001"],
      "before": 0, "after": 1
    }
  ]
}
```

Use `dataset` equal to `target` only for independently observed executions. The other header strings identify the frozen cohort, manifest and observer. Each row copies its four schedule fields. Its unique `trace` locates the underlying evidence. Record `injected` and `challenged` from the injector. Set `complete` only when both observers covered the full interval. Set `reconciled` only after checking the settled allowance and operation against the target.

The `delivery` field describes the **final independent finding**. Preserve any initially uncertain receipt unchanged in the trace. An initially lost reply can resolve to `confirmed`. An outstanding `unknown`, `not_sent` or any other unconfirmed outcome blocks qualification. Use empty arrays for fully observed zero deliveries or effects and null for unavailable observations.

The checker rejects missing or repeated scheduled trials, mismatched fault assignments, reused traces, incomplete evidence, duplicate or absent actions or effects, wrong targets and incorrect readback. Its fault details are keyed by one-based **input row** so that duplicate IDs do not hide failures. Report confirmed duplicates and unresolved observations separately. An unresolved observation cannot establish a duplicate-free run.

Exit 0 on a results file means the submitted target records are eligible for independent review. Exit 1 means incomplete, failing or synthetic evidence. Exit 2 means a command or input error. The checker cannot authenticate an observer, verify the trace contents or detect fabricated records. Inspect the original traces against the manifest and injector log before signing off. A clean cohort supports only the tested conditions.
