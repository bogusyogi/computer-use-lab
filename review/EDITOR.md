# Prefer direct draft insertion

[Status](STATUS.md) · [Plan](../field/editor/PLAN.md) · [23 cases](../field/editor/cases.tsv) · [Full counts](../field/editor/results.json) · [Observer](../field/editor/score.py)

An unconditional clipboard restore erased all six intervening clipboard edits. Two had the same visible text as our temporary entry. Conditional restoration preserved those edits, but the temporary content was still observable in 30 jobs. Direct insertion preserved the clipboard and cursor in every case here.

| Route | Jobs | Full completions | Disk only | Both recorded but unresolved | No note | Exact including clipboard |
|---|---:|---:|---:|---:|---:|---:|
| Direct cursor | 46 | 20 | 4 | 10 | 12 | 46 |
| Paste and restore | 46 | 18 | 6 | 10 | 12 | 40 |
| Paste and compare | 46 | 18 | 6 | 10 | 12 | 46 |

All 138 jobs archived one fictional Finance report under one accepted grant. All preserved the sibling file and draft. The worker finished 56 jobs, left 16 disk-only updates and withheld completion in 30 cases with a reference in both observed buffers. Those include a detached editor, later edits and unresolved review. In 36 cases neither note view had a reference. The two paste arms each had two additional partials when an external clipboard edit arrived before paste. No duplicate or false completion appeared. All 138 matched the specified effect and dialog outcomes, of which 132 also preserved the expected clipboard. Route-specific expectations allow stopping after the disk write. These are controlled cases and cannot estimate ordinary success rates.

The separate Qt process recorded focus transitions in 36 jobs, with 24 prompts still open at the end. Both paste routes moved the cursor in 28 jobs apiece. There were 18 worker exits and 140 subsequent inspection requests in the full set. No inspection can authorize another append or close a dialog. A separate operator closed the informational review in two designated scenarios. No overwrite question was answered.

The [editor](../field/editor/widget.py) uses real offscreen Qt widgets and clipboard, a scripted draft edit at callback boundaries and a cooperating Linux file lock. It supplies live observations to the controller independently of the [worker reply](../field/editor/adapter.py). The controller reads both files and the browser receiver separately. The same fixture supplies the live buffer evidence. No third-party plug-in, system clipboard, physical pointer, native Windows or Mac desktop was exercised. An external writer ignoring the lock or a clipboard manager interleaving a change between checks requires further work.

## Reproduce

From the repository root, the first command scores the twelve files in field/editor/jobs. For example, [the first restore block](../field/editor/jobs/restore0-0.jsonl) includes all three kinds of clipboard loss. The remaining commands run a fresh experiment in an unused folder using Linux, Python with Playwright, sandboxed Chromium 156.0.8078.79, system Python with PyQt5, and a short checkout path for UNIX sockets. Leave all CUA provider overrides unset. The offscreen backend may report unsupported size hint propagation.

~~~sh
python3 -B field/editor/score.py field/editor/jobs | cmp - field/editor/results.json
python3 -B field/editor/jobs.py field/editor/fresh
python3 -B field/editor/score.py field/editor/fresh
~~~
