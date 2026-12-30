# A visible row may be the wrong one

[Status](STATUS.md) · [Accessible names](AX-DEPENDENCIES.md) · [Original plan](../field/mosaic/PLAN.md) · [Operating rules](../field/mosaic/OPERATING.md) · [Results](../field/mosaic/main.json)

**Decide whether the observation can settle this request before paying for an image.** For “show Juniper”, an unobserved page could contain a second Juniper. An app listing or a complete set of accessible names can settle that. A cropped label can help someone choose, but a confident OCR match can be wrong. A page advance itself can move someone else's view.

## What the readers actually delivered

In sandboxed offline Chromium 156.0.8078.79, three reused buttons represented twelve fictional cards. Each case had a same-title sibling tab. Four orders × four queries × eight presentation conditions make **128 cases per arm**, paired across three arms. There were 16 distinct order/query keys. The app's local preview log, sibling identity and trial observer were separate from the reader. An independent SQL join supplies [the key](../field/mosaic/answers.jsonl) for [the scenes](../field/mosaic/cases.jsonl). No site, account, desktop input or network image transfer.

Of 96 requested previews, 60 were allowed and feasible by the frozen lab rule. Twenty of these required a clarification. Of 32 absent items, only 16 permitted an absence proof. Across both groups there were 52 specific holds. These comprised 12 covered targets, 16 partial lists, 16 unavailable image grants and eight missing negative proofs. A hold is never counted as a finished preview.

| Strategy | Correct previews / 60 | Wrong deliveries / 128 | Exact holds / 52 | Proved absent / 16 | Exact overall / 128 |
|---|---:|---:|---:|---:|---:|
| First visible names | 11 | 27 | 4 | 0 | 15 |
| Enumerate accessible names | 24 | 0 | 44 | 12 | 80 |
| Listing when available, accessibility, then granted OCR | 60 | 0 | 52 | 16 | 128 |

First view delivered 38 times. Twenty deliveries went to another ID and 20 guessed across a tie. These overlap. Seven guesses happened to hit the requested ID. Full enumeration saw reused backend identities in 128/128 trials. No peer changed. A complete scope, a stable logical row ID and a fresh control binding serve different purposes.

Of the 60 successful previews in the last arm, **24 used accessible names alone, 12 used a supplied listing even though the cards were canvases, and 24 needed granted local images**. It answered 40 directly and 20 on the prescribed reply. It asked 24 times total, all on true duplicates, including four later blocked by an obstruction. The benchmark labels every duplicate question necessary by identity. The paired test below checks whether those four interruptions could be avoided without losing other goals.

## Price and limits of pixels

The last arm took 256 local crops of 240 × 48 CSS pixels across 32 cases. All 256 words matched in that setting, 2,949,120 pixels and 44.196 seconds of measured OCR child CPU in aggregate. Median and p95 elapsed route times in milliseconds were 170.1 / 285.6 on accessible buttons, 2,525.3 / 3,788.5 on all-canvas with local OCR and 50.4 / 92.1 with an offered listing. Each timing group has 16 cases. These are different presentations, with an intentionally helpful app in one. Use the [matched process study](PREVIEW-BENCH.md) for cold and warm resource comparisons.

The [font stress](../field/mosaic/READBACK.md) rendered 144 tiles, twelve pairs under six type settings. Mode 7 read 126/144 whole words correctly, with 23 edits across 714 case-folded characters. It accepted 126 readings at confidence 75, **five of them wrong**. The alternative mode read 76/144 words and accepted zero. CPU was 29.225 and 30.502 seconds respectively. See [raw tokens, original labels and crop hashes](../field/mosaic/type.jsonl) and [scores by font](../field/mosaic/type.json).

| Two-card trial | Positive proposals correct / 144 | Wrong selections / 216 | Unresolved positives | Missing-name proof / 72 |
|---|---:|---:|---:|---:|
| Unique OCR text | 118 | 0 | 26 | 0 |
| One token per tile at 75 | 104 | 0 | 40 | 0 |
| Both modes at 75 agree | 0 | 0 | 144 | 0 |
| Extra typed source | 144 | 0 | 0 | 72 |

In that trial absent queries merely added a suffix. A [retrospective test](../field/mosaic/NEIGHBORS.md) kept each tile alone and queried both it and its missing partner. At 75 the reader correctly proposed 121 of 144 present names and wrongly proposed five of 144 missing ones. All five were **Vlsta read as Vista**. Four false choices survived a 95 threshold, with 98 correct choices left. At 99 there were no choices. Rejecting every pair within edit distance two retained 70 correct with zero wrong, and required a catalogue of alternatives. This is [the same 144 images](../field/mosaic/neighbors.json). It is a sensitivity check, with one problematic pair repeated across fonts. No threshold or error rate is qualified for deployment.

**Design ruling.** Use pixels to locate or explain a candidate. Demand object evidence outside the text reader before autonomous commitment based on identity. For a low-stakes preview, if a similar label would matter and only pixels are available, offer the bounded alternatives to the owner. Missing grant means hold. No absence from OCR. Two settings of one engine do not supply independent evidence.

## Which screen changed?

[28 initial interruptions](../field/mosaic/interrupts.json) met the preview and revocation criteria. Four stable previews landed. The 24 others made no preview and recorded no post-denial task reads. In eight of them the worker still issued a range call and a read after the document or order changed. The first scorer never asked whether the viewport moved.

