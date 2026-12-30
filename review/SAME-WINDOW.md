# Which document owns the next preview?

[Status](STATUS.md) · [Design](DESIGN.md) · [Study rules](../field/access/PLAN.md)

Use OS accessibility to identify the selected tab. Check the record key and action in the addressed application. Require an uninterrupted grant when a handoff invalidates the request. These checks answer three different questions.

## Linux results

All pages were fictional. An empty private D-Bus session saw one sandboxed headless Chromium application. Qt offscreen exposed none in the two-second probe. Each browser pair shared a window, verified by Chromium. No personal desktop, real account or physical input was involved.

[448 decisions](../field/access/results.json) covered 14 cases, two tab positions, two requested settings, two notification conditions and four routes. Each arm had 40 eligible previews and 72 required holds.

| Route | Correct previews | Correct holds | Unwanted jobs |
|---|---:|---:|---:|
| Playwright page | 40 | 48 | 24 |
| AT-SPI current tree | 38 | 45 | 26 |
| Tree with delivered signals when available | 39 | 51 | 19 |
| Tree with scripted takeover history | 38 | 62 | 9 |

The 78 unwanted jobs include 30 changed targets. Across all arms eight accepted presses had no observed delivery. Every one of the 155 valid previews moved field focus. No sibling receipt or draft content change appeared. The outside reader needed a median 223 bus calls for initial discovery in four processes and 67 for later checks. The median observed check took 41.35 ms. The page check took 26.86 ms. These durations exclude dispatch. The high-water marks of the Python observer and driver peaked at 22,752 and 27,816 KiB respectively, excluding Chromium.

**Harness calibration matters.** Both documents reported focus on all 448 pre-action samples. In [160 diagnostic samples](../field/access/calibration.json), requesting focus emulation off on blank tabs identified one correct focus in 20/20 content-only samples and 0/20 navigated samples. Reapplying after navigation matched 20/20 navigated samples. Visibility still could not distinguish the tabs.

**A delay cannot prove identity.** [90 timed reads](../field/access/watch.json) included 18 unavailable late readings. Chromium added memory information to the tab caption. In [42 longer observations](../field/access/later.json) the two-caption rule got 13 right, 27 unknown and two wrong. Following the previously bound tab and document got 36 right and six wrong. It caught all 12 switches and navigations. Every ID-only change still looked current at 500, 1,800 and 4,000 ms in both orders. The DOM recorded the new key. Browser AX role and name alone do not encode it.

**Joined result.** [112 additional jobs](../field/access/joined.json) rechecked both system scope and addressed page, with focus calibration after navigation. All 40 valid previews succeeded. With full notices the dual reader met 28/28 contracts. With notices dropped it met 24/28. Both brief tab and field departures went unseen in both orders. Adding the controller's scripted takeover counter met 56/56 including 20 valid previews. All 40 previews still moved field focus. The counter is an extra input. No physical OS guarantee, atomic delivery or native qualification follows.

## Reproduce

Run from the repository root, with assertions on. These checks use saved rows. The numbered and lettered JSONL files under trials, readings, later and rechecks are the input receipts.

~~~sh
d=field/access
python3 -B "$d/score.py" "$d/trials" | cmp - "$d/results.json"
python3 -B "$d/calibration.py" --check "$d/calibration.jsonl" | cmp - "$d/calibration.json"
python3 -B "$d/watch.py" --check "$d/readings" | cmp - "$d/watch.json"
python3 -B "$d/titles.py" --check "$d/later" | cmp - "$d/later.json"
python3 -B "$d/joined.py" --check "$d/rechecks" | cmp - "$d/joined.json"
~~~

Fresh runs need Linux, dbus-run-session, AT-SPI, system Python with Gio and PyQt5, Python with Playwright and sandboxed Chromium at /usr/bin/chromium. The original used Chromium 156.0.8078.79. Keep the workspace path short enough for UNIX sockets. Timing and captions can vary.

~~~sh
d=field/access
mkdir -p fresh-tabs/trials
python3 -B "$d/diagnostic.py"
for x in standard0 off1 standard1 off0; do
  python3 -B "$d/join.py" fresh-tabs/trials "${x%?}" "${x#${x%?}}"
done
python3 -B "$d/calibration.py" fresh-tabs/calibration.jsonl
python3 -B "$d/watch.py" fresh-tabs/readings
python3 -B "$d/reason.py"
python3 -B "$d/titles.py" fresh-tabs/later
python3 -B "$d/joined.py" fresh-tabs/rechecks
~~~

Use fresh-tabs for each receipt path in the first block to score regenerated data. Keep the source scripts under field/access.

## What if the record changes after the read?

[Experiment](../field/access/keycheck.py) · [54 local receipts](../field/access/keycheck.jsonl)

Requiring the current DOM key, label and enabled state alongside the accessibility reading retained all 12 valid recorded candidates and held the other 30, including six stale IDs. This retrospective check uses known cases. The two observations were taken at different times.

A new headless Chromium experiment changed a fictional record before or after the caller read it. Each of three policies had six permitted and twelve disallowed previews. All delivered the six permitted previews. A snapshot alone delivered nine unwanted previews. Checking the current key, name and enabled state inside the receiver reduced that to six. Matching the original revision and ownership as well delivered zero unwanted previews. All 54 final field checks found the editor focused.

The app itself supplied the revision and ownership counter and compared them in the same synchronous operation as recording the preview. This is a cooperating provider contract. A generic external click cannot assume it. The controls deliberately reuse the same ID across a replacement, a round trip and a handoff.

