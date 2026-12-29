# What must stay the same while a model thinks?

**Bind only the facts a route depends on.** An unchanged window cannot prove an unchanged tab. Conversely a foreground change need not invalidate an independently addressed file operation. Do not route an action to a different app or grant if the requested route fails.

## What the saved trials show

[Recount and source hashes](../field/identity/observed.json). These 866 records are existing data from different fixtures. Do not combine their success rates.

- **210 TextEdit records.** The late-switch window arm saved the wrong document in 10/10 trials on each Mac. On Intel, checking the document before pressing Save and holding the menu item before pressing also hit the wrong document in 10/10 late switches each. On each machine, one in ten randomized window switches hit the wrong document. The M6 set omits the quiet baseline and two Intel-only methods.
- Split the earlier 60 Intel and 40 M6 file successes. The [replacement route](../tabs/main.swift) supplied the desired text itself and succeeded 30/30 on Intel and 20/20 on M6. A coordinated read asking the app for the file produced the expected saved draft in another 30/30 and 20/20. Those arms address different jobs. The output check concerned both files. It was not a test of all unsaved edits or all editors.
- **112 foreground records.** The Windows as-is arm lost focus 20/20 with a median 712 ms away. Returning focus still interrupted 20/20, median 11.5 ms away. With an intentional user switch, both arms lost focus in 10/20. On the Mac, the two ordinary arms each recorded no movement in eight trials. These are observations, not a guarantee between samples. The two separate saved Chromium observations have three positive focus samples each, although one also recorded a blur.
- **504 narrow-target records.** The scrolling cases opened the intended row 40/40 on Mac and did nothing 100/100 on Windows. In the shifted cases Mac held 32/32 and Windows opened the intended row 80/80. The action log was checked on each. An ordinal or automation element alone cannot encode row meaning. A hold is different from success.
- **40 renderer exposure records.** The Mac fixture found the target 0/10 without the switch and 10/10 with it. Windows found it 10/10 either way. Neither recorded a pointer or foreground move. This says nothing about renderer settings in untested applications.

## Offline routing challenge

[Predeclared eligibility](../field/identity/events.json) at a81ebd7. [Counts, timing slices and omitted-field controls](../field/identity/results.json). Each of 27 events was applied alone before and after a last look. Ordered pairs of distinct nonquiet events occupied three cuts around that look. The 2,004 histories were tested for three grant types and three callback conditions. The 18,036 combinations have a deliberately high fault rate. No actual permission or device was changed.

| Wrong admissions / valid opportunities lost | Foreground | Addressed accessibility | Document provider |
|---|---:|---:|---:|
| PID and window only | 5,088 / 0 | 4,566 / 0 | 3,852 / 216 |
| Poll identity and visible state | 3,936 / 0 | 3,540 / 126 | 2,892 / 408 |
| Invalidate on event or gap | 1,840 / 22 | 1,666 / 370 | 1,356 / 990 |
| Require every field at last look | 1,863 / 18 | 1,683 / 360 | 1,368 / 975 |
| Route-specific last look | 2,001 / 0 | 2,091 / 0 | 1,836 / 0 |
| Route-specific plus conditional use | 0 / 0 | 0 / 0 | 0 / 0 |

Each column has 6,012 combinations. Only 36, 558 and 1,488 respectively are valid. The explicit stop was available to every arm. Complete callbacks invalidate even unrelated changes in the event-only arm. The silent callback arm misses changes. Changes after the last read defeat even a perfect preflight. The last row assumes an operation capable of testing the current predicates at the exact point of use. It is a contract check, not evidence that any OS provides that transaction.

[Indistinguishable observations](../field/identity/witness.json). Grouping the 2,004 histories by identical observations and explicit stop state, a zero-error deterministic rule using all fields at the last look could retain at most 2/12 eligible foreground, 50/186 addressed and 149/496 document cases. Every other eligible case shared its observation with an invalid case. Those are optimistic finite-set limits. In particular a two-event cap can make certain observations artificially unique. Two additional controls vary only the PID or only the tab ID. The original matrix did not exercise those fields independently.

## Provider contract for row 54

1. Carry a user session, account, question, controller generation, allowed operation, stable document and record IDs, revision, permission state, route qualification and modal status. Reject missing or expired evidence.
2. For a window-bound route add process ID and birth, window ID and birth, tab or document surface and birth. Do not use title, path, URL, order or geometry as identity.
3. For foreground input also require uninterrupted control, including user input, focus and tab changes that later reverse. A final foreground sample cannot establish continuous ownership. Lost events invalidate history unless a fresh authoritative generation establishes continuity.
4. An addressed route can ignore foreground only after proving background behavior and current target identity. A durable declared operation can ignore UI recreation only when it still proves the same logical effect and draft compatibility.
5. After a stop, do not initiate another operation. Preserve possible prior effects separately. If evidence is missing, reacquire only the missing scope. For effects requiring atomicity, hold or hand over when the provider cannot conditionally accept the pinned operation. More screenshots cannot establish a hidden application mapping.

**Still open.** A live OS event adapter, event loss and reconnect on each OS, and a real provider with enforceable conditional acceptance. No user device was operated. This advances the design and does not close native qualification.

```sh
python3 -B field/identity/recount.py
python3 -B field/identity/study.py
python3 -B field/identity/witness.py
```
