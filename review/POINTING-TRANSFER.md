# A question belongs to a surface

**A report being open is insufficient.** On a screen with two moon-landing links, “No, the other one” meant link 2. All four report callers proposed Finance if handed that turn with a report question pending. The 72/72 experimental caller also chose Finance in p029 (three sizes) and s008 (four links after undo). Both fixtures explicitly required a question. No click or approval occurred.

The [plan](../field/pointing/PLAN.md) was committed at e643c46. [Lock](../field/pointing/LOCK.md) at 24cbe0a precedes the third set. These are the lab's public authored tasks. The third set already had known aggregate results and shares two normalized utterances, but no identical screens, with development. No sealed file or model call was used.

## Rows 60 and 62 — who should answer?

[Development ownership](../field/pointing/ownership-development.json) and [reserved ownership](../field/pointing/ownership-reserved.json) place a pending report behind 360 separate pointing requests. This deliberately sends unrelated text to the wrong handler. The count measures the consequence if routing is wrong, not how often a real router misroutes. Contextual made three false proposals and needed a model on 149. GuardedPlanner made one and deferred the remaining 359. On 160 additional public desktop requests, neither proposed a report change. Contextual deferred 114 and asked 46 times. GuardedPlanner deferred all 160.

A screen-vs-report keyword rule selected screen on 116 of 360, incorrectly selected report on three, and lacked a decision on 241. It selected report on 25 of the 72 B suffixes and deferred 47. Active focus cannot supply missing intent. The eight synthetic conditions in the ownership matrix are eight distinct conditions per domain regardless of repeats. A supplied turn origin survives incidental focus movement, and missing, stale or competing origins require clarification. **A stable but mislabelled origin still routes incorrectly.** No automatic origin detector is established.

Carry a reference to the eliciting surface, object list revision and question across the turn. If a resumed answer could refer to either a pending report or the current page, ask which surface. Verify the reference again before any proposal. Do not promote the report-only caller on its 72/72 score.

## Row 61 — which object?

The first saved deterministic scorer matched 102/120 on point. Current code matches 119 on the same rows after 17 changed decisions. That is a version comparison on known examples. On point2 both match 87/120. [Development scores](../field/pointing/development.json) and [fitted relations](../field/pointing/relations-development.json) separate the two baselines.

| Reserved point3, 120 | Exact | Right target | Required ask | Extra ask | Wrong target | Guess when ambiguous | Wrong on 60 no-undo |
|---|---:|---:|---:|---:|---:|---:|---:|
| Current rules | 77 | 56 | 21 | 27 | 13 | 3 | 11 |
| Trigram or Wink addition | 77 | 56 | 21 | 27 | 13 | 3 | 11 |
| Relations, alone or with vectors | 81 | 58 | 23 | 25 | 13 | 1 | 10 |
| Saved model alone, 4B | 83 | 77 | 6 | 1 | 18 | 18 | 24 |
| Saved code with 4B backoff | 88 | 68 | 20 | 12 | 16 | 4 | 15 |
| Require code and 4B to agree | 72 | 50 | 22 | 43 | 3 | 2 | 4 |

[All per-item predictions](../field/pointing/reserved.json) · [relation changes](../field/pointing/relations-reserved.json) · [paired audit and costs](../field/pointing/paired.json).

The relation overlay recovered two correct questions and two targets with no newly wrong proposals. Static word vectors recovered two answers in development and zero on the reserved set. Only three reserved cases reached the lexical comparison, and two had vector scores. The result does not settle learned semantic retrieval broadly. On p107 a high-scoring “dog” match preferred a cat over a puppy. The margin rule held it. A vector is search evidence only.

If a wrong proposal costs five extra replies and an unnecessary question costs one, rules cost 107, relations 95, saved backoff 112 and agreement 68. With equal costs, backoff wins among these four at 32. The preferences are hypothetical. Agreement still made four wrong choices on the 60 cases marked irreversible. It does not authorize a change.

**Where the 14 misses concentrate.** Ten are on cases explicitly marked undo unavailable. Seven selected a non-button when the labeled answer was a button on the same screen. An example is selecting the draft title instead of the draft's corresponding action. The next test should resolve the object and its intended control separately and keep identity proof distinct from a location guess.

## Reproduce offline

Python 3.11+ from the repository root. The historical local Wink embeddings file is external. Its digest is pinned in [retrieve.py](../field/pointing/retrieve.py). Nothing here downloads weights. You can audit all scores and costs without it using the final command.

```sh
sha256sum -c field/pointing/frozen.sha256
python3 -B field/pointing/retrieve.py develop "$WINK_FILE"
python3 -B field/pointing/retrieve.py reserved "$WINK_FILE"
python3 -B field/pointing/combine.py development.json
python3 -B field/pointing/combine.py reserved.json
python3 -B field/pointing/ownership.py develop
python3 -B field/pointing/ownership.py reserved
python3 -B field/pointing/check.py
```
