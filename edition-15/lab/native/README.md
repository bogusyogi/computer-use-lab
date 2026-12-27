# Which document does Save affect?

**The text widget has a document identity. The Save button follows the active tab.** A correct buffer read and a successful AT-SPI action reply can coexist with a write to the wrong file.

## Experiment

Each trial launches a new Mousepad process with its own temporary home, two UTF-8 files and two modified buffers. AT-SPI resolves each text widget under its tab and binds the application bus name to the launched process ID. The harness edits the inactive first tab and the active second tab through `EditableText.SetTextContents`. Both buffers must match and both files must still contain their original bytes. Then it selects the first tab, verifies the buffers and tests the same toolbar Save button under six schedules.

The sibling tab holds a different draft. A wrong save commits that draft to its own file. It does **not** copy the target text to the sibling. All edits, tab switches and button presses use AT-SPI on a private Xorg dummy display with a private D-Bus session. No pixels, keyboard events, mouse coordinates or planner are involved.

| Schedule | Trials | Save returned true | Target saved | Sibling file changed |
|---|---:|---:|---:|---:|
| Stable selection | 6 | 6 | 6 | 0 |
| Switch before Save, skip check | 6 | 6 | 0 | 6 |
| Switch before check, hold on mismatch | 6 | 0 | 0 | 0 |
| Switch after check, before Save | 6 | 6 | 0 | 6 |
| Request switch immediately after Save returns | 6 | 6 | 6 | 0 |
| Switch before check, permit explicit reselection and recheck | 6 | 6 | 6 | 0 |

All six holds skipped the call. The other 30 calls returned true. Both text buffers still matched in all 36 trials. For each schedule we used six strings spanning ASCII, decomposed accents, Devanagari, CJK, Arabic and emoji. Each trial included a distinct numeric suffix. The harness reads both files directly after a 450 ms wait, checks the buffers again and reads the files after terminating the private process.

## A second effect during cleanup

The private Mousepad profile contained zero matching `autosave-*` files at the pre-termination sample. After the harness terminated the processes, it contained 42 across the 36 homes. Each file included one unsaved draft. The six holds left both original documents unchanged, yet after termination each private profile held both drafts in recovery files. The harness removes its temporary homes at the end. This is a before-and-after observation under the test shutdown procedure. It does not establish what happens on normal exit or at longer autosave intervals. Include app recovery storage in the data boundary for disposable sessions.

## Can we remove the race by changing the window layout?

We repeated the switch between the last check and Save in 18 additional trials under a private xfwm4 window manager. Each of six pairs of dirty documents ran once per layout. The initial files and desired contents matched across layouts. The trial order was shuffled.

| Layout | Save returned true | Target saved | Sibling file changed |
|---|---:|---:|---:|
| Two tabs in one window | 6/6 | 0/6 | 6/6 |
| One document per window, one process | 6/6 | 6/6 | 0/6 |
| One document per process, separate homes | 6/6 | 6/6 | 0/6 |

Before the switch, the target window was active. The harness selected the sibling tab when applicable and called AT-SPI `Component.GrabFocus` on the sibling text widget. It confirmed the selected page, the active window through `_NET_ACTIVE_WINDOW` and the X keyboard focus through `XGetInputFocus`, checking child window ancestry. It then invoked the original target window's toolbar Save handle directly. The same-window layout has one shared Save handle.

In all 12 separate-window trials the sibling window held keyboard focus before dispatch, at the first sample after the reply and after a further 450 ms. Both client windows reported focus events during setup in all 12. Neither reported any during the measured Save interval. The harness verified the two files after the wait and after process termination. It also verified both text buffers. These observations cover foreground activation and top-level window focus, with no measurement of pointer motion, clipboard contents, internal widget focus or other interference.

**A single-document window was sufficient for this Mousepad command in the tested schedules.** An additional process supplied no observed improvement on this outcome. A tab change and a window change exercise different selection mechanisms. This result supports testing which container owns each command. It does not establish that a window is always a safe boundary or prevent another tab from opening in that window. The setup deliberately brings each window forward to create the disturbance. Only the subsequent Save is tested as a background action.

## Design consequence

Keep the addressed control, its effective subject and the evidence of persistence separate. A selection check caught the early switches. A forced switch in the gap after the last check defeated it. For consequential writes, prefer an operation that binds the destination at execution or isolate the subject so another document cannot become the destination. If neither is possible, hand over before dispatch. A focus lease only helps if it actually excludes every competing switch. Reselection itself needs permission. After an ambiguous dispatch, reconcile the target and possible collateral effects before considering another write.

These are forced schedules in a single native app. They demonstrate a possible failure and give no estimate of its natural incidence. The test checks visible file contents rather than crash durability. A clean run in the post-reply schedule establishes no general timing guarantee. This experiment does not qualify macOS AX, Windows UIA or other Linux providers.

## Reproduce

Use an unprivileged disposable Debian Linux environment with Xorg dummy support, xauth, xdpyinfo, dbus-run-session, AT-SPI, Mousepad and system Python with PyGObject. See [recorded package versions and trial data](results.json). Run from this directory.

```sh
/usr/bin/python3 -B run.py --output rerun.json
```

The script starts its own display and creates synthetic documents in a temporary directory. Its launch environment excludes the caller's display, accessibility and session bus settings. It terminates only processes it launched. A failed setup stops the run. The `guard_selection` field is zero for the target, one for the sibling and null when skipped. A null `save_reply` records a held action.

For the layout experiment, also install xfwm4, libX11, xprop and xwininfo. Run the [isolation study](isolation_study.py) through the launcher. The [18 measured rows](isolation-results.json) include the process and window identifiers, focus samples, event lists and file contents. `sibling_window_active_after` counts distinct sibling windows only, so the field is zero by construction for the shared-window trial.

```sh
/usr/bin/python3 -B run.py --isolation --output isolation-rerun.json
```
