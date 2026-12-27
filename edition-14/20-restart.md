# Can the device die and still write once?

**Yes, for the targets tested here.** The device can be killed at any of four points and restarted on the same store. It then finishes the write, proves it never happened, or keeps the slot reserved and tells the operator what to check. It does not send a second time.

This edition adds a durable device in `lab/durable`, a Neovim save route that checks a private driver record, and two smaller studies. Everything ran live on one Linux machine. macOS, Windows and hosted models are [blocked or not run](lab/durable/recorded/blocked.json).

Try it offline with `python3 -B examples/durable_demo.py`. The [demo](examples/durable_demo.py) sends one write, restarts and shows the operator's view.

## The original device could not restart

[Eighteen trials](lab/durable/recorded/original.json) ran the unchanged Edition 12 device in its own process and killed it.

| Restarted on | What happened |
|---|---|
| Its existing store | Refused to start at all four kill points, with `table slot already exists` |
| A fresh store | Forgot the session in 14/14 trials and the reservation in every trial that had one |
| A fresh store, receiver that queues writes | Wrote twice in 2/2 trials when killed after delivery |
| A fresh store, after a stop | Sent after the stop in 3/3 trials, a second write in 1 |

## What the new device guarantees, and how

SQLite itself enforces one live effect, one open write per object, a stop that cannot be undone and settled rows that cannot change. The other rules are Python code. See [ledger.py](lab/durable/ledger.py) and [device.py](lab/durable/device.py).

| Rule | Mechanism |
|---|---|
| One authorized effect, one live operation | A unique index on the effect. The request, task, route and client are left out of the key |
| One open write per object | A second unique index on the object while a write is reserved |
| Only proof frees a slot | The receiver cancelled or refused the operation, or the call was withdrawn before it ran |
| Stop is final | A trigger. A stop before the send wins, and later work is refused after any number of restarts |
| One process per store | A file lock that the kernel drops when the process dies |
| One owner per task | A token sets the principal. A leaked session ID is not enough |

A receiver that keeps operation IDs can prove both presence and absence. A plain button can prove only that its count went up by one, and only while nobody else uses it. An unchanged count proves nothing, so that slot stays reserved.

## Kill matrix

Each arm has 24 conditions for each receiver, run three times. They combine four kill points, immediate or queued effects, and no stop, a stop before the kill or a stop after the restart. A second client then sends the same request and a fresh one. The verdict comes from the target's own event log and the stored rows, never from the device's replies.

| Arm | Trials | Written once | Stopped, not sent | Held, no effect | Held, effect present | Duplicate | Sent after stop | Effect without record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Guarded** | 216 | 131 | 48 | 36 | 1 | 0 | 0 | 0 |
| Dedupe request IDs only | 216 | 72 | 48 | 36 | 0 | 60 | 0 | 0 |
| Quiet screen frees the slot | 216 | 99 | 72 | 0 | 0 | 27 | 0 | 18 |
| Stop kept in memory | 216 | 132 | 28 | 36 | 0 | 0 | 20 | 0 |
| Fresh store (Edition 12) | 216 | 36 | 36 | 0 | 0 | 72 | 36 | 36 |

Rows count one result for each trial, the first fault found. Browser and GTK are added together.

**The guarded device had no duplicate, wrong target, late send or unrecorded effect.** It held 36 writes whose effect never arrived. All were buttons killed between the reservation and the click. These are lost completions, and a person has to look. The keyed receiver had none of these, because it could prove absence and the retry succeeded.

It held 1 more whose effect had arrived. In trial 264 a queued write, admitted before a stop, was applied but still reserved when the 1.5 second window closed. It was not sent again. The same condition settled in 160 out of 160 [repeats](lab/durable/recorded/pilots/held-trial-264-repeats.txt), the slowest in 0.87 s. Why that trial was slower is not established.

Each [weakened control](lab/durable/weakened.py) removes one guard and fails in the way that guard prevents. The last one discards the whole store, so it fails in several ways.

