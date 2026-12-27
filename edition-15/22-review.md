# The independent review, and the first runs on Windows and Mac

An independent reviewer read Edition 14 and broke it in ten ways. Every one was reproduced with the unchanged scripts on the original browser build, three times out of three. The [review](review14/REVIEW.md), its scripts and [our replay](lab/durable/recorded15/review14-on-chrome159/review-1.txt) are in the package. Edition 14 stays as it was, with [the exact code](lab/durable/frozen14/lab/durable/device.py) its recordings name kept in `lab/durable/frozen14`.

**Use Edition 15 instead of Edition 14.** Edition 14 can click the wrong button, click after a stop, act after a task has expired, and call a wrong check verified.

## The ten findings and one more

| Finding | Was | Now |
|---|---|---|
| Visible text and accessible name disagree | The other button was clicked | Both must name the target, on one node, or it holds |
| Button replaced under the same name | The replacement was clicked | The observed node is held and clicked. A new node holds |
| Stop just before the click | Clicked | One store transaction admits the input. After a stop it always refuses |
| Task expired while reserved | Sent | The admission checks expiry |
| Request deadline passed before the send | Sent | One budget from arrival to send |
| Grant changed after the write | Status put old evidence on the new binding | Status describes what was opened, and says `changed` or `missing` |
| Legend clipped vertically | Verified | Every clipping box, both axes, visibility and covering are checked |
| Unknown predicate | Verified | Refused when the task opens |
| Checks used the first document only | One document spoke for all | Each check is about one named write, on the live target that was written |
| Judge ignored operation names | Mismatch passed | Input, commit, row, receipt and binding must agree |
| Found here: a refused request rolled back the clock | A clock set back could revive an expired task | The time of refusal is kept |

Each has a [regression test](tests/test_review14.py) or a [live trial](lab/durable/review15.py), and each guard that matters has a control that removes it and fails. The old judge's weakness hid nothing: today's judge over every older recording finds [no new fault in a guarded trial](lab/durable/rejudge.py).

## What stop means now

A send has three moments: admitted, received, applied. **Admission is the boundary.** It is one durable transaction, so it is strictly before or strictly after an acknowledged stop.

- Before admission, a stop prevents the input.
- After it, nothing here can recall the input. The stop reply lists the operation in `handed`.
- `in_flight` still lists everything unresolved, including writes that were never handed over.

This replaces chapter 21's sentence that only a receiver already holding the input can still act. The driver can too, for up to 250 ms.

That limit is measured. Edition 14 allowed 100 ms, and good clicks on a busy machine exceeded it.

| Click limit | Clicks | Timed out |
|---:|---:|---:|
| 100 ms | 400 | 4 |
| 250 ms | 400 | 0 |
| 1000 ms | 400 | 0 |

An earlier attempt to fix the timeouts by waiting before the admission did not help, and was removed.

## Results on Linux

All on the final code, on GitHub's Ubuntu 24.04 machines, with Chrome 159.0.8154.112.

| Study | Guarded trials | Result |
|---|---:|---|
| Click, stop and replacement on live Chromium | 2160 | 1417 clicked the target once, 743 gave no input; no other button, no input before admission |
| Kill matrix, Chromium and GTK | 216 | 131 written once, 49 stopped unsent, 36 held |
| Earlier guard scenarios, repeated | 117 | 117 held; 96 of 99 control runs failed |
| Bound save, Neovim and Geany | 498 | 72 saved, 414 held, 12 held reserved; no wrong document |
| Storage failure | 294 | 264 safe, 18 cut that lost nothing, 6 unstored stop lost, 6 written twice on a lying disk |
| Stop while the button is not ready | 1600 | 1600 held |
| Frozen fault schedule, cohort 15 | 1000 | 1000 written exactly once |

Edition 14's click reached the other button in 80 of 80 staged trials and 84 of 250 random ones. The new check was right in 9 of 9 layouts. The old one was wrong in 7.

Three control runs without the target check now hold, because the held node catches the same change. A disk that lies about saving still causes duplicates.

## Saving through an unmodified application

