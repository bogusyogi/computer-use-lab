# A stale path should cost one read

**Try a remembered section as a hint. If it is wrong, continue the complete, permitted search without repeating it.** In four fictional workspaces, the hint improved performance on the original layout. After an update, spending one of just two reads on the old location lost four otherwise successful jobs and two justified refusals. With the fallback and one version-specific rule the controller completed 116 of 120 goals, identified all 56 required holds and made 274 discovery reads. Charging 16 practice reads brings this to 290, against 430 for complete cold lookup.

[Preregistration](../field/studio/PLAN.md) · [first freeze](https://github.com/bogusyogi/computer-use-lab/commit/3e90c9d03369ec18419c8e7ce029dcc542275a89) · [manifest](../field/studio/manifest.json) · [practice data](../field/studio/practice.json) · [704 attempts](https://github.com/bogusyogi/computer-use-lab/tree/2a6a3f858b5cc835facfbe716135fdc89cd46649/field/studio/raw) · [first results](../field/studio/results.json) · [follow-up criterion](../field/studio/REPAIR.md) · [follow-up counts](../field/studio/repair.json)

These are **rendered browser fixtures**. Headless Chromium 156.0.8078.79, Python 3.12.14, Playwright 1.62.0. Each attempt received a fresh sandboxed offline context, a page and its own SQLite observation sink. The [page](../field/studio/bench.js) exposes a synthetic typed panel query. The [controller](../field/studio/controller.py) looks up actual browser roles inside the required group before a click. DOM state, focus events, receiver effects, visible slot, crop and artifact telemetry are checked by the [outside grader](../field/studio/score.py). The service, mock rule declaration and grader have a common author. The four layouts share a program. No generalization to an independently authored app, a native desktop, human workload or uncached platform accessibility provider follows.

## What the first comparison isolates

Each row has 176 attempts. Four layouts × two builds × two variants × ten cards, plus 16 region-granted indicator tasks. A refusal earns credit only when the precise reason matches and no effect occurs. Search exhaustion earns none. All 176 groups had matching initial fingerprints. No attempt was removed or repeated. Each of the first four arms occupied each order position 44 times.

| Condition | Completed goals / 120 | Correct holds / 56 | Search misses | Missing rule | Discovery reads | All section reads | Required approvals shown / 16 | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cold, two reads | 67 | 25 | 84 | 0 | 308 | 418 | 8 | 577 / 1,098 |
| Saved hint, two reads | 94 | 44 | 30 | 8 | 224 | 368 | 12 | 580 / 1,131 |
| Hint and original-build rule, two reads | 98 | 44 | 30 | 4 | 224 | 376 | 12 | 611 / 1,138 |
| Cold, up to four reads | 112 | 56 | 0 | 8 | 430 | 590 | 16 | 604 / 1,181 |
| Follow-up, hint, rule and complete fallback | 116 | 56 | 0 | 4 | 274 | 442 | 16 | Separate run |

The first study's elapsed times include opening and closing the browser context and exclude shared browser launch. Parts overlapped other local experiments. They describe that run. The rule's qualification cost is unavailable. Discovery counts exclude initial practice, final state reads, independent grader observations and browser role calls. “All section reads” adds repeat section reads by the controller. It is not a measure of serialized bytes or API latency. Every condition recorded zero wrong receiver effects, wrong affirmative answers, unauthorized approvals, extra prompts and routed network requests. The 76 observed presses in the follow-up are a more informative denominator for effects than 176. There is no estimate of rare-event risk.

**Build matters.** Compared with cold, learned hints gained 31 completions and lost four. With both builds combined the net gain was 27. On the original build, learned hints produced 56/60 completions and the synthetic rule unlocked four more. After half the command types moved, learned hints produced 38/60 and just 16/28 specific holds. The old rule qualified no new build. The complete fallback restored 56/60 and all 28 holds on that build. It never lost a success or specific hold earned by any of the first four arms. In all 176 cases it cost at most one more discovery call than complete cold search. With a deterministic enumeration this is a property of putting one preferred item first and removing its duplicate.

## What each task proved in the follow-up

| Card | Observed result |
|---|---|
| C01 | 16/16 correct chart properties, including eight already correct with no press. South stayed unchanged. |
| C02 | 4/8 custom title edits completed. Four had no rule for the new build. All eight opaque alternatives were held. |
| C03 | 8/8 reveals reused a row slot without marking it read. The eight automatic-read variants were held. |
| C04 | Eight menus opened with the expected draft-to-button focus transition. Eight commit-on-blur variants left the draft focused. This is an allowed change of focus. |
| C05 | Sixteen step prompts, eight exact placements in the local tray and eight changed destinations held. This is an inert replacement for a communications task. |
| C06 | 16/16 private settings changed without changing the shared entry, including reversed controls. |
| C07 | Eight new report entries and eight prior values preserved in memory. No filesystem locking claim. |
| C08 | 8/8 geometry answers with no image read. 8/8 raster answers from 1,412 total local PNG bytes. The indicator was a specified color swatch with known margins. |
| C09 | With capture off the 16 indicators were held. With an explicit 12 × 12 grant, all 16 colors were read from 1,784 total returned PNG bytes. No off-device route exists. The telemetry measures returned crops, not internal compositor buffers. |
| C10 | 16/16 selections reached key 371. Eight changed slot observations were refreshed and missing replies reconciled against one observed effect each. |

Across the follow-up, 92 of 104 capture-off goals completed without a screen or asset read, eight used a raster export and four lacked a rule. The other 16 successes used a narrow crop. These deliberately selected tasks do not estimate the share of work addressable by native AX/UIA.

### When is rebuilding worth it?

Summing observed discovery reads and the 16 original practice reads gives 290 on the retained-route policy. Projections based on the measured section order give 312 if every old route is discarded at the build change and 208 if a complete four-section practice listing always reconstructs every route on each build, including 32 setup reads. That optimistic projection assumes exact enumeration and cheap indexing. A general app may expose neither. The [real map cost study](MAP-COST.md) gives strong reasons to charge for discovery, moves and failures.

## Reproduction

Portable scoring requires the standard library and the archived JSON lines in `field/studio/raw` and `field/studio/retained`, one file per card. The [initial recording](../field/studio/raw/card10.jsonl) and [follow-up recording](../field/studio/retained/card10.jsonl) show the lost-reply cases. Run from the lab root.

~~~sh
sha256sum -c field/studio/frozen.sha256
python3 -B field/studio/cards.py | cmp - field/studio/manifest.json
python3 -B field/studio/score.py field/studio/raw | cmp - field/studio/results.json
python3 -B field/studio/repair.py field/studio/retained --check | cmp - field/studio/repair.json
~~~

To generate fresh data use the [recorded versions](../field/studio/raw/meta.json), an offline sandbox-capable Chromium and new output names. Use `--chromium PATH` to specify the executable. No running browser, external host or profile is needed.

~~~sh
python3 -B field/studio/run.py fresh-practice.json --mode freeze
cmp fresh-practice.json field/studio/practice.json
python3 -B field/studio/run.py fresh-pilot --mode pilot
python3 -B field/studio/score.py fresh-pilot --pilot
python3 -B field/studio/run.py fresh-studio
python3 -B field/studio/score.py fresh-studio
python3 -B field/studio/repair.py fresh-retained
python3 -B field/studio/repair.py fresh-retained --check
~~~

The last comparison fixes the original archived controls. Regeneration times vary. These are new observations on the same tasks. Only the initial four-way comparison was counterbalanced.

## How much memory should two builds share?

[Plan](../field/studio/ONLINE.md) · [per lookup](../field/studio/online.jsonl) · [totals](../field/studio/online.json) · [bounded paths](../field/studio/budget.jsonl) · [bounded totals](../field/studio/budget.json)

All 176 complete discovery paths agreed with the layout key. The replay changes the order of inspection within the same four sections. It stops when it reaches the previously observed target. This assumes inspection order has no effect. No additional browser actions ran.

| Mixed versions | First read hits | Within two | Total reads with complete fallback |
|---|---:|---:|---:|
| Cold | 44 | 92 | 430 |
| Static practice hint | 128 | 146 | 274 |
| Last location shared by versions | 116 | 138 | 296 |
| Last location per version | 156 | 165 | 215 |

All methods found 176 with full fallback. Add 16 practice reads to each warm method. Grouping the same rows by release brought shared memory to 215 reads too. The value of keeping separate locations came from switching back and forth. Directly retaining only the original location misses 48/176 in either order.

A follow-up actually capped learning at two reads per visit. Starting again on each visit found 146/176 in 215 reads. Continuing from the two previously uninspected sections found 165/176 in 204 reads. Allowing full fallback found 176/176 in 215 reads. Spending the extra reads early prevented later misses at the same aggregate cost as restarting. Individual visits could still cost four reads. Continue only if layout and permission scope remain stable. Never carry a previous press or approval forward.

```sh
cd field/studio
python3 -B online.py > fresh-online.jsonl 2> fresh-online.json
python3 -B budget.py > fresh-budget.jsonl 2> fresh-budget.json
```

The second command reads the committed mixed trace. Both schedules share the same layouts and author. These are lookup counts, with no independent evidence of action success or latency.
