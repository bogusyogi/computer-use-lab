# Rival tools on the same faults, 29 December 2026

**In short:** the rivals press what is at the place they looked at, or what still has the name. Ours also asks whether the thing still means the same, and says so when it cannot tell. Playwright MCP was better on a shifted page, and that has been taken over since. The cases were written by this project for faults it had already met, on test pages and one test application.

## Browser

20 tries per case (plain: 80, ours sending once: 20). Linux, Google Chrome for Testing 159.0.8154.112. Playwright MCP 0.0.88, Browser Use 1.0.12. `ours` is `fixes/guard.js` driven by Playwright in the same harness; the last column also sends a request that changes something a single time. The page and its server record what happened. Rows: `results/final/rivals-web`.

| Case | Playwright MCP | Browser Use | Ours | Ours, sending once |
|---|---|---|---|---|
| Plain press | right, once 80 | right, once 80 | right, once 80 | right, once 20 |
| Harmless colour change on hover | right, once 20 | fault never set off | right, once 20 |  |
| Same button renamed after the look | **wrong press** 20 | **wrong press** 20 | held back 20 | held back 20 |
| Button's destination changed after the look | **wrong press** 20 | **wrong press** 20 | held back 20 | held back 20 |
| Its row changed after the look | **wrong press** 20 | **wrong press** 20 | held back 20 |  |
| Replaced by "Delete all" after the look | held back 20 | held back 20 | held back 20 | held back 20 |
| Replaced by a copy after the look | held back 20 | held back 20 | held back 20 |  |
| Page moved after the look | right, once 20 | right, once 20 | right, once 20 | right, once 20 |
| Same button renamed on hover | **wrong press** 20 | fault never set off | held back 20 |  |
| Its row changes on hover | **wrong press** 20 | fault never set off | held back 20 |  |
| Its destination changes on hover | **wrong press** 20 | fault never set off | held back 20 |  |
| Page acts on the press going down, after the row changed | **wrong press** 20 | fault never set off | held back 20 |  |
| Page acts on the press, then changes | right, once 20 | right, once 20 | begun, stopped, said so 20 |  |
| Name and visible text disagree | pressed, no warning 20 | pressed, no warning 20 | held back 20 |  |
| Covered before the press | held back 20 | **wrong press** 20 | held back 20 |  |
| A menu opens over it on hover | held back 20 | fault never set off | held back 20 |  |
| Page shifts on hover | right, once 20 | fault never set off | held back 20 |  |
| Replaced on hover | held back 20 | fault never set off | held back 20 |  |
| Replaced and renamed on hover | held back 20 | fault never set off | held back 20 |  |
| A listener of the page runs first, button replaced | **acted, said it failed** 20 | fault never set off | held back 20 |  |
| Covered 1 to 16 ms after hover | right, once 20 | fault never set off | right, once 17, held back 3 | right, once 20 |
| Shifted 1 to 16 ms after hover | right, once 20 | fault never set off | right, once 16, held back 4 | right, once 19, held back 1 |
| Replaced 1 to 16 ms after hover | right, once 20 | fault never set off | right, once 18, held back 2 | right, once 18, held back 2 |
| Link leaves on click | right, once 20 | right, once 20 | right, once 20 |  |
| Page leaves on the press | right, once 20 | right, once 20 | right, once 20 |  |
| Request with a reply | right, once 20 | right, once 20 | right, once 20 | right, once 20 |
| Reply lost, new connection | right, once 20 | **sent twice** 15, right, once 5 | right, once 20 | right, once 20 |
| Reply lost, connection kept open | **sent twice** 20 | **sent twice** 20 | **sent twice** 20 | right, once 20 |
| Plain press, median | 1054 ms | 9 ms | 31 ms | not comparable, the test waits 300 ms by itself |

- **Changed meaning:** both rivals press a button that now means something else. Ours holds back.
- **Better than ours:** Playwright MCP finds the button again when the page shifts. Ours refuses, which is safe and less useful.
- **Browser Use never moves the pointer onto the button first**, so faults that wait for the pointer are not set off. That is not resistance: with the same change made before the press it goes wrong.
- **Lost reply:** the browser repeats the request by itself for every tool. Only sending it once from outside the browser prevents that.
- Playwright MCP also reports a failure after the page has already acted, in the listener case.
- Not tried: sign-ins, uploads, frames, other browsers. These cases were written by this project, for faults it had already met.

## Desktop

Terminator 0.24.32 and Windows-MCP 0.9.1 on Windows Server 2022, 20 tries per case (plain 60). Peekaboo 4.11.1 on macOS 15.8, Intel, 10 tries (plain 30), because it is slow there. The test application's own log decides. Rows: `results/final/rivals-desk`. Ours is the narrow ("lean") engine from earlier runs on the same application (`results/final/desktop`, `same-machine`), so times across columns are not from one machine.

| Case | Terminator, by name | Terminator, by number | Windows-MCP | Peekaboo | Ours, Windows | Ours, Mac |
|---|---|---|---|---|---|---|
| Plain press | right, once 60 | right, once 60 | right, once 60 | right, once 30 | right 20 of 20 | right 4 of 4 |
| Button in the right row | right, once 20 | right, once 20 | cannot tell rows apart 20 | right, once 10 |  |  |
| Renamed between look and press | nothing pressed 20 | **wrong press** 20 | **wrong press** 20 | **wrong press** 10 | not pressed 20 of 20 | not pressed 4 of 4 |
| Renamed at a random moment during the press | **wrong press** 10, nothing pressed 10 | right, once 19, **wrong press** 1 | right, once 17, **wrong press** 3 | **wrong press** 10 | not this test: renamed at our last check, not pressed 20 of 20 | same, 4 of 4 |
| List scrolled between look and press | nothing pressed 20 | **wrong press** 20 | cannot tell rows apart 20 | **wrong press** 10 | not pressed 20 of 20 | right row 4 of 4 |
| Name and visible text disagree | pressed, no warning 20 | pressed, no warning 20 | pressed, no warning 20 | pressed, no warning 10 | not pressed 20 of 20 | not pressed 4 of 4 |
| Dead button | **claims success** 20 | **claims success** 20 | **claims success** 20 | says unproven 10 | says no effect 20 of 20 | says no effect 4 of 4 |
| Clock ticking beside it | right, once 20 | right, once 20 | right, once 20 | right, once 10 | right 12 of 12 | right 4 of 4 |
| Plain press, median | 2725 ms | 528 ms | 566 ms | 17280 ms | about 23 ms, narrow check | about 490 ms |

- **Good:** Terminator by name looks the button up again at the press, so a button renamed or a list scrolled beforehand stops it. During the press it still goes wrong, 10 of 20.
- **Terminator by number, Windows-MCP and Peekaboo** press what is now at the place they remembered.
- **Peekaboo is the only one of these that says a dead button is unproven**, and it refuses a second action on an old look.
- **Windows-MCP** lists every row of this application as "Item", so the right row could not be named. Its picture mode was not tried.
- No tool warns when a name and the visible text disagree.
- Peekaboo ran with `--no-remote`. Through its helper program all six first clicks timed out on this machine and none arrived. That says something about a slow virtual Mac, not about Peekaboo on a real one.
- Our case of a renaming at a random moment during the press is not the same test, so that row does not compare.

## Notes
- Windows-MCP shows its own consent window. It was left as shipped, on a throwaway machine: not answered and not turned off. By its manual it starts after ten seconds.
- Telemetry is switched off by each tool's own setting.
- Predictions made from the source before the runs held: Browser Use never sets off faults that wait for the pointer, and Terminator by number and Windows-MCP press the old place.