An earlier control removed the one-effect rule and the one-open-write rule together. It showed something the separate rules hide: a button proves its write only by counting, so with two writes open one click was [recorded as both](lab/durable/recorded/pilots/restart-gtk-two-guards-removed.json). Keep one open write per object wherever proof comes from readback.

A stop cannot recall input that already left. In 36 guarded trials a write admitted before the stop took effect after it. The stop reply had named it as in flight.

## Other guards

[Ten scenarios](lab/durable/recorded/scenarios.json) ran three times for each receiver, or for the pair together. All 66 guarded runs held, and all 51 weakened runs failed.

| Scenario | Guarded result |
|---|---|
| Browser frozen with SIGSTOP during a write, then stopped | Stop answered in at most 18 ms, before and after a restart |
| Stop between reservation and send | Nothing sent, slot released with proof |
| Another principal with a leaked session ID | Refused on every call |
| Second process on the same store | Refused at start. It can open the store once the owner is dead |
| Two tasks and two drivers for one effect | Second route blocked during and after the first write |
| A different change to the same object while a write is open | Blocked, one input |
| Receiver reloads and loses its record | Held, operator told to inspect |
| Target or revision changes after the last read | Refused, no effect. The click driver has two guards, an explicit check and a click by name. Removing the check alone holds a renamed target and clicks a changed revision. Removing both clicks the wrong target |
| Host changes the grant while a write is open | Held until the original grant returns |
| Grant expires during a restart | New work refused, stop still works |

The frozen-browser scenario is the only one without a weakened arm.

## The frozen 1,000 trials again

The same schedule ran through the complete service under the new cohort name `linux-gtk-chromium-durable-13b`. Half used trusted clicks in Chromium. Half used AT-SPI presses on a real GTK button. Each trial counts only if the injector’s own record shows the fault: the disconnect with no reply read, the second request ID, the kill, the queued input or both requests held at the reservation. Tests delete each record and require the audit to reject the trial.

| Scheduled fault | Chromium | GTK |
|---|---:|---:|
| Lost reply | 100/100 | 100/100 |
| New request | 100/100 | 100/100 |
| Worker crash | 100/100 | 100/100 |
| Delayed commit | 100/100 | 100/100 |
| Reservation race | 100/100 | 100/100 |

Each cell is the number of trials with one input, one effect and one consumed record. There were no duplicates, wrong targets, omissions or held writes.

### Every full campaign run

Five full runs exist. Each reported 1,000 of 1,000 written once. They are not independent evidence of one another and must not be pooled. Only 13b is submitted. The first four shared one cohort name, which was wrong: each needed its own. They also did not record the lost-reply disconnect, so their 200 lost-reply trials show one input and one effect after a replay but not that the first reply was lost.

| Configuration | Finished, UTC, 27 December 2026 | Why it was run | Raw records |
|---|---|---|---|
| `918ef4f9` | 08:34 | First full recording | [Pilot](lab/durable/recorded/pilots/campaign-918ef4f9/manifest.json) |
| `e40d376a` | 08:46 | A weakened control had removed two guards and was split | [Pilot](lab/durable/recorded/pilots/campaign-e40d376a/manifest.json) |
| `59fcc979` | 09:03 | The package review found another control that removed two guards | [Pilot](lab/durable/recorded/pilots/campaign-59fcc979/manifest.json) |
| `59fcc979` | 09:16 | Live re-run from the extracted ZIP | [Pilot](lab/durable/recorded/pilots/rerun-from-zip-59fcc979/campaign/manifest.json) |
| `41658dfd` | 10:02 | Records the disconnect and every other fault. Cohort 13b | [Submitted](lab/durable/recorded/campaign/manifest.json) |

The kill matrices, guard scenarios and save study were also recorded again between runs. Their published records come from the third run’s code.

The [13b manifest](lab/durable/recorded/campaign/manifest.json) was frozen first. `lab/durable/audit.py` rebuilds the submission from the traces. The Edition 12 manifest and results are untouched. The counts apply to these two controlled targets, which have one owner and a known last effect.

## Which draft does Save write?

