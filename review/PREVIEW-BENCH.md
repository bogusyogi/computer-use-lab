# Four routes shared the same 17 wrong previews

**Selection errors cost more here than redundant questions.** Each route selected the intended preview under the question rule on 197 of 214 tasks. Rules asked 22 unnecessary questions. Relation rules saved one. Similarity search changed no decision. On this workload I would first distinguish a correction, a visit and a display position, then check the chosen object. A ranking score cannot establish which order a speaker meant.

[Plan before labels](../field/holdout/PLAN.md) · [frozen corpus](https://github.com/bogusyogi/computer-use-lab/commit/f496272a7c3393837f8f92c7a139d40c3f88fa54) · [frozen evaluator](https://github.com/bogusyogi/computer-use-lab/commit/99ca3b84693cab2f45e551fb8ba88a67b561cc05) · [all raw runs](https://github.com/bogusyogi/computer-use-lab/tree/81f104b8e11685c49d61aa802e286156ff67ce2e/field/holdout/raw) · [counts by family](../field/holdout/results.json) · [cost distributions and SQL recount](../field/holdout/cost.json)

## What the answers mean

The earlier author's [semantic annotations](../requests/train/clues-new.tsv) predate this experiment. They fix the reference relationships independently of the four callers. I constructed new screen instances and a first key from them. A separate [SQL calculation](../field/holdout/labels.py) computed the candidates from the labels and visible objects. The two calculations agreed on [214 of 214](../field/holdout/checked.json) before measurement. The precommitment fixes a single concrete follow-up after a question. On ambiguous tasks the hidden destination is only relevant after a question.

These are independently sourced labels for new combinations of facts. The words come from public synthetic training material. They are familiar to the project. No new person adjudicated this set. None of the 214 layouts matched the 360 older pointing layouts. Of 169 source phrases, zero matched earlier pointing or the 144 transfer turns after normalization and one matched an older command. [Population and exclusions](../field/holdout/population.json). No training, sealed evaluation, network lookup, audio, real browser, OS application or effect was involved. A wrong action in this table is a committed selection in the simulation.

| Route | First decision exact / 214 | Immediate exact / 152 clear | Required questions / 62 | Excess / 214 attempts | Excess / successful task | Final success / 214 | Wrong / 214 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rules | 175 | 113 | 62 | 22 (10.28%) | 22/197 (0.112) | 197 | 17 |
| Relations | 176 | 114 | 62 | 21 (9.81%) | 21/197 (0.107) | 197 | 17 |
| Trigrams | 175 | 113 | 62 | 22 (10.28%) | 22/197 (0.112) | 197 | 17 |
| Wink 100d | 175 | 113 | 62 | 22 (10.28%) | 22/197 (0.112) | 197 | 17 |

Every arm reached the correct destination on 197 tasks. All 17 wrong actions were wrong destinations on uniquely labelled inputs. The rates among clear inputs were 17/152 wrong and 22/152 excess first questions for rules, 21/152 excess for relations. All excess questions were on eventual successes. There were zero on failed tasks, zero wrong follow-ups, zero missed required clarifications, zero repeated questions, zero unresolved, invalid or missing outcomes. Those zeros depend on a clean ordinal reply with a complete, stable layout. They say nothing about microphone quality.

There were 45 minimally changed pairs. Each arm got both first turns right in 41 pairs and both final tasks right in all 45. Relation rules answered h081 without asking. They changed h067 from wrong object 3 to wrong object 7. The correct one was 5. The other two arms exactly matched rules. In 5,000 paired resamples of the 169 source IDs, the relation-minus-rules excess difference was −0.47 per 100 attempts, with a 95% percentile interval of −1.45 to 0.00. The zero success and error differences persist under this resampling because the same tasks failed. This is a description of the frozen comparison with no evidence of population equivalence.

### Where the common errors came from

| Reference | Wrong / tasks | Example | Design implication |
|---|---:|---|---|
| Count | 10/47 | “third link up from the very bottom” | Preserve direction, count and endpoint in one operation. |
| Earlier visit | 6/22 | “same as what I clicked last” | Resolve a confirmed visit against the current stable object. |
| Relative position | 1/14 | “the one after that no before it” | Supersede the first direction before resolving. |
| Other seven families | 0/131 | Includes explicit uncertainty and tied captions | Preserve the required question and test incomplete coverage separately. |

Seven of 28 correction tasks failed, compared with 10 of 186 others. The two groupings overlap. An [independent SQL aggregation](../field/holdout/inspect_results.py) checked 12 counters across 15 strata for each route and lists every common error ID. The original caller decisions remain fixed.

## Cold start and warm service

The [host](../field/holdout/raw/host.json) was Linux x86-64, Python 3.12.14 on AMD EPYC 9V74, one pinned logical CPU per worker. The shared machine had a four-core quota and 16 GiB memory limit. Twelve paired blocks shuffled the same 214 tasks each time. Each route occupied every order position three times. There were 48 new interpreters and 240 warmed batches, giving 61,632 task measurements and 214 distinct task instances per arm. [No failed or divergent batch](../field/holdout/raw/failures.json). Outcome denominators never count a repeat as another independent task.

| Route | Cold first reply ms | Cold batch wall / CPU ms | Highest cold RSS MiB | Warm batch wall / CPU ms | Warm task p50 / p95 µs | Highest warm RSS MiB |
|---|---:|---:|---:|---:|---:|---:|
| Rules | 60.03 | 96.42 / 95.95 | 11.95 | 30.16 / 30.01 | 97 / 386 | 9.45 |
| Relations | 68.65 | 111.24 / 110.85 | 12.61 | 35.14 / 35.13 | 122 / 416 | 9.71 |
| Trigrams | 69.90 | 103.18 / 100.34 | 12.62 | 33.05 / 32.85 | 101 / 411 | 9.75 |
| Wink 100d | 721.12 | 756.02 / 737.28 | 305.92 | 31.12 / 31.05 | 102 / 418 | 10.23 |

Elapsed and process CPU values are medians. Peak RSS is the largest Linux VmHWM, including memory-mapped file pages. Each cold trial starts before process launch. It includes interpreter, input and imports, a first reply and the entire decision batch, stopping before measurement output serialization. The vector route pays the whole digest and file scan. It knows 204 of 211 requested vocabulary entries by examining the visible batch, including future prompts. This advantage is unavailable to an online caller. OS file caches were left alone. Cold first reply includes reading the whole supplied batch. It is a startup benchmark, unsuitable for estimating end-to-end interaction time.

The warmed child inherits the initialized process after the first batch, resets Linux's peak, and measures five more batches without process launch or IPC. Its RSS includes shared pages. The parent and child peaks cannot be added as private allocations. Pooled request times include the supplied follow-up when needed. They exclude user delay and real app I/O. The warmed vector process retains a small subset of the file. Startup peak and warm footprint are both needed when deciding where to run it. Further measurements should use requests that need semantic search before drawing a general conclusion about embeddings.

## Reproduction

From the lab root on Linux with Python 3.12 and assertions enabled, use the existing local Wink file whose SHA-256 starts with `ee21d840`. The full digest is checked in [the original loader](../field/pointing/retrieve.py). No weights are shipped. Use a fresh directory for a new timing run. The last two commands independently check the published results without a vector file or new inference.

~~~sh
sha256sum -c field/holdout/frozen.sha256
sha256sum -c field/holdout/benchmark.sha256
python3 -B field/holdout/score.py --test
python3 -B field/holdout/bench.py --vectors ../work9/package/wink-embeddings-sg-100d.json --smoke
python3 -B field/holdout/bench.py --vectors ../work9/package/wink-embeddings-sg-100d.json --out fresh-preview
python3 -B field/holdout/score.py fresh-preview > fresh-preview/counts.json
python3 -B field/holdout/inspect_results.py fresh-preview fresh-preview/counts.json > fresh-preview/cost.json
python3 -B field/holdout/score.py field/holdout/raw | cmp - field/holdout/results.json
python3 -B field/holdout/inspect_results.py field/holdout/raw field/holdout/results.json | cmp - field/holdout/cost.json
~~~

The [controller](../field/holdout/bench.py) and [isolated worker](../field/holdout/worker.py) save an ordered ID vector per block and one canonical decision file per route. Entries are task ID, first decision, then second decision or null. Each sample's task times follow that block's ID order. The runner compares every warm and cold decision sequence byte for byte. A differing cold result would be retained as a separate file and recorded as a failure. Warm divergence fails the worker. The [scorer](../field/holdout/score.py) checks order and decision digests. Use the two public shard series `tasks-0..4` and `answers-0..4` to join visible data to labels by ID.

## A live request boundary with offline inputs

**Keep embeddings optional.** One extra right answer over trigrams on 360 archived tasks came from point2 q101. Both helped on q105. All other first decisions matched. No route reduced the 29 incorrect selections. The 214 preview tasks had identical outputs to the earlier batch on every turn. No new human or unseen evaluation was involved.

[Plan](../field/stream/PLAN.md) · [Quality](../field/stream/raw/counts.json) · [Process timings](../field/stream/raw/passes.jsonl) · [Memory](../field/stream/raw/memory.jsonl) · [Index setup](../field/stream/raw/setup.json)

| Route | Exact first / 360 | Excess asks | Wrong | Preview exact first / 214 | Preview excess | Preview final right | Preview wrong |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rules |283|48|29|175|22|197|17|
| Trigram |284|47|29|175|22|197|17|
| Indexed Wink |285|46|29|175|22|197|17|

The Linux parent sent one JSON request at a time over pipes. Only preview questions received a second turn. A fresh worker saw neither future prompts nor answer keys. The lookup ran only after a rules question. No input was sent to an application. First-pass and warm values below are medians of three processes per route, rotated in launch order with the same seeded task permutations. Each pass included 574 tasks. CPU covers the worker. Elapsed time includes parent scheduling and serialization. Cold begins before launch, warm begins in the same process after pass one. Memory is a separate one-process-per-arm measurement in reverse pointing-set order followed by previews. All decisions matched. The original resource high-water values tracked the launcher across arms, so we read VmHWM from each running worker after exec.

| Route | First reply cold / warm ms | Pass cold / warm ms | CPU cold / warm ms | Worker peak KiB |
|---|---:|---:|---:|---:|
| Rules |210.10 / 3.21|883.71 / 735.41|467.39 / 174.13|12,868|
| Trigram |193.25 / 0.41|1180.76 / 854.86|410.40 / 203.17|12,904|
| Indexed Wink |270.83 / 0.46|1097.80 / 697.16|530.88 / 218.55|13,356|

Indexing the existing digest-checked JSON took 6.86 seconds wall, 5.63 seconds CPU and 313,584 KiB peak in one build. The 7,213,056-byte temporary SQLite index references 321,243 alphanumeric entries in the original file. It cannot replace the file. The worker cached up to 512 keys and incurred 129 misses including missing terms. The 574-task cold measurement starts with that index available. A fresh installation pays setup first. Three samples on a shared Linux x86-64 host with Python 3.12.14, a four-core quota, 16 GiB and one logical CPU per worker cannot resolve small latency differences. Vector lookup used more median warm worker CPU than rules. There is no evidence here for a general latency advantage.

From the lab root, using the same local vector source as above, run the following. The memory probe checks the committed predictions. It builds a fresh temporary index. No vectors are distributed.

```sh
v=../work9/package/wink-embeddings-sg-100d.json
python3 -B field/stream/run.py "$v" fresh-stream
python3 -B field/stream/summary.py fresh-stream
python3 -B field/stream/memory.py "$v" > fresh-memory.jsonl
python3 -B field/stream/summary.py field/stream/raw
```

The three decision logs [rules](../field/stream/raw/rules.jsonl), [trigram](../field/stream/raw/trigram.jsonl) and [Wink](../field/stream/raw/wink.jsonl) give family, task ID, first answer, second answer or null, expected first and expected final. The timing log uses nanoseconds, cumulative process high water in KiB and cumulative cache misses. Six passes per arm were checked for identical decisions before saving one copy.

### Scoring check

The initial streaming summary trusted the labels in each saved record and treated final target equality as success. That shortcut could credit a guess on a required question. The [current grader](../field/stream/quality.py) reuses the frozen two-turn policy. The [summary](../field/stream/summary.py) checks the recorded keys against the source tasks and answers. Across three routes and 574 cases each, the recount changed no reported totals. Four controls cover a lucky guess, a correct clarification, a repeated unnecessary question and a justified single-turn hold.
