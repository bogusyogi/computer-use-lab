# Map or recipe: what was fixed before looking

Committed before any study run and before any application's accessibility tree was read. Target names come from general knowledge of these applications. A name that turns out wrong is reported as "not found", not replaced.
Machine readable form: [targets.json](targets.json).

## Arms
Same driver, tasks, checks, person's application and time limit (20 s a task). One job holds all arms for its box, in shuffled order.
| Arm | What it has beyond the live application |
|---|---|
| live | Nothing on disk. It finds each target by name. While an application stays open it keeps what it has read and checks the name before using it. Where a target is not showing, it opens menus and drop-downs one at a time until it finds it |
| map | A stored map: for each control, its name, kind, the controls that must be opened to show it, and its position. No steps. A stored position is used only if the live name matches; otherwise it looks as "live" does |
| recipe | A stored recipe: for each task, the names and kinds of the controls operated, in order, including openers. No positions. Each is found by name in what is showing |
| both | The recipe's steps, each located through the map |
| trust (control) | The map's positions, with no look at the live name. It must go wrong where something moved |
Every arm is told the task's target names in order. So this study does not measure what a recipe saves a model in choosing steps.
Map and recipe are learned in a setup pass in the same job, from an instance that is then closed. The setup pass is timed and its files sized.

## Conditions
- **open**: the application is running and has been looked at once before the request.
- **restart**: the application was closed and started again; nothing was read from this instance.
- **stale**: restart, and what was saved is out of date. Real change where one exists (Calculator: learned in standard mode, then left in scientific mode. The Electron fixture: a second build with controls moved and one renamed). Otherwise simulated, and labelled so: every stored position shifted by one place; in the recipe the first stored name of the task, and in the map that same name when the task has more than one step, replaced by a label that no longer exists (a one-step task keeps its map name, or the trust control would have nothing to trust).

## Measures
Outcome per try, decided from the application's own file or settings: finished; wrong (something changed that was not asked for, or a different result); refused (stopped on purpose); not found. Time from the request to the confirmed result. Setup time, stored bytes, uses needed to repay. Idle processor time and memory with nothing loaded, with the map loaded, and with a live picture held. Any change of the front application or the pointer during a try, sampled every few milliseconds.
2 tries a box to pilot, then 10 for the figures. Times are compared only inside one job.

## The bar, set before scoring
The map is **kept** on a system only if both hold:
1. Nothing lost: it finishes at least as many tries as "live" in every box, adds no wrong result and moves the front or pointer no more.
2. It gains: in the open or the restart condition, the median over boxes of (map median time / live median time, same job) is 0.75 or less; or it finishes a target in 8 or more of 10 tries where "live" manages 2 or fewer.
A speed gain also has to repay its setup within 10 uses. Refusals and failures never count as fast.
The same rule is applied to the recipe. What the map adds is "both" against "recipe"; what the recipe adds is "both" against "map".

## Closed applications
Name the application from information on disk alone, starting nothing, then start it and find a live control. Two ways: **live** reads the information when asked; **map** reads a catalogue built earlier. Naming rule, fixed now: an application scores 4 if it declares the file extension asked for, plus 1 for each request word found among its name, document type names and menu titles. The highest score wins; a top score under 2 means "no application", a tie means "ambiguous".

## Added after the Windows round, before any Mac run (29 December)
The bar above stays as it is. On Windows the whole gain came from commands that are not showing until something is opened. That split was seen in the results, so on Windows it is a finding and not a test. Predicted for the Mac, to be scored there:
1. Commands under a menu or drop-down: map median at or below 0.5 of live, in the open and the restart condition.
2. Controls already showing: map median above 0.75 of live.
3. For hidden commands the recipe alone, which is little more than the name of what to open, is within 0.1 of the map.
Which targets are hidden is decided by whether live lookup had to open something to find them ("explored"), not by hand.
