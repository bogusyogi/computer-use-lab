# Delivery under interruption

**Can the agent safely try again when the UI still reads zero?** In two crash histories, a restarted worker sees an identical reservation and identical counter. One history still has a change in flight. The other never sent input. The agent needs evidence about **future delivery** before a zero can justify releasing the reservation.

## Results

The pilot covers the browser half of the [reliability fault matrix](../../tests/Reliability.md) using a small experimental driver. Each cell below has 100 fresh counter identities. The columns show trials with **two observed increments**. Every remaining trial had exactly one trusted click and one increment. A setup run is excluded.

| Injection | One reservation per authorized effect | One reservation per request ID |
|---|---:|---:|
| Drop a completed reply, reconnect, same ID | 0 | 0 |
| Drop a completed reply, reconnect, new ID | 0 | 100 |
| Kill the worker after input and before settlement | 0 | 100 |
| Hold changes beyond 10 ms and challenge before release | 0 | 100 |
| Stall the first reservation while a second worker tries | 0 | 100 |
| **Double increments / 500** | **0** | **400** |

We changed only the admission key. The retry client always challenges it, even when an observer can already see success. This isolates the guard. A complete implementation also checks goal satisfaction and returns stored receipts. The 400 failures measure sensitivity to the chosen injections. They cannot predict failure frequency in real software.

## A harder test — kill on either side of the click

We killed the Python worker with Linux `SIGKILL` after durable reservation, either **before** it requested input or **after** Chromium received the click while the app still held its mutation. In both histories restart returned `reserved` and the visible count was 0. The policy could use those two observations. The injector retained a separate trace for scoring. Each cell has 20 fresh identities.

| Recovery policy | Before input | After input, change pending |
|---|---|---|
| Replay with new request ID | 20 single | 20 double |
| Hold the reservation | 20 missing | 20 single |
| Fence the old worker, drain the app and reconcile | 20 single | 20 single |

An unconditional replay loses safety in one history. An indefinite hold loses completion in the other. No function of these two observations alone can choose correctly in both. Open `results.json` at `t1001` through `t1006` to inspect the first six cases.

**What made the third arm work?** This fixture has one writer at a time. Its synchronous `drain()` applies every queued mutation and closes the queue. The old worker is already dead, every submitted click has finished reaching the app and no deferred callback can arrive later. Only then is zero conclusive here. A live adapter would need an equivalent operation-scoped guarantee across the entire delivery path, or authoritative operation status from the target. A timer, an empty event queue on one side of the connection or repeated unchanged AX reads cannot supply that guarantee. Preserve the reservation when uncertain. Even a proven release requires fresh authorization checks before further input.

## Reproduce

Use Linux, Python 3.12, Python Playwright and an installed Chromium binary. The recorded versions are in the JSON manifest. The first command needs only the Python standard library. The second runs the full pilot in an isolated browser context and refuses to overwrite a file.

```sh
python3 -B probe.py --check results.json
python3 -B probe.py --chromium /usr/bin/chromium --output another-run.json
```

`--repetitions 1 --pairs 1` selects a short wiring check. The checker prints a histogram of final counts for each group, verifies schedule and trace consistency and checks exactly one settled effect in the effect and drain arms. The other arms deliberately allow omissions or duplicates. The checker cannot establish authenticity.

Each row records worker input requests (`rpc`), browser-trusted click targets (`clicks`), DOM text mutations as target and prior count (`changes`), final counter, journal snapshot and ordered injection events. The listener and MutationObserver run independently of the app handler and worker in the same trusted page. A unique logical counter uses the same reset DOM node. A final drain scores pending work after the policy acts. A reserved journal entry may remain on a failed control.

## Scope

Chromium receives mouse events via Playwright in an offline page. Two Python subprocesses share a SQLite WAL journal with synchronous FULL commits. The broker suppresses completed worker replies and reconnects the pipe. It kills and restarts a worker for the crash cases. Browser, broker and storage remain alive. The reservation race exercises one forced interleaving. Delays are controlled by the test fixture. No desktop input, screenshots, native driver, model, production application or host power loss was tested.

These are repeated deterministic demonstrations. They supply neither a statistical deployment bound nor a pass for the 1,000-run two-route exit test. The [dispatch contract](../../02-contract.md) still governs release and reconciliation.
