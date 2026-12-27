# What does one permission buy, and when does stop take effect?

**Corrected by chapter 22.** An independent review broke this edition in ten ways. Its stop, click and check guarantees below are too strong. The recordings are unchanged.

**One authorization buys at most one write, on the targets tested here. Stop blocks every input the device has not yet handed over. It cannot recall one that a receiver already holds.**

Edition 14 lets the host issue the same change again, lets a named person close a held write, survives several storage faults, adds Geany as a second editor, allows several writes in one task and keeps lookups fast as the store grows. It also fixes input that could leave after an acknowledged stop. **Edition 13 has that defect.** Everything here ran on one Linux virtual machine. No production application, Mac or Windows driver is qualified.

## Results

All rows come from one frozen copy of the code, recorded under new cohort names. See the [index](lab/durable/recorded14/final/INDEX.json). Earlier runs are kept as pilots.

| Study | Guarded trials | Outcome |
|---|---:|---|
| Kill matrix, Chromium and GTK | 216 | 131 written once, 49 stopped unsent, 36 held |
| Guard scenarios | 75 | 75 held; 57 of 57 control runs failed |
| New rules, Chromium | 21 | 21 held; 21 of 21 control runs failed |
| New rules, GTK | 21 | 21 held; 21 of 21 control runs failed |
| Bound save, Neovim | 264 | 36 saved, 222 held, 6 held reserved; no wrong document, extra file or late write |
| Bound save, Geany | 234 | 36 saved, 192 held, 6 held reserved; no wrong document, extra file or late write |
| Storage failure | 294 | 263 safe, 18 cut that lost nothing, 6 unstored stop lost, 6 written twice on a lying disk, 1 harness error |
| Frozen fault schedule, cohort 14 | 1000 | 1000 verified, 200 process kills |
| Busy page and covering button after the last wait | 40 | 40 gave no input; 40 of 40 control runs gave one |
| Stop while the button is not ready | 1600 | 1600 held, 0 failed, 0 errors |

In 35 guarded matrix trials a write admitted before the stop took effect after it. Each stop reply had named it as in flight.

## Stop: what it can and cannot do

Three paths let input leave after a stop had been acknowledged. All are fixed here.

| Path | In Edition 13 | Fix |
|---|---|---|
| A send waited behind another call on the same driver | Yes | The driver asks again just before the input leaves |
| Playwright waited inside a click for the button to become ready. A stop was not seen, and a changed target received the click | Yes | The driver waits by reading the page only, then clicks once |
| A busy page delayed the last look at the target, after the stop had been asked about | Yes | The stop question now comes after the last read |

A receiver that has already got a request can still act on it. Stop lists such an operation as in flight.

| Receiver | Check to return, median | 95th percentile | Longest | When the target is busy |
|---|---:|---:|---:|---|
| Chromium button, real clicks | 28.2 ms | 43.4 ms | 50.6 ms | not measured |
| Chromium page with operation IDs | 2.7 ms | 3.4 ms | 16.5 ms | still acted 1.4 s later, 3/3 |
| GTK button over AT-SPI | 7.7 ms | 9.4 ms | 10.1 ms | still acted 1.5 s later, 3/3 |
| Neovim | 0.7 ms | 1.0 ms | 1.4 ms | still acted 1.4 s later, 3/3 |
| Geany | 0.7 ms | 1.0 ms | 1.1 ms | still acted 1.4 s later, 3/3 |

The middle columns are the time from the last stop question until the driver call returned, over 100 normal writes. They are upper limits on the window. The last column shows a receiver that was busy for 1.5 s when the request arrived. The editors also refuse a save after its deadline, at most 10 s. The Chromium page and GTK bridge have no such limit.

| Stop while the button is not ready | 1600 | 1600 held, 0 failed, 0 errors | With 0 failures in 1600 runs, the 95% upper limit on the failure rate is about 0.19%.

**One failure stays on record.** A middle version of the click driver waited with Playwright's trial clicks. In about one run in 400 the button received a click after an acknowledged stop, and the device [released the slot as never sent](lab/durable/recorded14/pilots/trial-click-input-after-stop-once.json). The likely cause is in Playwright 1.63 itself: a trial click performs the real pointer action and asks a script in the page to block the events. When the call runs out of time, its cleanup removes that block, and an event still on its way lands. The source shows this mechanism. It has not been reproduced on demand, so the cause is likely and not proven. An earlier statement that a trial click sends nothing was wrong, and the check behind it could not have seen a blocked event.

