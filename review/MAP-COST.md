# Pay for the map before declaring it faster

**Build a small installed-app index where repeated queries justify it. Keep verified paths as optional hints.** A catalogue entry cannot guarantee a launch, permission, control or safe background route. A general full-tree cache failed to pay for itself in the median ten-use case on either platform. Nothing here authorizes discovery by pressing an unknown control.

[Prior study](Map.md) · [replay plan at 24e1bd3](../field/maps/PLAN.md) · [72 input hashes, ratios and outcomes](../field/maps/results.json) · [checks](../field/maps/verification.json)

## The cost that changes the answer

Each figure compares against ten live lookups on the same app, task and condition. Times below one are faster. For the first two columns charge the measured setup once plus all ten request times. The remaining columns splice observed lookups under an optimistic zero additional cost for learning during a requested task. Take the median over tasks that completed all ten on both sides. The columns should not be read as medians of individual action times.

| Platform, condition | Full map | Recipe | Learn after first success | Learn only an explored opener |
|---|---:|---:|---:|---:|
| Windows open, 11/11 comparable | 1.130 | 0.964 | 0.880 | 0.880 |
| Windows restart, 11/11 | 1.230 | 1.033 | 0.938 | 0.938 |
| Windows stale, 11/11 | 1.377 | 1.171 | 1.014 | 1.000 |
| Windows Calculator shifted, 3/3 | 1.660 | 1.217 | 1.107 | 1.000 |
| Mac open, 7/10 | 8.601 | 1.472 | 1.020 | 1.000 |
| Mac restart, 7/10 | 3.652 | 0.711 | 0.661 | 1.000 |
| Mac stale, 7/10 | 4.045 | 1.106 | 1.000 | 1.000 |

The uncharged restart ratio from the original method was 0.411 for the Mac map. Only one of seven comparable Mac tasks repaid map construction in ten uses by that method. The recipe repaid in five. Windows map repayment was five of eleven both open and restart. The original thresholds remain unchanged.

The new policies use the first live row and nine existing recipe rows when qualified. No subsequent outcome chooses the policy. On Windows the opener rule retained six of 11 task types. On Mac it retained **none** because the one explored opener led to a failed export. On a separate transfer, qualifying on the first open request and selecting all ten restart rows gives 0.928 on Windows for opener hints and 0.641 on Mac for retaining any successful path. Replaying stale paths yields 1.000 and 1.001 respectively. Every projected outcome matched the corresponding live result, including failures. Route labels and measured costs come from the original studies. A path learned for free from an ordinary request is unverified in a real app.

**Sensitivity.** Omitting each application family in turn put the Windows open map ratio between 0.452 and 1.839. The corresponding opener-only projection spans 0.333 to 1.000. The Mac restart map ranges from 3.380 to 3.958. Its recipe ranges from 0.707 to 0.821. These are leave-one-family-out summaries on a small set, without a confidence claim. On Windows open, live moved the pointer 29 times and both the map and the opener projection 30 times. A faster median cannot override the movement rule.

## Failed tasks are still in the safety denominator

There are 1,800 Windows and 1,500 Mac action rows. Windows has eleven tasks × three conditions and three additional Calculator shifts, each with five arms and ten repetitions. The unchecked control's 110 wrong of 360 is correct. The Mac unchecked control also has 110 wrong, out of 300, with 40 additional no-effects. These totals are independent.

On Mac each of the four name-checking arms recorded 70 finished, 20 no effect and 10 wrong **in each condition**. None of the three failures is repaired by a timing ratio.

- Both Script Editor tasks had zero finished trials. Earlier setup receipts for Replace were “done” three times. For Empty they were “unchanged” three times. The explanation that both recipes worked during learning is unsupported. Separate foreground qualification remains open.
- Across 150 Mac Electron export attempts including the control, the logged effects included 300 each of Open, Archive and Delete plus 100 Help. Every attempt reported “done” at dispatch and “wrong” at the receiver. These were synthetic effects in a test window. The three setup verification strings separately show unexpected effects. The available timed rows cannot attribute every extra action to a particular phase of map construction.
- These are archived measurements before the [discovery change](CONTINUE.md). There is no new native result here. Do not claim that the change fixed those three tasks.

## Catalogue lookup and control access are different experiments

Each platform used **seven distinct requests**, repeated ten times for each naming path. Cached names and on-demand names had identical outcomes. The catalogue took about 985 ms to build on Windows and 11,449 ms on Mac. Dividing setup by the median per-query saving and rounding up gives approximately five Windows or two Mac naming requests to repay it, ignoring updates and invalidation.

| Per naming arm | Correct name or expected none / 70 | Commands actually checked | Found control | Foreground moved during checks |
|---|---:|---:|---:|---:|
| Windows | 50 | 40 | 40 | 40 |
| Mac | 30 | 30 | 10 | 30 |

Both [Windows](../mapstudy/win.py) and [Mac](../mapstudy/mac.swift) filter launches using the expected answer. The runner knew which proposed app was correct. Windows also credited ten correctly unserved requests. The 40/40 conditional lookup therefore cannot predict the accuracy or disruption of launching the top name. Windows had one program/launcher mismatch and one wrong video-app guess repeated ten times each. Mac refused 40. The 30 and 40 foreground changes concern the launch-and-check interval. They are separate from the open-application action counts above.

**Design decision.** Cache installed-app declarations, stable app family, version and last verification, scoped to the user. Do not store desktop content or approval in the catalogue. Refresh changes using permitted OS lifecycle notifications or a bounded metadata poll. Keep “installed”, “running”, “addressable”, “verified on this version” and “may act without taking focus” distinct. Learn a named path from an authorized successful task. Resolve and verify the current object on use. Invalidate after drift. Return ambiguity to the caller. A future native test must withhold the answer key from selection, protect foreground ownership, log all setup effects and report first-use and amortized costs separately.

~~~sh
python3 -B field/maps/study.py | cmp - field/maps/results.json
python3 -B field/maps/verify.py | cmp - field/maps/verification.json
~~~

Both scripts read archived data only. No application was launched, indexed or controlled.
