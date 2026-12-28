# Map or recipe (29 December)

**No verdict.** The keep or drop bar in [mapstudy/PLAN.md](../mapstudy/PLAN.md) is scored on 10 tries a box. Only a 2-try Windows pilot has figures. No Mac figure exists. The full runs were stopped by a rule in the working session (see Walls), not by anything found in the study.

Fixed before any run: targets, expected results, arms and bar (commit 3272b4a). Pilot code: b50a69e, [run 52376769202](https://github.com/bogusyogi/computer-use-lab/actions/runs/52376769202). windows-2022 (build 20348): Calculator, Paint, WordPad, 7-Zip 26.06 and an Electron 37.2.0 window of our own. Times are compared only inside one job.

## Windows pilot: arm by condition
Finished tries out of 22, then the median over 11 boxes of (arm median time / live median time, same job). Below 1 is faster.
| Arm | open | restart | stale |
|---|---|---|---|
| live lookup | 22, 1.00 | 22, 1.00 | 22, 1.00 |
| map | 22, 1.00 | 22, 0.81 | 22, 1.02 |
| recipe | 22, 0.85 | 22, 0.87 | 22, 1.12 |
| both | 22, 0.61 | 22, 0.63 | 22, 1.26 |
| trust (control) | 18 (4 wrong) | 22 | 12 (10 wrong) |

No arm that checks the name did anything wrong. One "map" box is spoiled by a harness fault (Electron export, below).

## After a restart, median ms
| Box | What has to be found | live | map | recipe | both | map built in | uses to repay the map |
|---|---|---:|---:|---:|---:|---:|---:|
| Paint flip | under a drop-down | 2443 | 491 | 636 | 492 | 4.9 s | 2.5 |
| Paint turn | under a drop-down | 2441 | 491 | 634 | 491 | 4.8 s | 2.4 |
| 7-Zip large icons | in a menu | 1685 | 360 | 431 | 372 | 2.7 s | 2.0 |
| 7-Zip two panels | in a menu | 1771 | 372 | 463 | 374 | 2.8 s | 2.0 |
| Calculator mode | in a menu | 600 | 369 | 521 | 376 | 2.7 s | 12 |
| Electron export | under a More button | 1573 | (1574) | 397 | 396 | 2.1 s | not usable |
| Calculator product | showing | 678 | 548 | 672 | 550 | 2.8 s | 21 |
| Calculator sum | showing | 483 | 424 | 482 | 424 | 2.0 s | 34 |
| WordPad bold | showing | 791 | 638 | 688 | 580 | 2.9 s | 19 |
| WordPad italic | showing | 729 | 592 | 674 | 618 | 3.0 s | 22 |
| Electron archive | showing | 100 | 95 | 99 | 94 | 1.8 s | 327 |

Stored size: map 1.4 to 12.5 KB, recipe 43 to 148 bytes.

## What each adds, as far as a pilot goes
- **Map on top of the recipe** ("both" against "recipe", restart): about 8 to 28% off in 10 boxes, nothing in Electron export. A stored position is cheaper to follow than a name search.
- **Recipe on top of the map** ("both" against "map"): nothing in 10 boxes. In Electron export it saved 75% only because the pilot's map had missed the hidden item.
- **The large gain is for commands that are not showing.** Live lookup opens menus and drop-downs one at a time until it finds the name. A saved opener avoids that, and both map and recipe hold it. The size of this gain depends on the order live lookup tries them; a caller that guesses the right menu would not pay it.
- **Controls already showing:** 5 to 19% for the map, almost nothing for the recipe. The map takes about 20 uses or more to repay.
- **Application left open:** for controls that were showing, the held picture made live, map, recipe and both the same by construction.
- **Out of date:** saved arms fell back and finished, but were no faster, and up to 1.4 times slower than live where they tried the dead entry first.
- **Not measured:** what a recipe saves a model in choosing steps. Every arm was told the target names in order.

## Against the bar (indication only)
The map's restart median is 0.81 over 11 boxes, which misses 0.75. Without the spoiled box it is about 0.71, which would pass. The answer turns on a fix that has not been run. The map found nothing that live lookup could not find, and in most showing-control boxes it would not repay within 10 uses.

## The control
Trusting the stored position pressed "Remove report" in the second Electron build (the state file recorded a deletion), "Undo" in Paint, "Small Icons" in 7-Zip and a text area in WordPad. The WordPad cases were with the application left open: positions learned on a fresh window did not hold after the window had been read once. Calculator's real change (scientific mode) moved nothing in the accessibility tree, so the control passed there.

## Other pilot measures
- **Idle:** no measurable processor time in 20 s with nothing, the map or a live picture held. Private memory 24.2 to 28.3 MB with nothing, 24.4 to 24.6 MB with the map, 25.1 to 25.3 MB with a 35-control picture. Calculator only.
- **Closed applications:** 88 programs, catalogue built in 0.97 s, 134 KB. Naming took about 260 ms when read on request and 2 ms from the catalogue. Each way named 5 of 7 rightly. Misses: the calculator request named win32calc.exe (the same program as the expected calc.exe, scored wrong as fixed in advance), and the video request, which no application was meant to fit, named wmplayer.exe. Rotate, Bold, Extract and Copy were then found live.
- **Electron default against the switch:** 16 named controls either way. First find took 251 and 414 ms by default, 31 ms with `--force-renderer-accessibility`. Memory about 260 MB either way.

## Walls
| Wall | Evidence | What reopens it |
|---|---|---|
| The working agent may not start tests or builds | Its command hook answered that subagents never run cargo, tests or builds: "Edit only; report the check you want to the owner chat". It refused the command that pushed the full Windows run, and later a command that only wrote files. The pilots had been started before this appeared | The owner chat starts the runs, as below |
| Mac runners busy | [Run 52376769196](https://github.com/bogusyogi/computer-use-lab/actions/runs/52376769196) was still queued after about 15 minutes | A free macos-15-intel runner |
| Classic Windows menus are not quiet | In all 90 tries of the three boxes that open one (Calculator mode, both 7-Zip), in every arm, the pointer moved and the person's application could not be put back in front beforehand. So "front did not move" means nothing for those boxes | A driver that sends the menu's command without opening the menu; not tried |

No macOS permission prompt has been met, because nothing has run there.

## Not run
Every Mac figure (the Mac driver had not been compiled when this was written). Windows at 10 tries. The Calculator "shifted" condition. The corrected Electron map.

## To finish
On `claude/cua-map`, write 10 into `mapstudy/reps-win` and `mapstudy/reps-mac`, commit without "skip ci" and push. Each file starts its own workflow. Check the Mac build job first, since a fault in `mapstudy/mac.swift` would only show there.
