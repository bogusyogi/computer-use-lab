# Experiments that changed the design

Edition 7 asked the device to find a control, act and verify. Those checks can all succeed on the wrong document. They can also miss a second effect, combine evidence from different moments or rely on a precise but false value. This chapter tests the assumptions that connect one check to the next.

**The new question is whether two possible situations still look the same to the controller but need different decisions.** If so, name the least expensive permitted way to distinguish them. If no observation can help, change the execution conditions or return control. This approach works with the planner disconnected.

| What the agent knows | What it still needs | Intervention tested |
|---|---|---|
| It has the Save button | Which document will receive the write? | Change how the documents share windows |
| It sees a chart | Which exact value does a bar encode? | Elicit a live value using bounded navigation |
| It sees most of a surface | Do the pieces belong to a single picture? | Compare full regions with partial reads under motion |
| The field looks harmless | Which other changes could focus trigger? | Enforce a restricted set of effects and supply one dependency |
| A counter is still zero | Could earlier input change it later? | Stop the old writer, drain the target and reconcile |

**How to read the counts.** These are controlled challenges in Chromium 156 and a native Linux editor. Each study has its own unit of analysis and deliberate injection schedule. Cases share layouts, schedules and code. Combining them into one success rate or confidence interval would be misleading. No model took part. The tests isolate what information and control a harness can actually provide.

## Save

**The cheapest successful intervention was a second window.** We edited two actual Mousepad buffers through Linux AT-SPI without reading the screen. Of 30 calls that returned true, 12 wrote the sibling document. Six more attempts stopped before input because a selection check detected an earlier switch. A deliberate switch in the gap after the check beat it every time.

We then ran 18 paired trials in a private window manager. Switch away after the last check and invoke the original toolbar's Save.

| Layout | Intended file saved | Other draft saved | Keyboard focus on the other window after the reply |
|---|---:|---:|---|
| Two tabs | 0 / 6 | 6 / 6 | One window |
| Two windows, same process | 6 / 6 | 0 / 6 | 6 / 6 |
| Separate processes | 6 / 6 | 0 / 6 | 6 / 6 |

A unique reference can identify the control while leaving its subject ambiguous. Prefer a write bound to the document itself. A qualified, single-document window is a candidate when the provider binds Save to that window and can exclude competing subjects for the duration. The results do not certify arbitrary windows. Both files need independent inspection. In the original run, terminating the 36 test processes also left **42 recovery copies** inside their disposable homes. Include recovery directories in cleanup and disclosure accounting.

[Method](lab/native/README.md) · [36 trials](lab/native/results.json) · [18 layout trials](lab/native/isolation-results.json)

## Charts

**One more action can reveal more than another picture.** Two values for day four, 13,309 and 13,350, produced the same initial accessibility observation and the same screenshot. Both bars are 133 pixels high. Four authorized arrow presses exposed the precise amounts through a live region. Home restored the cursor.

A bounded reader recovered all ten truthful values. It held 60 cases and returned ten wrong answers when the provider associated the previous value with the correct day. An unrestricted reader returned 50 correct amounts, but triggered 30 simulated commitments. A successful cursor reset left those effects intact.

We then tested the claim with just two returned pixels at the predicted bar edge. That rejected all ten wrong heights. All ten incorrect values within the correct bucket survived. The check establishes consistency with a quantized bar at the sampled edge. It cannot supply the missing two digits. Even an entire screenshot leaves those digits unresolved here.

**Change the route.** Permit a bounded interaction only with approved navigation, a suitable effect guarantee and a verified reset strategy. Phrase unverified answers as what the chart reports. Before using an exact amount for a consequential action, check an independent source at that precision. The extra crop needs separate permission.

[Method](lab/active/README.md) · [80 chart cases](lab/active/results.json) · [30 edge checks](lab/active/edges.json)


## Pixels

**An apparent win disappeared on the next pattern.** On 112 static canvases, five jittered lines returned 80 correct answers, held 16 ties, missed 16 strict majorities and gave no wrong answers. We froze the method and chose a new stripe family. It failed 10 of 16 renders. A single crop of the named square matched every strict majority and held the ties in both sets.

A stronger strategy counted disjoint strips until one color occupied more than half the entire target. On static images this saved 21.3% of returned pixels versus target crops, yet cost 229 calls instead of 112 and 56,724 PNG bytes instead of 51,919. One target crop per case returned 94.1% fewer pixels than the viewport baseline. Neither measurement establishes how much the browser acquired internally.

Then we moved a 40% minority stripe during the read. A first strip counted the entire minority. A later strip counted another 20% after it moved. The combined answer was wrong on **8 of 8** synchronized changes. Every whole frame had the same 60% winner. No monitored DOM mutation occurred.

**Change the proof.** Combine disjoint pieces only if the provider can supply one immutable frame and transform. Otherwise take one permitted, coherent region or leave the fact unresolved. Keep sampled estimates for directing attention. For visual effects, the result must still be fresh at dispatch.

