# Let search decide what to read next

**Use a provider's exact lookup when one is available.** When it isn't, a small embedding can help assemble a shortlist. On this picker it found 122 of 165 requested icons in its top three. Letting the guarded vector route make the choice saved nine questions across 508 cases but added two wrong selections. Both were guesses on ambiguous tags, “movie” and “read”.

[Protocol](../field/icons/PLAN.md) · [independent source](https://github.com/feathericons/feather/blob/3dc050d97405062eba78aa57115c0a15c63abdaa/src/tags.json) · [license](../field/icons/LICENSE.md) · [frozen inputs](https://github.com/bogusyogi/computer-use-lab/commit/640151810c97b5accba9dcfaf725987a7223a49b) · [locked evaluator](https://github.com/bogusyogi/computer-use-lab/commit/f51c0ac27604322e107859c40e54b3583a79a506) · [counts and resource distributions](../field/icons/results.json) · [decisions and timing receipts](https://github.com/bogusyogi/computer-use-lab/tree/20200f2034e5c56870df39c4dacf0c4829034677/field/icons/raw)

## Where the labels came from

Feather maintainers published search tags for icons independently of this lab. The task was to find a preview by an **exact catalogue key**, including published aliases. This deliberately resolves otherwise subjective questions about synonyms. From 135 named symbols I composed seven-item pickers containing one match for each of 165 alias queries, an absent twin for every alias, 43 two-match twins and 135 direct-name controls. Each contrast changes one item. The [source-derived key](../field/icons/key.jsonl) and a separate SQL join agreed on [508 of 508 candidate sets](../field/icons/population.json) before scoring. No prior caller determined any label. These are held-out simulated tasks with independently maintained keyword labels. They do not measure how a speaker would phrase the request. No icon assets, account, live application or external inference were needed.

## Does it choose, ask or claim absence?

An ambiguous answer must earn a clarification. For a present target a question receives one perfect ordinal response via a simulated host. Asked on a unique query, that question counts as excess even if the task then completes. On absence a name-only resolver's “ask” is treated as an unresolved hold. It is given no credit for absence and no question is sent. That convention differs from counting every abstention as an interruption. Guesses count wrong even if they happen to match the eventual target.

| Evidence and policy | First exact | Final exact | Excess | Wrong selections | False absence | Unresolved | Extra row reads |
|---|---:|---:|---:|---:|---:|---:|---:|
| Names, rules | 168 | 332 | 164 | 15 | 0 | 161 | 0 |
| Names, relations | 168 | 332 | 164 | 15 | 0 | 161 | 0 |
| Names, guarded trigrams | 169 | 332 | 163 | 15 | 0 | 161 | 0 |
| Names, guarded Wink | 175 | 330 | 155 | 17 | 0 | 161 | 0 |
| Complete tags | 508 | 508 | 0 | 0 | 0 | 0 | 0 |
| Random gap, trust visible | 470 | 470 | 0 | 18 | 20 | 0 | 0 |
| Random gap, wait for evidence | 50 | 50 | 0 | 0 | 0 | 458 | 0 |
| Random gap, read missing tags | 508 | 508 | 0 | 0 | 0 | 0 | 458 |
| Critical gap, trust visible | 300 | 300 | 0 | 43 | 165 | 0 | 0 |
| Critical gap, wait for evidence | 135 | 135 | 0 | 0 | 0 | 373 | 0 |
| Critical gap, read missing tags | 508 | 508 | 0 | 0 | 0 | 0 | 373 |

All rows have 508 attempts. First-turn correctness includes required questions. The rules asked correctly on 42/43 ties, Wink on 40/43. On uniquely matched aliases Wink improved immediate answers from 7 to 15 and reduced excess from 156 to 148. Eight source tags needed fewer questions. Two of those same tags lost a finished twin. The ninth saved question was the direct name “list”. The extra-information conditions implement exact provider semantics with free access to all other tags. Their ceiling follows from those supplied facts. It is not an inference score. The critical gap deliberately removes the sole alias or a second matching alias. A direct name still establishes a match on that card, so this omission can be easier than random on the direct controls.

### A shortlist is a different result

| Suggestions, unique aliases only | Nonempty list / 165 | Correct unique first | Wrong unique first | In top three | Ties across cutoff |
|---|---:|---:|---:|---:|---:|
| Trigrams | 46 | 16 | 28 | 16 | 0 |
| Wink 100d | 157 | 84 | 71 | 122 | 5 |
| Reciprocal-rank fusion | 157 | 73 | 82 | 122 | 5 |

These ungated diagnostic suggestions never act. Lists require positive scores, with a tie crossing position three excluded in full. The thresholds used for the guarded Wink and lexical choices were fixed in the [earlier study](../field/pointing/LOCK.md). A stopped or unknown query can produce no list.

## Process cost

All 22 orderings completed. Every ordered neighbor combination occurred twice. Each of the 11 routes got the same permutation per block, a fresh isolated process and three primed passes. This gave 242 cold starts and 726 warm batches with no missing results or changing decisions. The 508 answers per arm count once. The [worker](../field/icons/worker.py) measures routing and any additional local read. It does not time the ideal ordinal reply, a display, an actual app query or service transport.

| Route | Cold first ms | Cold wall / CPU ms | Peak cold MiB | Warm wall / CPU ms | Warm p95 µs | Peak warm MiB |
|---|---:|---:|---:|---:|---:|---:|
| Rules | 83.26 | 132.60 / 131.34 | 12.67 | 50.36 / 50.21 | 228 | 9.83 |
| Relations | 88.30 | 154.41 / 153.72 | 12.76 | 61.10 / 60.86 | 294 | 9.90 |
| Trigrams | 85.43 | 163.19 / 162.68 | 12.78 | 75.16 / 75.10 | 347 | 9.98 |
| Wink on demand | 1,076.37 | 1,177.81 / 1,157.78 | 368.82 | 96.64 / 96.63 | 484 | 74.41 |
| Complete tags | 61.42 | 63.26 / 62.61 | 11.98 | 2.54 / 2.49 | 5 | 9.20 |
| Read one missing row, random | 58.72 | 61.98 / 61.67 | 11.98 | 2.79 / 2.71 | 5 | 9.20 |

Same Linux CPU type and pinning as the [first comparison](PREVIEW-BENCH.md). The command measures 508 requests per batch. Cold includes launch, reading input and initializing the route. Wall and CPU figures are batch medians, p95 is the median of the within-batch 95th percentiles, and peak is the largest VmHWM. Warm begins in a freshly forked child. Full results for each route contain median, p95 and maximum in that order. Each block stores ordered input and outcome digests with timing summaries. Reconstruct the exact order with `bench.inputs(block_index, bench.tasks())`.

The [offset reader](../field/icons/routes.py) builds an index of 321,243 words before reading any task. It loads vectors only on use. There were 260 tested terms and 259 hydrated vectors in the guarded route. The larger footprint compared with the earlier look-ahead loader is material. Neither figure establishes sustained cost on an 8 GB Mac. Local keyed tag access has no network or OS delay here.

## Can search reduce reading without choosing?

The [follow-up plan](../field/icons/READS.md) was frozen after the first results. These are the same 508 tasks. Measure the first decision only. For a single known match, any unread card could supply an additional match. When no card matches, any unread card could invalidate absence. Two visible matches already justify a question.

| Read order | Exact at three reads, no count | Reads for full coverage | Exact at one read with count | Exact at three with count | Total reads with count |
|---|---:|---:|---:|---:|---:|
| Display order | 6 | 3,345 | 373 | 415 | 653 |
| Trigram first | 7 | 3,339 | 383 | 422 | 621 |
| Vector first | 22 | 3,290 | 428 | 468 | 409 |
| Fused list first | 22 | 3,288 | 417 | 468 | 428 |
| Answer-aware ordering bound | 43 | 3,206 | 508 | 508 | 165 |

All counts have denominator 508 first decisions. Unresolved trials stay in the denominator. The five orders made zero wrong decisions at the three read budgets. A current match count costs **508 additional requests**. For the vector order, each count call must cost less than 5.67 card reads to save work against its own unassisted route. With counts held fixed, ranking saved 244 reads over display order. Charge embedding time too. With no count it saved only 55. A mismatched count revision was ignored and reproduced the full no-count traces. With critical gaps that remained unreadable, only 135/508 could be resolved within seven attempts.

There is no general guarantee that an AX element count, a UIA container's row count or the length of a DOM query is the count of **semantic matches at this revision**. The synthetic count is a stronger provider contract. If absent, the controller must either inspect all relevant records, find two matches or report uncertainty.

## What an installed-app index may remember

In the [replay](../field/icons/reads.json) each changed catalogue deliberately flips the correct answer once. Every outcome changes by construction. There is no population estimate. A lost change event caused event-only reuse to make 300 wrong selections, 165 false absence claims and 43 excess questions. Seven per-item stamp checks and one extra tag read per task restored all 508 first decisions. A global revision and certified changed-ID list took 508 checks and 508 extra tag reads with intact notifications. When notification continuity broke, it needed 3,556 tag reads after those 508 checks. An unchanged catalogue needed no new tags under either verified method.

Store names, roles, optional aliases and the provenance of a verified path. Keep these hints distinct from permission and current object identity. Reconcile on service start or wake, update on lifecycle events, and discard negative cache entries across gaps or uncertain provider versions. Never launch installed apps or press controls simply to fill a map.

## Reproduction

Run from the lab root with Python 3.12 on Linux. The first five commands need no vectors. Outputs under `bounds` store each ordered list of touched card positions and final first decision, plus the three catalogue states. Order and field names are defined in [reads.py](../field/icons/reads.py).

~~~sh
sha256sum -c field/icons/frozen.sha256
sha256sum -c field/icons/evaluator.sha256
python3 -B field/icons/freeze.py
python3 -B field/icons/score.py field/icons/raw | cmp - field/icons/results.json
python3 -B field/icons/reads.py field/icons/raw field/icons/bounds | cmp - field/icons/reads.json
python3 -B field/icons/reads.py field/icons/raw fresh-bounds
python3 -B field/icons/routes.py ../work9/package/wink-embeddings-sg-100d.json
python3 -B field/icons/suggest.py --test
python3 -B field/icons/bench.py ../work9/package/wink-embeddings-sg-100d.json
python3 -B field/icons/bench.py ../work9/package/wink-embeddings-sg-100d.json fresh-icons
python3 -B field/icons/suggest.py ../work9/package/wink-embeddings-sg-100d.json fresh-icons/suggestions.jsonl
python3 -B field/icons/score.py fresh-icons
~~~

Raw decisions are triples of ID, response and extra tag reads. Each suggestion triple gives the unique first candidate if any, retained top three and whether a tie straddled the cutoff. No vector bytes are distributed. The evidence is limited to the supplied English metadata, full visible names, an ideal follow-up and simulated provider support.
