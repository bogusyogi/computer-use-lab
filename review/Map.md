> [Later analysis of setup cost, discovery effects and conditional app launches](MAP-COST.md) qualifies the original conclusions.

# Map or recipe (29 December)

## Verdict on Windows, 10 tries a box
**The saved map does not meet the bar as a general feature. What earns its place is much smaller: remembering which menu or drop-down holds a hidden command.** The Mac has not run.

Run 52379395630, windows-2022: Calculator, Paint, WordPad, 7-Zip and an Electron window of our own. 11 boxes, 110 tries per arm and condition. Rows in `results/final/mapstudy/windows`, scored by `mapstudy/score.py`. Times are medians over boxes of arm / live in the same job.

| Arm | open | restart | out of date | wrong |
|---|---:|---:|---:|---:|
| live lookup | 1.00 | 1.00 | 1.00 | 0 |
| map | 0.63 | 0.78 | 1.07 | 0 |
| recipe | 0.86 | 0.93 | 1.01 | 0 |
| both | 0.61 | 0.78 | 1.12 | 0 |
| trust, no name check (control) | | | | 110 of 360 |

Every arm that checks the live name finished all its tries, also with out-of-date data.

**Against the bar, as worded beforehand**
- Nothing lost, nothing wrong: met.
- Fast enough (0.75 or less): met with the application open (0.63), missed after a restart (0.78).
- Moves the pointer no more than live: missed by one try with the application open (30 against 29). A classic Windows menu moves it in every arm, so this is more likely chance than the map.
- Repays its setup within 10 uses: in 5 of 11 boxes. In the others 14 uses to never.

**Where the gain is** (split made after seeing the results)
| | map, open | recipe, open | map, restart | recipe, restart |
|---|---:|---:|---:|---:|
| 6 commands under a menu or drop-down | 0.21 | 0.25 | 0.22 | 0.26 |
| 5 controls already showing | 1.00 | 1.00 | 0.89 | 1.00 |

- For hidden commands both save about three quarters. The map takes 3 to 20 KB and up to 7 s to build; the recipe 43 to 148 bytes.
- So the thing to keep is the opener's name. That is tested on the Mac as a prediction written down first (PLAN.md).
- The size of the gain depends on live lookup opening menus one at a time. A caller that guesses the right menu pays less.
- Out of date, saved data costs 1 to 12% and does no harm, because the name is checked. Without the check it did the wrong thing in 110 of 360.

**Closed applications:** 88 programs named from system information alone, starting nothing. 50 of 70 requests right either way; 248 ms read on request, 2 ms from a stored list. The control was then found in 40 of 40. Both kinds of miss repeat: Calculator's real program was named instead of its launcher (scored wrong, as fixed beforehand), and a video request that no application was meant to fit got Media Player.

**Electron:** 16 named controls with or without the accessibility switch, 10 of 10. First find 264 ms by default, 35 ms with it.

**Idle:** no measurable processor time in 20 s, and under 1 MB for holding the map or a live picture. Calculator only.

# Verdict on the Mac, 10 tries a box
**No case for a saved map either, and one thing that must never be built: searching by pressing.**

Run 52385789147, macos-15-intel: Activity Monitor, Digital Colour Meter, Disk Utility, Script Editor and the Electron window. Rows in `results/final/mapstudy/mac`. Seven of ten boxes worked. Three failed for every arm, plain live lookup included, so they say nothing about the map.

**Searching pressed Archive and Delete.** In the Electron window, live lookup opened whatever called itself a closed drop-down, to look inside. On the Mac, Chromium reports ordinary buttons as closed too. So the search, and building the map, pressed Open, Archive and Delete, twice each, in every arm. On Windows opening is an action of its own, and nothing of the kind happened in 110 tries. Rule: a search may open a menu, and never press a control to find out what it is.

| 7 boxes that worked | open | restart | out of date |
|---|---:|---:|---:|
| finished, live and every arm that checks the name | 70 of 70 | 70 of 70 | 70 of 70 |

After a restart the map took 0.41 of live lookup's time over those seven, which is under the bar of 0.75. With the application open it was no faster (1.08). But six of the seven boxes save about 10 to 70 ms and need 48 uses or more to repay the setup; the seventh, a command three menus deep in Activity Monitor, went from 3,179 to 58 ms and repays at once. So the bar is met on speed and missed on repaying within 10 uses, in six of seven.

**The prediction written down before this round**
1. Hidden commands at or below 0.5: **not tested.** On the Mac closed menus can be read without opening them, so only the Electron box had a hidden command, and that box failed.
2. Controls already showing above 0.75: held with the application open, **wrong after a restart** (0.41).
3. Recipe within 0.1 of the map for hidden commands: not tested. For the rest after a restart it was 0.51 against 0.41.

**Script Editor, 2 boxes:** Select All, Delete or Paste, Save were pressed and nothing changed, in every arm. The same recipe had worked once while learning. The person's application was in front during the tries and not while learning, so these commands may do nothing in a background application. Not checked.

**Electron:** without the accessibility switch **nothing** was readable, 0 of 10. With it, 10 of 10. On Windows both worked.

**Closed applications:** 30 of 70 requests named rightly, 40 refused, none wrong. Read on request 7.7 s, from a stored list 0.28 s. The control was then found in 10 of 30.

**Focus and pointer:** neither moved in any try. **Idle:** at most 0.2 ms of processor time in 20 s and under 1 MB for the map.

# What to build
1. Live lookup by name, always checked at the press. No general saved map.
2. Remember, for a command that took long to find, the names on the way to it. A few dozen bytes, checked by name each time.
3. Never press anything to find out what it opens. Use a menu's own list, or an open action the system offers for that.
4. A stored list of installed applications and what they open: 2 ms against 248 ms on Windows, 0.28 s against 7.7 s on the Mac.
5. Electron applications on the Mac need the accessibility switch.

# The pilot, 2 tries a box, replaced by the above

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
Every Mac figure. The Mac driver typechecks and has not been run.

## To finish
On `claude/cua-map`, write 10 into `mapstudy/reps-mac`, commit without "skip ci" and push. Check the Mac build job first.
