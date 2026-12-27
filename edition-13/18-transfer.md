# Does Save transfer to another editor?

Edition 10's Inkscape rule was written after seeing the destination's available commands. This study fixed three routes before inspecting the new targets. It separates one-click convenience from knowing where a write will land. We also exercised the tool server through an independently maintained client.

## Frozen rules

We selected Geany 2.0 and L3afpad 0.8.18.1.11 as unfamiliar editors and Mousepad 0.5.10 as an older build. Mousepad 0.6.3 served as the reference. We used the same English UI and temporary X11 setup across these GTK applications.

1. **Command.** Require one enabled, argument-free window action that normalizes to Save after removing the generic words file and document. Never choose Save As or Save All.
2. **Menu.** Find exactly one AT-SPI menu item named Save inside the launched process. Invoke its first action.
3. **Shortcut.** Send Ctrl+S in the disposable session. Treat this as a control condition. Do not silently fall back to it.

Each condition starts a new editor and replaces the contents of one scratch document with a single letter through keyboard input. This tests delivery of Save after foreground setup. A successful file contains the correct letter with or without a terminal newline. A second file must remain unchanged. A missing interface stops the relevant route. The trials use no inference, screen reading or image analysis.

## The setup failure matters

The [initial harness](lab/blind/setup.py) completed one reference case then encountered 35 window lookup errors. It read a trailing X11 property word as a window after the previous editor disappeared. The [corrected harness](lab/blind/trial.py) reads the first identifier only. We kept both [hashes](lab/blind/frozen.sha256) and the [failed run](lab/blind/setup.json). These are local records, not an independently timestamped preregistration.

In the [corrected run](lab/blind/runs.json), Geany did not reach a bound document in nine launches. Its resources had been extracted outside their expected location. We exposed the resource directory at its expected path in a private mount namespace. The [Geany rerun](lab/blind/geany.json) restricted the application list to that editor. The scoring and control selection remained identical. This makes the test a held-out check of the route rules with a disclosed setup repair.

| Application and build | Exported window action | AT-SPI menu | Ctrl+S with stable focus |
|---|---:|---:|---:|
| Mousepad 0.6.3 | 3/3 | 3/3 | 3/3 |
| Mousepad 0.5.10 | 3/3 | 3/3 | 3/3 |
| L3afpad | No usable export | 3/3 | 3/3 |
| Geany with resource mount | No usable export | 3/3 | 3/3 |

No usable export means this client could not obtain the required GTK window action group. Another command interface could exist. No saved handle, trust decision or learned app-specific recipe was transferred. Two versions ran separately. This does not test a live upgrade.

## Challenge the two apparent winners

We then staged a second, dirty Mousepad document and made it foreground between resolving the original target and issuing Save. We verified the new buffer contained q while both files still held their original bytes. We compared three routes using three new trials in each unfamiliar editor. See the [challenge runner](lab/blind/race.py) and [two-file evidence](lab/blind/race.json).

| Route | Intended file only | Second file changed | No dispatch |
|---|---:|---:|---:|
| Shortcut despite changed focus | 0 | 6 | 0 |
| Shortcut gated on fresh focus | 0 | 0 | 6 |
| Original editor's accessible menu item | 6 | 0 | 0 |

The second window remained active at the final check in all six menu trials. We sampled focus before and after. No claim about momentary focus changes follows. These are independent processes with one document per editor. A retained Save handle inside a tabbed editor can still follow the selected tab, as [the earlier experiment](12-experiments.md) showed.

**D46.** Record the command recipient as well as the available input method. If only the foreground changed, reconsider an independently addressed route before asking for takeover. Require a fresh grant and subject check as applicable. If the effective document can change after validation, hold the write. A different input method is eligible only before any possible delivery or after conclusive reconciliation.

## A real client outside the implementation

The [SDK probe](lab/blind/sdk_probe.py) used the official Python MCP package 1.30.0. It negotiated protocol 2025-06-18 and received all seven generated names. It read, changed and restored three preferences, verified the staged file and received a tool error on another Save. The [recorded calls](lab/blind/sdk.json) include the returned values. The client driver was written for this experiment. The transport and client implementation are the published SDK. This checks one client and one version, without establishing universal harness compatibility or restart-safe accounting.

## What remains unresolved

The English label Save and the direct action rule were supplied by the experimenter. Without an explicit subject or an independently enforced guarantee, two tabs can expose indistinguishable control observations but affect different documents. A larger planner cannot infer which tab another actor will select after a check. The next discriminating evidence is a document-bound operation, a verified exclusive context or authoritative target-side status. Current results are limited to Linux GTK applications. Mac AX, Windows UIA, multilingual controls, natural workload coverage and the paired fault campaign remain unqualified.

[Environment, commands and reproduction limits](lab/blind/README.md)