The initial harness failed its isolation assertion because replacing markup retained JavaScript state. Its results are excluded. Each scored case navigates to a fresh document before loading markup. Reproduce from the lab root with the same Chromium environment as above.

~~~sh
python3 -B field/access/keycheck.py --check
python3 -B field/access/keycheck.py > fresh-keys.jsonl
cmp fresh-keys.jsonl field/access/keycheck.jsonl
~~~

## Can the browser itself detect a handoff?

[44 observation pairs](../field/access/continuity.jsonl) · [Scorer](../field/access/continuity.py) · [Counts](../field/access/continuity.json)

With two creation orders, each setting covered eight allowed controls and fourteen interruptions. The reader had no scripted epoch. It observed focus, continuity of the original document and event types in that document. Navigation included a reload at the same URL. The input tests used synthetic typing and an End key in the existing field. No preview was dispatched. These are hypothetical admissions.

| Evidence at 100 ms | False allows / 14 default | False allows / 14 calibrated |
|---|---:|---:|
| Present focus and field | 12 | 10 |
| Also require original document listener | 10 | 8 |
| Also reject focus loss or visibility changes | 8 | 4 |
| Also reject keyboard, beforeinput and pointerdown events | 4 | 0 |

Every rule retained all eight controls in both settings. The default missed both one-way tab switches and both returns even with input history. Calibration requested focus emulation off after each load. Same-field input required a separate signal even then. A pointer listener was installed but pointer input was not exercised.

Use these notices to withdraw pending work. A page can fail to report events. Silence cannot supply a trusted grant. Bind observations to a document lifetime and retain an independent owner for foreground-only operations. Physical input, background OS changes and other harnesses remain unmeasured.

~~~sh
python3 -B field/access/continuity.py --check field/access/continuity.jsonl | cmp - field/access/continuity.json
python3 -B field/access/continuity.py fresh-continuity.jsonl
python3 -B field/access/continuity.py --check fresh-continuity.jsonl
~~~

## Simultaneous browser and Linux observations

[Paired readings](../field/access/paired.jsonl) · [Counts](../field/access/paired.json) · [Evidence grouping](../field/access/ambiguity.py)

One outside process watched the original tab and editing field via AT-SPI during the same 44 browser cases. Both feeds ultimately depend on Chromium. No perfect handoff counter was supplied. Each setting had eight permitted cases and 14 interruptions. All methods retained the eight permitted cases. These are hypothetical admissions on synthetic input, with no press or actual human interaction.

| Wrong admissions out of 14 | Default | Calibrated |
|---|---:|---:|
| Browser history | 4 | 0 |
| AT-SPI selection, field and notifications | 4 | 4 |
| Require both | 0 | 0 |
| Require both, omit AT-SPI events but keep current state | 2 | 0 |

The outside observer caught both one-way and both temporary tab switches missed by the default browser. Its focus and selection checks missed typing and End twice each. The page detected those. Events collected by the first flush gave the same classifications as including another 100 ms and a fresh tree read. The missing-events comparison removes notifications at scoring time. It does not claim the bus reported an outage.

**The cost of missing history.** Grouping by mode, position, page result and current system decision, each default return shared exactly the evidence of all four permitted cases in its position. Any deterministic policy using only those fields that holds both missed returns loses 8/8 valid defaults in this sample. More waiting or tuning a score on these same inputs cannot distinguish them. A known gap should invalidate uninterrupted grants. Resume with a fresh request. Without a reliable history source, do not offer an uninterrupted foreground guarantee. This conclusion applies to the recorded features only.

~~~sh
python3 -B field/access/paired.py --check field/access/paired.jsonl | cmp - field/access/paired.json
python3 -B field/access/ambiguity.py
python3 -B field/access/paired.py fresh-paired.jsonl
python3 -B field/access/paired.py --check fresh-paired.jsonl
~~~

## Does the browser remember a switch between reads?

Chromium 156.0.8078.79 exposed the active tab through the browser session's Target.getTargets filtered to tab, in embedderData.tabActive. Two offline tabs shared one window. We alternated which tab was home and moved away and back between reads. Every last sample showed home. The filtered Target.targetInfoChanged listener gave zero signals across 144 trials. A separate disposable extension attempt never produced a worker here. Its event coverage remains unmeasured.

| Delay after each sample | Schedule | Immediate return detected | 30 ms dwell | 180 ms dwell | Quiet false alarms |
|---|---|---:|---:|---:|---:|
|10 ms|8, 16, 24 ms start|6/6|6/6|6/6|0/6|
|100 ms|same|0/6|0/6|6/6|0/6|
|10 ms|eight offsets across delay|15/16|16/16|unmeasured|0/16|
|100 ms|same fractions|5/16|7/16|unmeasured|0/16|

The first schedule favored short delays. In the second, the switch started at nominal multiples of one eighth of the delay after the first observation. The client and switch shared an event loop. Calls take time, so an immediate return still has a measurable duration. Raw points bracket each read in microseconds, cuts bracket both switches and CPU is client process nanoseconds. These are timings on one loaded machine. No effect was dispatched. Treat a detected excursion as grounds to pause. If uninterrupted ownership matters, require independent continuity evidence or hand over.

Run from the root with the Linux dependencies of the paired study. Use new output names for collection.

```sh
d=field/access
python3 -B "$d/target_poll.py" fresh-poll.jsonl
python3 -B "$d/target_poll.py" fresh-phase.jsonl phase
python3 -B "$d/target_poll.py" --check "$d/target_poll.jsonl" | cmp - "$d/target_poll.json"
python3 -B "$d/target_poll.py" --check "$d/phase.jsonl" phase | cmp - "$d/phase.json"
```
