# “The previous one” can refer to two different orders

[Status](STATUS.md) · [Typed history](VISITS.md) · [Earlier pointing tests](POINTING-TRANSFER.md) · [Original rules](../requests/point.py) · [Study plan](../field/intent/PLAN.md)

**Keep the underlying object proof. Do not promote the candidate language reader.** A deterministic reader can distinguish a screen position, an earlier visit and a correction in a limited grammar. It lost to the existing relation rules on broader public examples. Names, membership and history also need their own freshness evidence.

## Which interpretation was tested?

The first controlled set has 24 fictional lists, 18 reference families and **432 first turns**. Numeric IDs differ from position. Repeated visits count unless the user specifies a different item. “Previous one” requires clarification when the prior distinct visit and the adjacent preceding item disagree. The supplied answer is a specific ordinal, available only after an actual question. One wrong proposal ends a case. The operation is a hypothetical reversible preview. No application acts.

[Cases](../field/intent/language.jsonl), [views](../field/intent/scenes.jsonl) and [labels](../field/intent/labels.jsonl) were fixed before scoring. SQL and list indexing independently derive object references. The lab authored the wording and knew its grammar. There was no human adjudication. The typed ceiling gets the intended operation, including the explicit out-of-range state. Its independence from the language reader matters. The [interpreter](../field/intent/interpreter.py) and [comparison](../field/intent/compare.py) were published before the first score.

| Reader | First exact / 432 | Finished / 408 | Correct hold / 24 | Wrong proposals | Needed questions / 40 | Extra questions |
|---|---:|---:|---:|---:|---:|---:|
| Rules | 145 | 182 | 0 | 226 | 24 | 61 |
| Relations | 161 | 198 | 0 | 210 | 40 | 61 |
| Candidate language reader | 432 | 408 | 24 | 0 | 40 | 0 |
| Explicit typed instruction | 432 | 408 | 24 | 0 | 40 | 0 |

[Raw 432](../field/intent/results/contrast.jsonl) · [Families and paired intervals](../field/intent/results/contrast.json). A guess that happened to land on the hidden reply counted as wrong. The 24 out-of-range cases cannot finish. No reply was invented for them. The rules had 220 wrong IDs and 16 guessed ties with overlap. Across 5,000 resamples by scene, first-turn exactness rose by 66.44 percentage points against rules, with a percentile interval of 64.12 to 68.52. Those 24 scenes share the same prompt templates. The interval cannot measure language diversity.

## What happened on older language?

On the [214 previously examined preview tasks](PREVIEW-BENCH.md), the new reader completed 212, made zero wrong proposals and held two valid requests. Both used “before this one” for a past visit. It asked all 62 mandatory questions and 13 unnecessary ones, or 0.061 extra questions per finish. Rules finished 197, had 17 wrong proposals and 22 extras. Relations finished 197, had the same 17 wrong and 21 extras. Every earlier rule and relation prediction, including second turns, was checked. [Regression receipts](../field/intent/results/regression.jsonl) · [169-source bootstrap](../field/intent/results/regression.json). These phrases informed the proposed reader.

The [transfer trial](../field/intent/EVIDENCE.md) then used the three existing public sets. The first instrumentation pass failed on p011. The older “code” output differed from “current” on 17 turns. The second unpacking attempt assumed three fields in a five-field record. The corrected scorer verifies the historical, current and relation outputs from the corresponding saved versions. The 17 differences are retained in [the recount](../field/intent/results/transfer.json).

| Same 360 first turns | Exact | Wrong proposal | Unneeded question | Unneeded hold |
|---|---:|---:|---:|---:|
| Current rules | 283 | 29 | 48 | 0 |
| Relation rules | 309 | 14 | 37 | 0 |
| New reader | 299 | 22 | 38 | 1 |
| Extra past-tense cue | 300 | 21 | 38 | 1 |
| Narrower guard with relation fallback | 308 | 14 | 37 | 1 |

Each row partitions 286 identified targets and 74 mandatory questions. These are first responses. No subsequent completion is assumed. [Raw predictions](../field/intent/results/transfer.jsonl) · [guard](../field/intent/results/guard.jsonl) · [all changed errors](../field/intent/results/guard.json). The narrower guard also reintroduced nine wrong proposals on the older 214, giving 205 finishes. It retained all 432 controlled answers. A command about skipping the next item lost the skip when the interpreter read only the final relation. In other cases the reader counted buttons among pictures, or treated the first time a decision was correct as the first visible result. The current language policy remains unqualified.

## What evidence fixes and what it cannot

The [typed view test](../field/intent/results/evidence.jsonl) selects the 368 initially unambiguous positive operations, then changes one aspect of the evidence in each of 13 conditions. There are 1,968 permitted picks and 2,816 required holds. The earlier reader selected 1,924 correctly, held 2,792 correctly, overheld 44 times and made 24 stale title proposals. The object revision deliberately remained unchanged when the provider silently renamed it. The original title lookup turned an exact name into a position. That dropped the current name and made unrelated order changes block progress. [By cause](../field/intent/results/evidence.json).

[Joining the live names](../field/intent/scoped.py) required unique normalized titles, same object and control, complete scope and a working control across both observations. The result on the same view pairs was **1,968/1,968 valid proposals, 2,816/2,816 holds**, no residual incorrect choices. [Names by case](../field/intent/results/titles.jsonl) · [counts](../field/intent/results/titles.json). This uses a second current name observation. The single-snapshot language test supplies only one real set of names. An untrusted or stale second copy cannot establish what a provider will do after release.

A [separate mixed-list condition](../field/intent/SCOPED.md) put buttons, inert dividers and preview items in the same row. “Third picture” and “third selectable item” refer to different collections. Over 24 layouts × seven families, rules got 72/168 exact with 72 wrong proposals. Relations and the narrow guard each got 96 with 48 wrong. The broader candidate got 24 with 144 wrong. A dedicated projection onto the complete requested kind and its confirmed visits produced 144 intended references and 24 questions, all exact. It held 168/168 incomplete observations and 168/168 changed role maps. [SQL reference](../field/intent/mixed.jsonl) · [all attempts](../field/intent/results/groups.jsonl) · [breakdown](../field/intent/results/groups.json).

The projected arm recognizes the narrow mixed-list grammar. The alternative that simply refuses a changed role map can interrupt after a harmless change. The series supplies neither free speech nor calibrated real-world errors. It establishes a dependency. Resolve the requested collection before indexing into it. Keep global order, filtered order, chronology, prior distinct object, direction and anchor separate. Ask if plausible interpretations select different objects. Hold when a dependency cannot be observed. Candidate selection grants no authority.

## Reproduce

Python 3.11 or later, repository root, no model or live target. Run with assertions enabled. The older public recordings are included. The raw JSONL column order is defined by each producer. The compact contrast rows store key, source group, family, desired first and final answers, then the arms in rule, relations, language and typed order. The last arm is absent on the 214 regression rows. Evidence rows use the event order in the corresponding JSON. The command compares the complete outputs with the committed ones.

```sh
set -eu
d=field/intent
out=$(mktemp -d)
python3 -B "$d/contrast.py" "$out"
for part in scenes language labels; do cmp "$out/$part.jsonl" "$d/$part.jsonl"; done
python3 -B "$d/mixed.py" "$out/mixed.jsonl"
cmp "$out/mixed.jsonl" "$d/mixed.jsonl"
python3 -B "$d/compare.py" "$d/results" --check
python3 -B "$d/evidence.py" "$d/results/evidence" --check
python3 -B "$d/transfer.py" "$d/results/transfer" --check
python3 -B "$d/measure.py" "$d/results" --check
```
