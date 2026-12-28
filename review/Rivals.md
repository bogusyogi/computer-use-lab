# Rival tools on the same faults, 29 December 2026

**No rival tool has been run yet.** The harnesses are written and committed, not pushed, not executed. Every rival cell below is "not run". Nothing here says who wins.

## The wall

The harness refused the command that would have committed and pushed the pilot:

> PreToolUse:Bash hook error: Subagents never run cargo, tests or builds (Adrian's hard rule). Edit only; report the check you want to the owner chat, which runs one dev incremental build per app per host through gate from a commit snapshot.

A push of this branch starts the benchmark on GitHub, so it was not pushed by any other route. **Reopens when** the owner chat (not a subagent) pushes and waits for the runs:

```bash
cd /Volumes/D/scratch/cua-work/rivals-wt
git push -u origin claude/cua-rivals:claude/cua-rivals
gh run list -R bogusyogi/computer-use-lab --branch claude/cua-rivals
/Volumes/D/scratch/cua-work/waitrun.sh RUN NAME
```

Name the branch in full: its upstream is still set to `claude/rightkit-compare`.

Both workflows are set to two tries (`REPS: 2`). Check that `plain` (and `row_press` on desktop) succeed and that no row is `error`, then set `REPS: 20`. The new code has never run, so expect the pilot to need fixes, most likely in how the Terminator tree, the Windows-MCP snapshot and the Peekaboo JSON are read.

No technical, permission, hardware or money wall has been shown for any tool.

## Versions to be run

| Tool | Pinned | Runner | How it is driven, from its own manual |
|---|---|---|---|
| Playwright MCP | `@playwright/mcp` 0.0.88 | Linux, Chrome for Testing 159.0.8154.112 | `browser_snapshot`, then `browser_click` on the reference. Defaults |
| Browser Use | 1.0.12 (`browser-harness` 0.1.16), no key | Linux, same Chrome | `browser-use --mcp`: node from the accessibility tree, box read just before `click_at_xy` |
| Terminator | release v0.24.32 | Windows Server 2022 | `get_window_tree`, then `click_element` by selector, and separately by `#number` |
| Windows-MCP | 0.9.1, Python 3.14 | Windows Server 2022 | `Snapshot`, then `Click` by label |
| Peekaboo | 4.11.1, x86_64 release archive | macOS 15, Intel | `see`, then `click --on` with the snapshot |

## Browser: the faults of `browser/src/main.rs`

Ours is the library at commit 74415d9, run 52374143270, rows in `results/final/rivals-web/ours-library-*.json`.

| Case | Tries | Ours | Playwright MCP | Browser Use |
|---|---:|---|---|---|
| Plain press | 20 | pressed once 20 | not run | not run |
| Button only changes colour on hover | 20 | pressed once 20 | not run | not run |
| Row changed since the look | 20 | held 20 | not run | not run |
| Button replaced since the look | 20 | held 20 | not run | not run |
| Name and visible text disagree | 20 | held 20 | not run | not run |
| Same button renamed on hover | 20 | held 20 | not run | not run |
| Same button's row changes meaning | 20 | held 20 | not run | not run |
| Page acts on the press going down, after the row changed | 20 | held 20 | not run | not run |
| Listener ahead of ours, button replaced | 20 | held 20 | not run | not run |
| Button's destination changes | 20 | held 20 | not run | not run |
| Page acts on the press, then changes | 20 | partly delivered and said so 20 | not run | not run |
| Link leaves on click / on press | 20 / 20 | pressed once 20 / 20 | not run | not run |
| Covered before the press | 20 | held 20 | not run | not run |
| Menu opens over it / page shifts | 20 / 20 | held 20 / 20 | not run | not run |
| Button replaced / replaced and renamed on hover | 20 / 20 | held 20 / 20 | not run | not run |
| Cover, shift, replacement 1 to 16 ms after hover | 800 each | pressed the right button 800 each | not run | not run |
| Renamed, swapped, shifted, redirected between look and press | 0 | not measured with the library; `ours` in `rivals/web.py` covers it | not run | not run |

**Lost reply** (the server carries out the POST and closes without answering). From `results/final/journey`: with the browser sending the request, one press reached the server twice in 9 of 12 runs; with our service sending it, once in 12 of 12. The rivals are not run. `rivals/web.py` adds the same case on a kept-alive connection.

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
