# Can a few pixels beat a single crop?

**Use AX to locate the object. For a claim about its visible surface, prefer one authorized crop.** Our sparse probe looked reliable until a new pattern broke it. Then a moving stripe defeated even an exact area bound. A DOM watcher saw zero mutations.

## 1 • Static canvases

A named channel has one red and one blue distractor nearby. Which color occupies strictly more than half the target square? Return no answer on a tie. We rendered 56 paired layouts in offline headless Chromium, with randomized positions, 100/150/200 px sides, page theme, color assignment and execution order. Each pair shares a geometry. In 32 pairs the projected AX and DOM state is identical despite opposite correct answers. A deterministic solver restricted to those inputs cannot answer both members correctly.

The answer key comes from rectangle arithmetic before rendering. The target and viewport reads independently check the key. The first two arms read an explicit AX name suffix or a DOM declaration with AX fallback. Every visual arm receives the same target rectangle resolved via AX role and name, then the DOM content box. This isolates sensing after localization. A viewport arm receives the entire page and counts only target pixels.

| Sensor | Correct answers / 96 | Wrong including ties | Missed answers | Holds on 16 ties | Capture calls | Pixels returned | PNG bytes | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AX state | 24 | 8 | 64 | 16 | 0 | 0 | 0 | — |
| DOM or AX state | 40 | 8 | 48 | 16 | 0 | 0 | 0 | — |
| Center pixel | 67 | 45 | 0 | 0 | 112 | 112 | 9,744 | 32.8 |
| Five fixed lines | 72 | 8 | 16 | 16 | 446 | 66,750 | 48,383 | 131.2 |
| Five jittered lines | 80 | 0 | 16 | 16 | 448 | 67,100 | 48,597 | 132.8 |
| Area bound | 96 | 0 | 0 | 16 | 229 | 2,171,500 | 56,724 | 73.8 |
| Single target crop | 96 | 0 | 0 | 16 | 112 | 2,760,000 | 51,919 | 33.2 |
| Viewport | 96 | 0 | 0 | 16 | 112 | 46,592,000 | 517,007 | 44.5 |

Holds on ties count only the behavior. Missing evidence also produces a hold, so this column cannot establish that the solver recognized a tie. Each of seven families contributes 16 cases. Two give truthful declarations via AX or DOM. The others use shuffled tiles, a painted cover over 36% or 64% of a declared color, one-pixel bands, exact ties, or a majority by a single pixel above half. Both declaration readers fail on the larger covers. Both five-line probes miss every one-pixel majority. The fixed probe answers eight band cases incorrectly.

Line probes read at most one horizontal line per fifth of the target, from the center or a seeded random offset. They stop when one color exceeds half the five-line budget. This is an estimate. The area bound instead counts disjoint strips covering the middle 60%, upper 20%, then lower 20%. It stops only once one color exceeds half the **entire** target, so every unseen pixel could oppose the answer. For arbitrary binary images without further assumptions, a witness to a strict majority needs at least ⌊N/2⌋ + 1 distinct pixels of the same color in one frame.

The bound saved 21.3% of returned pixels versus one target crop. It also took 117 extra calls and 4,805 extra PNG bytes. One crop saved 94.1% of returned pixels versus a viewport.

## 2 • Challenge the apparent winner

After seeing zero jitter errors, we froze the probes and added a new stripe family. Ten-row cycles have six rows of the leading color and four of its opponent, with a randomized phase. We inverted each of eight layouts to form 16 renders. **Jitter answered 10 of 16 incorrectly**, representing five failed layouts. Fixed lines failed six renders. The area bound got all 16 right but used every target pixel and 48 calls. Single crops used the same 535,000 pixels in 16 calls. This is a deliberately chosen follow-up, with no claim about error prevalence.

## 3 • Break the area proof

A minority stripe fills 40% of the target, first inside the middle strip and then at the top. The harness moves it immediately before the second clip. Both complete frames have the same 60% winner. The first strip sees the whole 40% minority. The next sees another 20% from a different frame. Together they falsely certify the minority.

All eight static controls and all 16 before/after crops agreed with the arithmetic. **All eight moving reads were wrong.** The AX state, DOM declaration and rectangle stayed fixed. A subtree mutation observer covering children, attributes and text recorded no changes. The redraw is deliberately synchronized, so this establishes a possible failure, with no estimate of natural frequency.

**Routing consequence.** Bind accumulated pixels to a provider-guaranteed immutable frame and stable coordinate transform. Unchanged node IDs, mutation counters and geometry cannot supply that guarantee. Without it, request one permitted region in one frame or hold. A pinned frame still needs authorization for everything actually captured and a freshness check before consequential action. Sparse color cues can direct the next question. They grant no permission and establish no action outcome.

## Reproduce

Use Python 3.12.14, Playwright 1.62.0, Pillow 13.0.0 and Chromium 156.0.8078.79 to match this run. Each runner accepts `--chromium /path/to/chromium` and defaults to `/usr/bin/chromium`. Run here with those dependencies installed.

```sh
python3 -B check.py
python3 -B sense.py > repeat.json
python3 -B holdout.py > repeat-stripes.json
python3 -B motion.py > repeat-motion.json
python3 -B check.py repeat.json repeat-stripes.json repeat-motion.json
```

[Main run](results.json), [new stripes](stripes.json) and [motion](motion.json) store each trial, truth, answer and ordered clips as `[x, y, width, height, PNG_bytes]`. Seeds start at 730211, 830211 and 930211. The standard-library checker audits recorded outcomes and counts. Rendering checks run separately in each runner.

The measurements count decoded clip area at device scale 1 and compressed PNG length returned by Chromium. Browser-internal capture extent, memory exposure and transport overhead remain unknown. Times include clip requests, decoding and counting, excluding localization and planning. Motion additionally includes the scripted redraw. Timings vary by host. These generated binary canvases test one predicate on known geometry. They measure neither typical app coverage nor native AX/UIA, OCR, model accuracy or general visual understanding.