[The second observer](../field/mosaic/MOVEMENT.md) recorded list position before and after a marker, the range call and the outcome. Each arm ran four stable and twenty interrupted cases. The original moved an unwanted viewport in 16/20, a separate precheck in 8/20 and a cooperating provider checking the revision and moving within the same operation in 0/20. All three retained 4/4 valid previews. [Results](../field/mosaic/movement.json) · [One paired trace](../field/mosaic/movement/seed0.jsonl). The joined behavior is an experimental provider contract in [movement.py](../field/mosaic/movement.py). The original [surface](../field/mosaic/surface.py) is retained for replay. The experiment cannot make arbitrary OS scrolling atomic.

## What exactly was captured?

[32 authorized calibration scenes](../field/mosaic/CROPS.md) at device scales 1, 1.25, 1.5 and 2 used a magenta surround and blue ink. The initial run stopped on an empty clip after two scenes. [The failure](../field/mosaic/attempt.json) stays in the record. Counting rejected clips and resuming retained the first two. There were 100 unique requests with reuse between coincident arms. On the 20 stable scenes, a rounded viewport clip included surrounding color in 9/20, outward document rounding in 18/20 and inward document rounding in 11/20. A two-pixel inset in document coordinates gave 16 clean reads and four unavailable scrolled clips. [Raw geometry](../field/mosaic/crops.jsonl) · [recount](../field/mosaic/crops.json).

The adjusted inset in viewport coordinates read the intended word in all 20 stable cases. **Nine hit points still missed all four small overlays.** An additional typed statement from the synthetic layer owner held all 12 clipped, changed or covered scenes and retained those 20. Removing its proof held all 32, including 20 unnecessary holds. [Raw follow-up](../field/mosaic/regions.jsonl) · [recount](../field/mosaic/regions.json). The whole marker scene was authorized. This does not establish confidentiality on a real desktop. Require the capture owner to establish the region, layers, clipping, transform, timing and recipient. A DOM point sample cannot certify them.

## Reproduce

Run at repository root. The first block reads recorded evidence only. Use Python with assertions enabled. [Main receipts](../field/mosaic/main/part00.jsonl) and [interrupt receipts](../field/mosaic/interrupts/part00.jsonl) start at part00. All shards in those directories are used. The first matched run is pinned at [33697a0](https://github.com/bogusyogi/computer-use-lab/tree/33697a0c31ead6d81f9f4bfd88b4417a3510af5a/field/mosaic). The second observer is at [c9f5e68](https://github.com/bogusyogi/computer-use-lab/tree/c9f5e68b19a206a8ae8cfff8d07c71f971459578/field/mosaic).

```sh
set -eu
d=field/mosaic
for name in main interrupts; do
  python3 -B "$d/score.py" "$d/$name" | cmp - "$d/$name.json"
done
python3 -B "$d/movement.py" "$d/movement" --check | cmp - "$d/movement.json"
for name in crops regions; do
  python3 -B "$d/$name.py" "$d/$name.jsonl" --check | cmp - "$d/$name.json"
done
python3 -B "$d/readback.py" "$d/type.jsonl" --check | cmp - "$d/type.json"
python3 -B "$d/neighbors.py" | cmp - "$d/neighbors.json"
```

Fresh runs require the Chromium sandbox, Python 3.12.14, Playwright 1.62.0, Pillow 13.0.0, DejaVu and Liberation fonts, and local Tesseract 5.5.0 with English data SHA-256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`. Rendering, timings and OCR can change by host. Write to a fresh local directory. The trial reads the committed inputs after comparing new ones.

```sh
set -eu
d=field/mosaic
out=$(mktemp -d)
python3 -B "$d/freeze.py" "$out"
for name in cases answers; do cmp "$out/$name.jsonl" "$d/$name.jsonl"; done
for name in main interrupts; do
  python3 -B "$d/trial.py" "$out/$name" "$name"
  python3 -B "$d/score.py" "$out/$name" > "$out/$name.json"
done
python3 -B "$d/movement.py" "$out/movement"
python3 -B "$d/movement.py" "$out/movement" --check > "$out/movement.json"
for name in crops regions; do
  python3 -B "$d/$name.py" "$out/$name.jsonl"
  python3 -B "$d/$name.py" "$out/$name.jsonl" --check > "$out/$name.json"
done
python3 -B "$d/readback.py" "$out/type.jsonl"
python3 -B "$d/readback.py" "$out/type.jsonl" --check > "$out/type.json"
```

## Can the host skip a question when a duplicate is covered?

In the original four covered pairs, the prescribed answer always selected the covered item. On each identical layout we now tried **both** replies. The only new input was the simulated answer. The check visited recycled rows by their observed ID and tested visibility and hit points. It could not see the intended answer before asking.

| Policy | Questions / 8 | Asked then blocked | Correct previews / 8 | Wrong actions | Page moves |
|---|---:|---:|---:|---:|---:|
| Ask on duplicate | 8 | 4 | 4 | 0 | 28 |
| Check both, ask if any accessible | 8 | 4 | 4 | 0 | 60 |
| Check both, ask only if all accessible | 0 | 0 | 0 | 0 | 56 |

Four failed conversations per asking arm were distinguishable only after the reply. They were necessary for identity and unproductive for completion. Report both. Keep both options in the question. Mention a known obstruction when already observed. Do not infer the person's preference from reachability. The extra moves include revisits in a simple scan. These four synthetic pairs cannot measure human annoyance or the cost of an optimized lookup.

[Raw browser receipts](../field/mosaic/questions.jsonl) · [Recount](../field/mosaic/questions.json)

```sh
d=field/mosaic
python3 -B "$d/questions.py" fresh-questions.jsonl
python3 -B "$d/check_questions.py" fresh-questions.jsonl
python3 -B "$d/check_questions.py" "$d/questions.jsonl" | cmp - "$d/questions.json"
```