Nothing of ours runs inside Notepad or TextEdit. One [driver](lab/stock/stock.py) and one [study](lab/stock/study.py) serve both, with a small adapter each. Two documents are both called `same.txt`. The host reads both files itself.

| Application and system | Saved the right document | Changed, blocked or stopped first: nothing saved | Crash: never saved twice | Shortcut or lookup without identity: wrong document |
|---|---:|---:|---:|---:|
| Notepad, Windows Server 2022 | 30/30 | 90/90 | 20/20 | 19/20 |
| Notepad, Windows Server 2025 | 30/30 | 90/90 | 20/20 | 15/20 |
| TextEdit, macOS 15 Intel | 24/24 | 60/60 | 12/12 | 6/6 |


Notepad's titles never show the folder and its windows change order, so the window handle, the process and its start time are the identity. The save goes to that window as a message, wherever the focus is.

TextEdit is weaker. One process holds every document, and Save belongs to whichever window is main. The driver brings the window forward, sees that it is main, and presses Save.

The Ctrl+S control sometimes reached no window at all. It never saved the right document.

The TextEdit rows are from one Intel Mac. GitHub had no Apple-chip Mac free for the final code. An [earlier pilot](lab/durable/recorded15/pilots/textedit-macOS-15-Apple-chip-pilot.json) on one agrees, but its tab trials were faulty and count for nothing. With autosave turned on, neither document was saved by itself within 20 seconds.

### What an unmodified application cannot prevent

| In the gap after the last look | Notepad, Windows Server 2022 | Notepad, Windows Server 2025 | TextEdit, macOS 15 Intel |
|---|---|---|---|
| Someone types | 10 wrong bytes | 10 wrong bytes | 6 wrong bytes |
| Another program writes the file | 10 overwrote outside write | 10 overwrote outside write | 6 wrong bytes |
| Edited, then restored before the look | 10 unseen edit | 10 unseen edit | 6 unseen edit |
| Another window comes forward just before Save | not applicable | not applicable | 6 wrong document |
| Another tab is chosen just before Save | not applicable | not applicable | 6 wrong document |
| Application frozen, then resumed | 10 held | 10 held | 6 held |


- **Late edit.** The newer text is saved. The device does not claim success, because the bytes differ.
- **Late outside write.** The other program's change is lost. Notepad gives a receipt for it, because the approved bytes are on disk.
- **TextEdit, window or tab changed at the last moment.** Save reaches the other document. The device marks the result uncertain, but the file has changed.

So the levels differ. "Attributed" means the device can say its own command did it, and only while nobody else uses the target.

| Route | Read | Send to one target | Verify the end state | Attributed | Unattended saving |
|---|---|---|---|---|---|
| Neovim, Geany, with our receiver | Yes | Yes | Yes | Yes | Yes, in the tested setups |
| Notepad, window message | Yes | Yes | Yes | If exclusive | Only if nothing else edits the file |
| TextEdit, Accessibility | Yes | **No** | Yes | If exclusive | **No** |

TextEdit's scripting interface may name one document. macOS [asks for permission](lab/durable/recorded15/mac-probe/first.png) first. Nobody has given it, so that route is not tested.

## A button that becomes another row's button

A Windows list of 1,000 rows reuses its row objects while it scrolls. Each row has a Delete button.

| After scrolling | Right row | Wrong row |
|---|---:|---:|
| Press the button found earlier | 0 of 20 | 20 |
| Press it only if its RuntimeId is unchanged | 0 of 20 | 20 |
| Find the row again, check its label, press the button in it | 20 of 20 | 0 |

**A RuntimeId is not identity.** It stayed the same while the button changed rows. In a list that does not reuse rows, pressing an old button reported success and did nothing. The list moving between the label check and the press was not tested.

## Not done

- App maps that survive dropped events, one task carried between two different harnesses, and semantic checks measured against cropped pictures. None was started.
- Ordinary desktop permissions, signed-in accounts, production applications, hosted models, real power loss and network filesystems.
- Notepad here is the classic one on Windows Server. The newer tabbed Notepad was not present.
