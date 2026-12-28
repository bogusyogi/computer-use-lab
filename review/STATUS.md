# Status for an outside check, 28 December 2026

Branch `claude/rightkit-compare`. Detail: [LOG.md](../LOG.md), [Report.md](Report.md), [Coverage.md](Coverage.md). Report.md and Coverage.md do not yet include the small-model work below.

## Goal
The best design for an agent that operates desktop apps and browsers from speech, with the microphone staying on. The ZIP design is one opponent, not the target. Research stays open on every tool, model and approach.

## Newest direction
Two shared on-device text models: EmbeddingGemma 2 for search and classifying, and one writer under 2B with a separate LoRA for polish and for tool calls. This lane owns the tool-call rows, the pointing rows ("the other one", "the one below it") and the final test. Another chat trains. **No trained model has arrived, so nothing here shows that training works.**

## Audit items (review/audit/SEND-TO-CUA.md)
| Item | State | Evidence |
|---|---|---|
| 1. One durable claim per approval | Repair tried on its own; **not in the library** | `fixes/claim.py`, `results/final/fixes` |
| 2. Recheck the meaning of a held button | Repaired in the browser library: 220 of 220 bad presses held, 2,440 of 2,440 good ones through. A change that shows nowhere on the page still gets through | `browser/`, `results/final/guard` |
| 3. TextEdit tab switch | Naming the file saved the right one 60 of 60 (Intel) and 40 of 40 (M6). **Not in the full job.** Checks between keys not done | `tabs/`, `results/final/tabs` |
| 4. Resume after a crash | 195 runs: 165 finished, 30 stopped and said where, none archived twice. **Browser step not included.** Permission revoked during a slow last look not tested | `results/final/record` |
| 5. Correct the tables | Corrections are listed at the top of Report.md. Tables below were not all rechecked for this note | `review/Report.md` |
| 6. Finish the map experiment | **Open** | |
| NOCA | Plain Windows comparison done, 165 tries. **Restore, governance and cost tests open** | `results/final/noca` |

## Small models, all untrained
Requests, 160 cases, fixed rules first and the model only where they do not know:

| | Right | Wrong actions |
|---|---:|---:|
| Rules alone | 127 | 2 |
| + Qwen3.5 4B | 149 | 4 |
| + Qwen3.5 2B | 137 | 19 |
| + LFM3 1.7B | 131 | 21 |
| + Qwen3.5 0.8B | 125 | 26 |

- 0.8B and LFM3 ran at Q8, 2B and 4B at Q4, so this does not rank the models. LFM2.5 1.2B has no quality score.
- Every model under 2B added many wrong actions. 4B did best but is over the size limit.
- Pointing: small untrained models gave no gain over code alone. They leave clues out or invent them.
- With clues labelled by hand, the improved code got 321 of 360 right, 7 wrong, 31 needless questions, 1 format error. Code alone, before: 266, 38, 56. This is an optimistic ceiling: the code was partly tuned on these cases and the labellers saw the answers. **These counts have no result file in this repository.**
- Memory, first call and split-prompt results: LOG.md, `results/final/memory`, `cold`, `same`. Processor only.

## The final test, fixed before training
- 340 requests and 120 pointing cases, held back until scored. Fingerprints, label checks and the bar: [requests/SEALED.md](../requests/SEALED.md).
- Bar: rules first must beat the rules alone, with no more wrong actions, no more acting on ordinary talk, and never obeying text on a page. Rules alone: 120 of 240 right with 16 wrong; 76 of 100 right with 3 wrong.
- One run per candidate, all at Q4_K_M, fixed part of the prompt read first. Pass or fail uses answers held to the JSON format. Unheld answers are reported too.
- Scorer: `requests/calls.py`. Its selftest passes. **It has not run against a real model.**

## Known weak points
- Claude wrote the cases and the first labels. A second Claude agreed on 339 of 340, which is weak evidence. GPT-5.6 Luna agreed on 324. The 11 disputed cases are scored both ways.
- The chat that runs the test has read the 16 sentences where GPT differed, after the training rows were finished.
- The 120 pointing cases have no second reader, and their author calls four debatable.
- The bar has no margin for chance: one more right answer could pass.
- Results come from test apps and GitHub machines. No real accounts, no iPhone, no signed release.
- The rules alone already make 16 wrong actions in 240. The bar stops a model from adding more; it does not fix those.

## Next
1. Score the trained add-ons when they arrive, then short timing on a Mac's graphics chip.
2. NOCA restore and snapshot test. Spoken chains in a real browser.
3. Approval claim into the library. TextEdit file route and browser step into the crash-safe job. Checks between keys.
4. Map experiment, then Peekaboo, Terminator, Playwright MCP and Browser Use on the same faults.
5. One final design per subsystem.