The same cleanup applies to the one click the driver now makes, which may wait 100 ms. If that call times out, an event already on its way could land without the hit test. The write then stays reserved, because nobody knows whether it was sent. A covering button received [nothing in any guarded run](lab/durable/recorded14/final/late-checks-g.json).

## One authorization, one effect

The host names each permission to write. That name, not the content of the change, is what gets spent. Competing routes that share it get one write. A new name for an identical change is accepted, after any held write on the object is settled.

**This moves trust to the host.** If it issues two names for one intention, the device writes twice.

A store made by Edition 13 is refused, because its spent effects are keyed differently. Before replacing one that holds unresolved writes, list them with Edition 13's `attention.py` and inspect each target. Issue no new authorization for a change until you know its outcome.

## Settling a held write

A [named operator](lab/durable/device.py) can close a held write with a statement of the evidence. The decision is stored apart from receipts. It never yields a receipt or a verified goal. The authorization stays spent. A stale or foreign decision is refused, and device proof found at that moment wins.

The old input might still arrive, so the object stays locked until the device has proof or the driver can show that the target was replaced. **A plain button can therefore stay blocked after a decision until its target restarts.** For the click driver that means a new browser process. **A wrong decision followed by a new authorization can still write twice.** A later landing is recorded as a contradiction.

## Storage failure

A full disk, and a read-only disk at start, were real conditions of a small memory filesystem. A volume turning read-only while running, a failed sync, torn writes, a lying disk and power cuts were [emulated](lab/durable/faults.c). No power was cut.

- A lying disk loses the reservation and the write happens twice. No software here prevents that.
- A stop that the store refused is not acknowledged. The running device still obeys it and keeps trying to store it. If the device dies first, a full disk has kept nothing, so **repeat any stop that was not acknowledged**.
- A write whose sync failed can reappear after a restart. A reservation then stays held.
- One row is a `harness error`. A device that refused to start was still exiting when the harness killed it. Nothing was sent.

## Which draft does Save write, in two editors

Geany 2.0 runs its own [receiver](lab/geany/receiver.c) inside its main loop. Both editors give the driver a socket that answers four calls only. Both refuse a save after its deadline. With the deadline check removed, a busy editor wrote late in every trial.

Review found that Geany crashed on three malformed messages, froze on a silent client or a named pipe, and saved a draft containing a NUL byte as truncated text while reporting success. All are fixed and tested.

**Limits.** In Geany the path check has no evidence of its own: removing it wrote nothing. Its destination check is shown by the hard link and time stamp cases, and only by some rewritten-file cases, because Geany itself stops some. In Neovim a save that waits behind a prompt now expires instead of running late. Neither editor locks the file, so another program can still write in the gap.

## Several writes, and a bounded request table

A task can hold several writes, each with its own authorization. The goal is verified only when all are proven. The device keeps the newest 64 requests that started nothing and every request that started an operation. The event log is append only and **is not bounded**: about two rows and 190 bytes of payload for each operation, and about 1.8 kB of store in all.

## Growth

| Finished operations | Admission to receipt, before | After | Status, before | After | Restart, after |
|---:|---:|---:|---:|---:|---:|
| 0 | 4.97 ms | 3.78 ms | 2.48 ms | 1.92 ms | 1.27 ms |
| 1,000 | 5.71 ms | 3.75 ms | 2.79 ms | 1.92 ms | 5.57 ms |
| 10,000 | 19.47 ms | 3.66 ms | 8.93 ms | 1.88 ms | 53.46 ms |
| 50,000 | 83.57 ms | 4.14 ms | 45.53 ms | 2.07 ms | 297.34 ms |

Three indexes made the difference. No rule changed. Restart time still grows with the store, because the integrity check reads the whole file. The two sets ran at different times on a shared virtual machine, whose disk sync does not flush a device cache. Compare the shape, not single milliseconds.

## Not run or blocked

macOS AX, Windows UIA and hosted models are blocked. Real power loss, real disks, network filesystems, production applications, the Kate rerun, clipboard behaviour, the cold-start comparison, live focus tracking, speech and GPU work were not run. The [list](lab/durable/recorded14/blocked.json) gives the reasons.

## Verdict

The device's rules held in every guarded trial of the frozen set, apart from the harness error. The harder result is about stop: each time someone looked closely, another way appeared for an input to leave late. Reviews found them, not the trials that had passed. Treat stop as blocking new work, not as recall, and do not use the click driver where a late click is unacceptable.