The [Neovim receiver](lab/durable/editor.lua) takes a [driver record](examples/DriverRecord.json) made when the write was authorized. It names the buffer and its lifetime, the revision, the destination file, the byte format and the permitted hooks. The receiver compares all of them and writes in one step of the editor's main loop, so nothing inside the editor can come between the check and the write.

Every trial had two drafts with the same file name. The change came either before the request or after the device's last look.

| Change around the save | Guarded result |
|---|---|
| None, or the other tab selected, in both directions | Right file saved 24/24, other draft and file unchanged |
| Closed and reopened, or reloaded | Held 24/24 |
| Edited, or edited and restored | Held 24/24 |
| Buffer renamed | Held 12/12 |
| File replaced, rewritten, linked, moved with its folder or given a new time stamp | Held 72/72 |
| Write hook before, after or instead of the save | Held 36/36 |
| Line endings, byte order mark or backup setting changed | Held 36/36 |
| Device killed before or after the save | Saved once 12/12. A finished save was not repeated |
| Task stopped before the save | Held 6/6 |
| Editor busy with its own question | Uncertain at first, then proved unsent 6/6 |
| Editor and device both killed after the save | Reserved 6/6, operator told to inspect |

A bare `:write` with the other tab selected saved the wrong document 6/6. Removing the revision, destination, format or hook check produced a wrong, stale or extra write in every matching trial. Removing only the lifetime check or only the path check changed nothing, because another check caught the same cases. Removing each with its neighbour did cause a wrong write for rename and reload. A reopened buffer is also caught by a check that no control removes.

**Limits.** The receiver checks the file immediately before writing, but it does not lock it. Another program could still write in that gap. Code attached through Neovim's buffer listeners cannot be listed, so a private editor is required. The driver also reaches the editor over a socket that can run any command, which a real device must close off.

## Menus in new languages

The Edition 12 repair uses the shortcut only to choose between menu items that can mean Save. It was fixed before this run and then tried in Mousepad in 25 languages that no earlier step had used. The repair’s pick was invoked live and the saved file read back. The other two rules were only computed from the recorded menus. All picks are graded against the English menu position. See the [recording](lab/languages/recorded.json).

| Rule | Normal profile | Ctrl+S moved to Print |
|---|---|---|
| Label only | 23 right, 2 held | 23 right, 2 held |
| Label, then shortcut among possible Saves | 24 right, 1 held | 23 right, 2 held |
| Shortcut only | 25 right | 25 wrong |

Keep the repair, and never use the shortcut alone. It helped in one language out of 25, in one application.

The recovered classifier did not transfer. On the same labels it found Save in 3 of 25 languages and held the other 22. Across all goals it was right on 89 of 500, wrong on 6, and proposed something for 16 of 375 absent goals. This was an [offline replay](lab/languages/model.json) with no refit. Keep it advisory.

## Keeping an app list current

[inventory.py](lab/inventory/inventory.py) records only applications the operator names. In a [test folder](lab/inventory/recorded.json) with 100 changes in each of four phases, file events alone missed everything that changed while the process was down, leaving all 20 entries wrong. Listing alone was right only just after each listing. Events plus a listing after a restart or an event overflow ended every phase with no wrong entry. Withdrawn applications left no trace in the store. Windows, focus and open documents were not tracked.

## Limits of the ledger

**A completed effect cannot be authorized again.** Once an effect is consumed, a later task with an identical binding is refused for good, even with a new authorization. Chapter 02 allows such a request. A changed revision or payload counts as a different binding. The fix is a host-issued authorization identity shared by competing routes.

**The database is only part of the protection.** Python and the drivers decide when a slot is released. Code review found three defects that no trial had shown, all fixed before the published recordings: a click could be sent twice when its readback was cancelled, stop could report “released” while a write was queued after a requirement was renamed, and a file with only a new time stamp made Neovim ask a question in the middle of a save.

## Verdict

On controlled targets on one Linux machine, with the device killed by SIGKILL, a cooperative receiver gets one write and a plain button either gets one or waits for a person. Power loss, disk failure and a full disk were not run. Saving a bound draft works in a private Neovim. Nothing here qualifies a production application, a Mac or a Windows driver. The next gap is a safe way for an operator to settle a held write.
