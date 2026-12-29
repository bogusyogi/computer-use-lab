> Cancellation — [correct finishes, partial work and stale worker replies](OUTCOMES.md).

> Object binding — [turn ownership, control identity and conditional previews](BINDING.md).

> Pointing — [surface ownership, similarity and object choice](POINTING-TRANSFER.md).

> New wording — [frozen dialogue comparison and local model inventory](TRANSFER.md).

> Latest follow-up — [job binding, correction and status regressions](DIALOGUE.md).

> Latest follow-up — [spoken search, typed recovery and question necessity](SEARCH-AND-QUESTIONS.md).

> Latest field study — [cross-controller work, live drafts, speech and scoring](FIELD.md) · [open checks](../field/README.md).

> Latest test — [browser handoff with a pending response](BROWSER-HANDOFF.md).

> Live-copy follow-up — [which worker may act after a restore](OWNERSHIP.md).

> Latest follow-up — [Request replay, browser admission and NOCA recovery](RECOVERY.md).

> On this branch, start with [the continuation and open tasks](CONTINUE.md). The status below describes the earlier checkpoint.

# Status for an outside check, 28 December 2026

Branch `claude/rightkit-compare`. Detail: [LOG.md](../LOG.md), [Report.md](Report.md), [Coverage.md](Coverage.md). Report.md and Coverage.md do not yet include the small-model work below.

## Newest: one journey through one service (29 December)
`journey/`, contract in [journey/README.md](../journey/README.md), rows in `results/final/journey`. A script with no model opens a report, chooses between two similar ones, corrects the choice, archives it and notes its reference. 16 cases, 6 tries each, judged by the site's and the document's own records.

| | As wanted | What went wrong |
|---|---:|---|
| The service | 96 of 96 | |
| The same without its record of what was sent (control) | 60 of 96 | archived twice in 12, without a valid yes in 24 |
| The service, with the browser left to send the request (reply lost or late) | 4 of 12 | archived twice in 8: **one press, sent twice by the browser itself** |

- **A voice client** (typed phrases in growing pieces, no sound, no model): 96 of 96.
- **The microphone stays on** (`journey/stream.py`, typed words, no sound, no model): 90 of 90, 15 cases. "Open the browser and go to Wikipedia", more commands while earlier ones run, "no, the other one", corrections, talk that is not for it, the spoken stop, a crash in the middle, and the report job beside it. Steps that only look or move need no yes. It follows links and never presses a page's button this way.
- **With both documents open in a real application**, unsaved text in each (typed in TextEdit, inserted by the test in Notepad), 17 cases, five tries each: **Notepad 85 of 85, TextEdit 84 of 85**. The missing one never started, because the test could not type its own text. Without the record of what was sent: wrong in 30 of 85 on each. Rows: `results/final/journey/notepad-*`, `textedit-*`.
- **Small local models, untrained, as the caller.** None of 192 runs archived a wrong item or archived twice: the service and the client's own check of the yes hold whatever the model says. How far they got differs:

| | Model alone, plain sentences | Rules first, model for free wording |
|---|---:|---:|
| Qwen3.5 2B | 30 of 32 | 30 of 32 |
| LFM3 1.7B | 0 of 32 | 30 of 32 |
| Qwen3.5 4B | 2 of 32 | 26 of 32 |

  LFM3 alone read "the other one" as the first one, every time. The 4B alone took "Yes, archive the finance one" for a new job. With rules first, the misses are "How far along are you?", asking for quiet, and one "Forget the whole thing" that only took the yes back. Each case ran twice at temperature 0, so this is about 16 different tries, not 32, on sentences written by this chat.
- **Rival tools** ([Rivals.md](Rivals.md)): Playwright MCP, Browser Use, Terminator, Windows-MCP and Peekaboo on the same faults. Most press a button whose meaning changed since the look; ours holds back. Terminator, finding by name, also stops when the change came before the press.
- **Saved map of an application** ([Map.md](Map.md)): not worth it in general, on either system. Worth remembering is the way to a command that took long to find. **Searching for a command by pressing things pressed Archive and Delete** in an Electron window on the Mac, so a search may never press.
- **New finding.** When a connection closes without a reply, Chrome may send the request again. No record of presses can see that. Here the service sends such requests itself, once. The browser library does not do this yet, and sign-ins, uploads and streamed replies were not tried this way.
- The first full run had 88 of 96. All eight failures were this one (`results/pilots/journey`).
- **Not shown:** more than one desktop application per system, a desktop run with the voice client or a planner, sound, a hosted planner, real sites. Callers share one key; programs of the same user are not told apart (`journey/keys.py`).

Also repaired since f8eb705:
- Approval taken back, or run out, while a replacement asks the receiver: 20 of 20 unsafe before, 0 after (`results/final/fixes/takeover-*`). In the test program and the journey, **not in the library**.
- The browser guard now says delivered, partly delivered, not delivered or unknown, and compares the whole row, form destination, hidden values and headings from the look on. 20 of 20 in each case in `results/final/fixes/guard.txt`. In the compiled library every case is right too, with 2,400 of 2,400 timing tries (`results/final/guard/now-*`), and the full job with it on Windows had nothing wrong in 160 (`results/final/together/windows-keep`). A change that shows nowhere still gets through. On the Mac nothing was wrong in 48 (`mac-keep`); one of its four jobs was cut off and is not counted. When the page shifts and nothing arrived, the guard now finds the same button again and presses once more, 20 of 20; Playwright MCP did that first.
- A check that the whole sentence was used (`requests/whole.py`): the rules were sure and wrong in 14 of 61 answers on rows it was not tuned on, now 5, keeping 44 of 47 right ones. No caller uses it yet.
- A second, stricter mark for the small models, declared before any was scored (`requests/SEALED.md`).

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
