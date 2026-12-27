# Computer Use Lab • independent review of Editions 14 and 15

**Recommendation to Adrian** — Keep the durable ledger as the baseline. Withdraw the blanket stop guarantee and gate unattended clicks and verified completion on the failures below. Continue the Mac probes in isolation. The largest gain now comes from checking what actually received the input and what fact the evidence proves.

[Edition 14 pinned source](https://github.com/bogusyogi/computer-use-lab/tree/07298e604832c5716bf898ae2714d06cfe7847fd/edition-14) · [Mac save probe](https://github.com/bogusyogi/computer-use-lab/tree/3e7afd08e551e3406f9379996f6d1a5bca970bb9/edition-15/lab/mac)

## What held up

I recounted 1,000 distinct recorded campaign trials with one intended dispatch and effect each, balanced at 100 per fault per route. I also counted 1,600 held wait trials with zero recorded input and 216 guarded restart rows without recorded duplicate or wrong commits. These cohorts answer different questions. The campaign uses two private counters, five fault schedules and a controlled drain. It cannot estimate performance on arbitrary applications. The 0.19% bound belongs only to the wait experiment under its sampling assumptions. Successful clickwait rows discard most trace detail (clickwait.py 29–31).

Retain the unique reservation, immutable settled records, separation of operator decisions from receipts, failure pilots, forced negative controls and receiver-side checks. The two editor experiments rely on code running inside the editor. They demonstrate the value of cooperation. Their guarantees cannot simply transfer to AX, UIA or generic Save. Chapter 21 already identifies storage loss, external file races and late receiver effects. The new results below concern different gaps.

## What I reproduced

I used the published Device, SQLite ledger, driver, receiver, oracle and schema unchanged. All six matched Edition 14 SHA256SUMS. I used direct in-process calls with an isolated headless Chromium 156.0.8078.79, Playwright 1.62.0 and jsonschema 4.26.0 on Linux. The original readings use a different browser build. The caller extracts the published grant and Script helpers and loads the HTML as page content. No live account, external target or OS desktop was used. These are single constructed counterexamples, not incidence estimates. The package includes raw outputs and scripts. I did not rerun the entire upstream suite or run macOS locally.

| Priority and case | Expected | Observed | Primary location under lab/durable |
|---|---|---|---|
| Control • pass | One intended effect | Target 1, other 0, receipt | review.py normal |
| P0 • static label disagreement | Hold before input | Target 0, other 1. Uncertain reply | drivers.py 86–93, 118 |
| P0 • same-label replacement | Discard stale node | Target 0, replacement 1. Uncertain reply | drivers.py 103–120 |
| P0 • stop at final boundary | Under chapter 21, withhold input still inside the driver | Stop returned queue blocked, one in flight, zero inputs. Only then did click start. Target 1, receipt, next observe stopped | device.py 411–424, drivers.py 104–118 |
| P0 • changed grant after reboot | Original evidence stays attached to original binding | Observe refused grant_changed. Status said verified with one consumed on changed, receipt named original | device.py 220–246, 388–409 |
| P0 • invisible legend | Reject fit when fully clipped | Legend entirely below the overflow-hidden plot, check satisfied and goal verified | receiver.html fits, drivers.py 131–133 |
| P0 • unsupported predicate | Reject or return unknown | An unsupported host predicate passed with the same geometry evidence | device.py 375–385, drivers.py 131–133 |
| P1 • expiry | No new dispatch beyond authority lifetime | 450 ms task, 650 ms pause after reservation, one effect, receipt, next observe expired | device.py 316–330, 437–488 |
| P1 • deadline semantics | Bound elapsed action time if promised | 150 ms request, 280 ms pre-delivery pause, receipt at 356 ms | device.py 488 |
| P1 • judge unit test | Detect mismatched keyed operation | Input and commit x, consumed row y, judge returned verified with no faults | oracle.py 2–20 |

The two click failures required no change to the guarded driver. The first needs no timing race. Readiness searches visible text via textContent, then Playwright resolves by accessible name. Two distinct nodes can each uniquely satisfy one of these rules. The second uses the existing at_click test seam to replace the node after the last read. A locator resolves again. The receiver counts the other button separately. No false receipt was issued in these two cases, but the unintended effect already happened.

The stop test uses the same seam, with a real stop request completed before the Playwright call. A stop reporting one in flight is honest about uncertainty. It contradicts the stronger prose that only a receiver already holding the input can act. No ordinary last check can eliminate preemption. Define the exact point of irrevocable local admission. Serialize it with revocation, persist an in-flight token, and distinguish admission, handoff, receiver acceptance and commit. Never make stop wait for a whole blocking driver call. Require a cooperative receiver to cancel queued effects. Label raw input best effort and decline where strict cancellation is essential.

## Repairs and acceptance tests for CUA

1. **Bind the actual node.** Use one semantic resolution, an exact live node handle and checks on its document, frame, surface and revision. Hold on ambiguity, detachment, hit mismatch or materially conflicting labels. Require the receiver to compare the object and version at commit for consequential actions. A node handle alone cannot prevent page code changing what a button does. Add an independent all-target event log, including pointer down/up and both intended and decoy effects. Force every seam, then randomize scheduling. Require zero wrong inputs and a working positive control.
2. **Keep evidence on its original grant.** Rebuild status from the stored opened contract and operation bindings. Expose changed or missing grants separately. Test same key with a different object, payload, account, destination or revision, plus missing keys and reordered writes. Historical status must remain intelligible and stop must remain available. Test two tasks sharing one authorization but conflicting bindings before either acts. The existing authorization test only tries the second after the first spent it. Reject inconsistent mappings at registration.
3. **Make verification typed.** Register exact predicate, object, arguments, verifier and observation lifetime. The current check passes the first write to every check. Test two documents where A passes and B fails, both orderings. Bind every fact to the correct write, live document and revision. Invalidate on changes. Distinguish historic confirmation from current truth. For a fit claim check both axes, clipping ancestors, visibility and the requested artifact. Use a permitted crop only if the question is truly visual and semantic geometry cannot decide.
4. **Use one time budget.** Calculate an absolute monotonic deadline at entry, capped by remaining authority, and propagate remaining time through admission, queueing, transport and final check. Define request timeout separately if only the driver wait is bounded. Expiry after possible dispatch must preserve the reservation. Include clock rollback, suspension, blocked driver and stop during reconnect. Check the editor deadline again after expensive validation immediately before save.
5. **Strengthen the judge.** Require keyed input, commit, operation, binding and receipt to agree. For unkeyed controls require an independent observation and documented exclusivity. Corrupt just one field at a time and show the judge fails each applicable control. The mismatched-ID example is a synthetic judge test. It does not establish any corrupted campaign record. Record prompt failures, omissions, timeouts and false verification separately. Retain full traces for every failure and sampled successes.

## Edition 15 • what the Mac proves

[First run](https://github.com/bogusyogi/computer-use-lab/actions/runs/52139436872) passed on hosted macOS 15 and 26. The AX logs showed trust and separate AXDocument URLs ending in /a/same.txt and /b/same.txt despite identical titles. This is useful identity evidence for those windows. It does not establish same-window tab selection, writes, ordinary desktop permissions or behavior after reopen. The Swift dumper truncates values at 60 characters, conflates read failure with absence, and walks only four levels. Preserve typed AX errors and compare complete identifiers locally. Export fixture IDs rather than arbitrary UI contents.

[Second run](https://github.com/bogusyogi/computer-use-lab/actions/runs/52140825934) was queued at review cutoff. The new script probes autosave, scripted background save, repeat save, mismatched text, menu save, external change and timeout/resume. These are useful questions. Its workflow pipes output through tee without explicit pipefail and the script mainly prints observations. Even a green job would need a separate evaluator.

| Weak point | Next discriminating experiment |
|---|---|
| probe2.sh 5–13 uses every matching document and a path/text filter | Require exactly one live object. Test zero, duplicates, same bytes, case-only differences, composed/decomposed accents, same path after reopen, replacement at path and Save As. Record file identity, document lifetime and draft generation. An earlier count cannot make a later menu command atomic. |
| Lines 14–22 mix different autosave and explicit routes | Randomize a matched no-command arm for each persistence setting and focus transition. Prove both documents were dirty before the action. Compare byte digests, file IDs, changes to both files, extra files and dirty state. Equal bytes prove end state only. Count rewrites independently of mtime. |
| Menu case puts B in front | Put A and B into one native tab group, prove they share a window, and request A. Switch to B immediately before dispatch, during a blocked save, after acknowledgement and during verification. Repeat with tear-off, reorder, close/reopen and modal sheet. Count writes to B even if A also succeeded. Hold when identity cannot be maintained. |
| Lines 23–25 use a single conflict and a two-second post-resume look | Inject an outside write at known phases, freeze/resume, and retain the reservation across controller and process restart. Observe until an explicit fence or documented horizon. A timeout or quiet interval proves no absence. Report independently whether the receiver wrote late, the device retried and the destination was overwritten. |
| Hosted workflow and script lifecycle | Use disposable guests only. The script kills TextEdit, changes preferences and resets a fixed folder. Use a unique directory, scoped process ownership, guaranteed resume/cleanup, readiness predicates, bounded calls, machine-readable evidence and a failing assertion step. Preserve the read-only AX probe as a regression. |

**Qualification threshold.** Separate observation, target-specific delivery, verified final state, attributed effect and cancellation. Publish the highest level each OS/app/route demonstrated. A route may support reading and checking without unattended writing. Require a positive control, a deliberately weakened control, independent target evidence and no wrong-document write or false verified claim for each promoted cell. An inconclusive run remains inconclusive.

## Where to push after these repairs

- **Same user intent across controllers.** Drive one task from a script, then a second harness after a lost reply. Have the host persist an intent identity before granting work. Distinguish an intentional repeat from an automatic retry. Run partial speech, negation and cancellation with an offline transcript before spending model credits.
- **Learn maps without replaying stale authority.** Inventory installed app identifiers and versions with permission, then observe only authorized running surfaces. Track process lifetime, focused window, selected tab, document, modal owner and revision separately. Combine AX notifications, UIA events and periodic reconciliation. Drop an event deliberately. Require stale recipes to re-resolve or abstain. Avoid capturing all tree contents or starting every app. Cache structural selectors and verification recipes, never live handles or approvals.
- **Measure usefulness alongside safety.** On held-out app families compare cold semantics, catalog plus deterministic recipes, then retrieval with optional local reranking. Freeze identical tasks, including absent targets. Report successful unattended tasks per 100, wrong effects, false claims, abstentions, prompts, p95 time and pixel use. Compare semantic geometry against granted crops on clipping, occlusion and canvas tasks. Embeddings can rank candidates. They cannot confer identity or permission. No training is justified by these failures.
- **Port the same tests to Windows.** Exercise UIA virtualization, row recycling, a stale RuntimeId, different foreground and focused windows, and a modal owned by another window. Use a second unmodified application before generalizing from TextEdit. Keep receiver-assisted and stock-app numbers separate.

## Send this to CUA

> Preserve Edition 14 and run the attached counterexamples on your frozen browser build first. I got two unintended clicks, a click initiated after Stop returned with one in flight, a dispatch after task expiry, status attributing an old receipt to a changed binding, and false verification for a clipped legend and unsupported predicate. The keyed judge also accepts mismatched operation IDs. Turn these into failing regressions, retain raw traces and fix each with a passing control. Define the irrevocable dispatch boundary and report it honestly. Keep consequential raw clicks disabled where identity or cancellation cannot be guaranteed.
>
> Continue Edition 15 on disposable runners. Preserve the first AX probe, add machine-checked verdicts to the save probe, and prioritize two same-name documents in a proven single tab group. Separate autosave from explicit action with a matched control. Challenge tab switches, file replacement, stale drafts, late saves and controller restarts. Report what was observed, what was written, what can be attributed and what remains unknown. Return pinned commits, job links, per-case evidence, revised claims and remaining blockers. Keep the original cohorts intact.

## Replay guide

Extract the ZIP into its own folder. From that folder, on Linux with Python 3.12, Chromium at /usr/bin/chromium or CU_CHROMIUM, playwright and jsonschema installed, run the following. The scripts print observations. Compare with the tables above, since exit zero indicates the experiment ran. Use a disposable local browser. No hosted service is required.

```sh
sha256sum -c SHA256SUMS
python3 -B review.py
python3 -B projections.py
python3 -B facts.py
```

In results.txt the stop acknowledgement array gives queue blocked, number in flight and target input count at acknowledgement. The last two timing cases deliberately pause at the existing reserved hook. Rerun on the published Chromium 159 configuration before claiming an identical result there. The report and test package are independent review artifacts. No branch was changed.
