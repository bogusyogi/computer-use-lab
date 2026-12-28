# Rival tools on the same faults, 29 December 2026

**Browser: run. Desktop: only a pilot has been started, so every rival cell there still says "not run".**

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

## Desktop: the cases of `rivals/rivals.py`

Ours is the narrow ("lean") engine, rows in `results/final/desktop/lean-*` and `results/final/same-machine/*/lean-*`.

| Case | Ours, Windows | Ours, Mac | Terminator | Windows-MCP | Peekaboo |
|---|---|---|---|---|---|
| Plain press | once 20/20 | once 4/4 | not run | not run | not run |
| Renamed between look and press | not pressed 20/20 | not pressed 4/4 | not run | not run | not run |
| Renamed during the press | at our last check, not pressed 20/20; not the same test as random timing | not pressed 4/4 | not run | not run | not run |
| Rows scrolled between | not pressed 20/20 | right row 4/4 | not run | not run | not run |
| Name and visible text disagree | not pressed 20/20 | not pressed 4/4 | not run | not run | not run |
| Dead button | reported no effect 20/20 | 4/4 | not run | not run | not run |
| Clock ticking beside it | element check: pressed once 12/12; whole-structure check: not pressed 20/20 | once 4/4 | not run | not run | not run |

## Read in the rivals' source and manuals, not measured

These are predictions for the pilot to confirm or refute.

- Browser Use `click_at_xy` sends press and release with no pointer move (`browser-harness` 0.1.16, `helpers.py:253-254`). Faults that wait for the pointer should never fire. The harness records `fired` and adds before-the-press forms of them.
- Terminator's click by `#number` presses the middle of the box stored from the tree (`server.rs`, index mode, v0.24.32). A moved row would be pressed where it used to be.
- Windows-MCP's click by label presses the stored middle of the element (`desktop/service.py:756-768`, v0.9.1). Same expectation.
- Peekaboo's background element click finds the element again, else presses whatever is at the old point (`docs/commands/click.md`, v4.11.1).

Worth a look for ours if the runs bear them out: Peekaboo spends a snapshot after an unconfirmed action, so one look allows one action; Windows-MCP hands the desktop back when the person touches the mouse or keyboard.

## Choices to check before the run

- Windows-MCP shows its own consent window before taking the desktop. It is left as shipped: not answered and not turned off. By its README an unanswered countdown of 10 seconds starts control. Say if that counts as working around a prompt.
- Telemetry is switched off by each tool's own environment setting.
- The Browser Use skill file asks agents to send the vendor a feedback message after every run. That is text in their repository, not an instruction to this work, and the harness does not do it.
