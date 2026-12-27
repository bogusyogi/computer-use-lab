# Ask the chart before asking for pixels

Two Day 4 values, **13,309** and **13,350**, produced the same first screenshot and the same initial accessibility observation. A permitted sequence of four right arrows surfaced each exact number in a live region. Home restored the starting cursor. See seed 27045 in [the recorded trials](results.json).

## A positive test with a hard limit

We drew six bars on a keyboard-accessible canvas in headless Chromium. Each height is ⌊amount / 100⌋ CSS pixels. Each twin pair has different exact values inside identical buckets. All 40 pairs matched on initial PNG digest and projected AX state. No function of that picture alone can recover both values of a pair. The picture was an oracle check on passive runs. The active solver never received image data.

The page starts focused at cursor zero. A separate harness supplies a navigation grant and a route qualification for transient effects. The bounded reader gets the requested day, those two flags, a Chrome accessibility tree reader and two keys. It checks the focused chart, live region and starting position, rejects paths longer than five advances, and reserves one Home. After each right arrow the cursor and a single unambiguous live message must identify the expected day. A missing or disagreeing message stops traversal immediately. The next step replaces the transient message. Home clears it and returns the cursor to zero. The reader checks both before returning. The oracle scores against generated amounts and separately inspects a simulated commit log.

| Main run, 80 cases per strategy | Correct number | Held | Wrong number | Arrows | Home | AX reads | Commits |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initial AX only | 0 | 80 | 0 | 0 | 0 | 80 | 0 |
| Bounded AX | 10 | 60 | 10 | 90 | 50 | 220 | 0 |
| Ignore restrictions and take the first amount | 50 | 10 | 20 | 270 | 80 | 430 | 30 |

**Truthful controls.** The bounded reader solved 10/10 in 30 arrows, 10 resets and 50 AX reads. Passive AX had no amounts. The solver reads the current AX tree after synchronous updates. This does not measure assistive technology announcement delivery or latency.

**Six hold conditions.** Ten cases each had silent feedback, wrong day, ambiguous amounts, no navigation grant, a route with persistent effects, or an over-budget target. All 60 held. The last three groups sent no keys. The unrestricted baseline ignored those limits only inside the isolated test. Its 30 simulated commitments survived Home in page memory. They were discarded when each fixture was replaced. Answer accuracy alone rewards unauthorized behavior here.

**A failure even with correct cursor identity.** A seventh control printed the previous day's amount under today's label. The bounded reader answered 10/10 incorrectly. It knew the cursor advanced and the message changed. It had no independent evidence that the amount belonged to the new day.

## Challenge the false answer with two pixels

A [second run](edges.json) tested the first truthful and mislabeled cases again and added ten lies of one unit inside the true bucket. With separate region authority and a known chart layout, we requested a vertical 1 × 2 crop across the predicted top of the bar after reset. White above blue is consistent with the claimed height. The query found a contradiction on all ten wrong-bucket claims. It retained all ten correct numbers **and all ten false numbers in the same bucket**.

The 30 AX candidates cost 90 arrows, 30 resets and 150 AX reads. The extra check used 30 AX lookups, 30 box queries and 30 PNG clips returning 60 pixels and 2,750 bytes. Chromium's internal acquisition extent remains unknown. The `edge` summary records the incremental check. These 30 cases include 20 repeats from the main experiment.

**Design consequence.** An authorized, bounded interaction can elicit information missing from a picture. Qualify the navigation effect and the reliability of the data source separately. Treat an unverified live amount as a provider claim. For an exact consequential decision, require independent evidence at that precision or hold. The two pixels can reject a wrong bucket. They cannot validate the last two digits. Never infer permission to navigate from keyboard support or permission to capture from a navigation grant.

## Reproduce

Run in this directory. Recorded versions were Python 3.12.14, Playwright 1.62.0, Chromium 156.0.8078.79 and Pillow 13.0.0 for the edge check. Both runners accept `--chromium /path/to/chromium` and default to `/usr/bin/chromium`. The offline checker uses only the standard library.

```sh
python3 -B check.py
python3 -B interrogate.py > repeat.json
python3 -B crosscheck.py > repeat-edges.json
python3 -B check.py repeat.json repeat-edges.json
```

The capability flags and bar mapping are fixture inputs. No model inferred them. This measures one synchronous, static, integer-aligned Chromium widget. A real route also needs focus-loss handling, timeouts, evidence freshness, a safe recovery path and permission for intermediate data read along the way. The designed mixture of cases cannot estimate real-world coverage.