[Method](lab/perception/README.md) · [Initial set](lab/perception/results.json) · [Stripe challenge](lab/perception/stripes.json) · [Motion challenge](lab/perception/motion.json)

## Effects

**Looking harder could not solve the focus test.** Within each of four layouts, eight versions of a field had the same normalized accessibility projection, HTML and screenshot. Three allowed focusing without a write. Five caused a loopback POST, a local storage change or both. Every unguarded editor reported Ready. Any deterministic rule that acts on one member of such a group using only these observations acts on the other seven too.

| Intervention | Clean / 32 | Extra writes | Failed | Held |
|---|---:|---:|---:|---:|
| Bare focus | 12 | 20 | 0 | 0 |
| Inspect a rehearsal early, then decide | 12 | 8 | 0 | 12 |
| Inspect it later, then decide | 12 | 4 | 0 | 16 |
| Block connections | 20 | 8 | 4 | 0 |
| Block connections and origin storage | 24 | 0 | 8 | 0 |
| Supply only the required dictionary read from a snapshot | 28 | 0 | 4 | 0 |

“Extra writes” counts cases with any of the two forbidden effects. Preview decisions use recorded rehearsal and unguarded traces. Four other strategies ran directly in Chromium. The late preview caught the delayed callback, then missed the deliberately different live behavior. A pilot permitting a live dictionary read still failed on the opaque origin. Supplying the same public value locally recovered four tasks. The remaining four depended on storage.

The Standard classifier expects a trusted assessment of bounded change. Supplying that assertion optimistically can be costly. With the assertion withheld, the reference gate handed over. A rehearsal can reveal a hazard. A quiet rehearsal cannot warrant a later execution. When the task forbids side effects, require effective enforcement across the relevant channels before dispatch. The two monitored channels here are a deliberately small example.

[Method](lab/twins/README.md) · [Failed pilot](lab/twins/pilot.json) · [Main run](lab/twins/results.json)

## Retries

**A visible zero is compatible with two incompatible recovery decisions.** In 500 browser challenges a durable reservation keyed to the authorized effect produced one increment every time. Using just request identity doubled 400 of 500 under the same forced retries.

A harder experiment killed the worker on either side of the click. In both histories the journal showed a reservation and the visible count was zero. Each policy saw 20 cases of each history.

| Recovery | Killed before input | Killed after input, change queued |
|---|---|---|
| Replay | 20 correct | 20 duplicates |
| Hold indefinitely | 20 missing | 20 correct |
| Fence, drain and reconcile | 20 correct | 20 correct |

The fixture can close its mutation queue. Real software often cannot. Require proof that an old request cannot arrive later before releasing a reservation on absence. Otherwise preserve uncertainty across retries, planners and handoffs. A status read can resolve a task without proving that a second change is impossible.

[Method](lab/delivery/README.md) · [Trace including setup and all 1,120 trials](lab/delivery/results.json)

The [1,000-run exit test](tests/Reliability.md) is still open. It requires the target driver pair. Negative controls and extra browser experiments cannot substitute for the native half.


## Reproduce the evidence

Run these commands from the extracted folder with assertions enabled. The first checks the stored observations and aggregates using only Python's standard library. The second exercises the specification, including the added device checks. See the overview for build dependencies.

```sh
python3 -B tools/lab_report.py
python3 -B -m unittest discover -s tests -v
```

For a new run, use the instructions inside each `lab/<study>/README.md`. Use fresh outputs to compare with the original trace. The native runner needs an isolated Linux display and application environment. The Chromium studies use local fixtures. The evidence checker validates recorded relationships. It cannot authenticate the collection environment.

| Area | Runners in the ZIP |
|---|---|
| Save | `lab/native/run.py`, `isolation_study.py` and `dummy.conf` |
| Charts | `lab/active/interrogate.py` and `crosscheck.py` |
| Pixels | `lab/perception/sense.py`, `holdout.py` and `motion.py` |
| Effects | `lab/twins/pilot.py` and `probe.py` |
| Retries | `lab/delivery/probe.py` |

## What would overturn these decisions?

**Try to break the cheaper remedy first.** On a held-out editor, open two single-document windows. Change the active window, inject a new tab into the target window or let a modal intercept Save after validation. If any different document changes, withdraw that route for the affected configuration. Repeat against macOS AX and Windows UIA before promoting single-window dispatch beyond a local candidate.

**Measure how far active accessibility goes.** Freeze a task list before observing outcomes. Give the same independently reset tasks to passive structure, passive plus authorized interaction, scoped visual and mixed routes. Report answers that only the interaction found, contradictions caught only by pixels, precision still missing after both, interruptions and lasting effects. Score a wrong auto-action separately from an unanswered task. Keep inactive applications, version changes and translated interfaces in the held-out set.

**Try removing the planner.** Run each fixed task first with a deterministic controller. Give local, hosted and mixed planners the same permitted observations and independently graded outcomes. Swap the harness while keeping the planner fixed. Reject an apparent gain if it relies on a broader view, an extra permission, an easier task set or an uncounted side effect. This comparison, real workload coverage and operating costs remain unmeasured.

