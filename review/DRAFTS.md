# What happened to the unsaved text?

**The two-document score conflated a stopped write with proof about both drafts.** If the named file disappears, the application can retain a live draft, close it or stop exposing it by that path. The stored TextEdit observation cannot distinguish those outcomes. Preserve the original task grade and add an explicit draft-evidence grade.

[Declared scope](../field/drafts/PLAN.md) at 7b224f2 · [340-row analysis](../field/drafts/history.json) · [analyst](../field/drafts/history.py) · [new journey grade](../journey/draft_grade.py)

## Saved native records

All 12 source files, 17 cases per arm and five repeats per case. The new check reads both files and both window observations, normalizes CRLF and requires the exact intended fixture text. It also checks the archive count and item, final job state, recorded archive evidence and absence of reported interaction failures. The old result field is used only for the old column. The analysis was written after inspecting the results.

| Earlier script arm, 85 each | Original matches | Fully evidenced matches | Both effects correct | Correct Archive only with draft proof | Correct with neither effect | Unobserved draft | Setup failure |
|---|---:|---:|---:|---:|---:|---:|---:|
| Notepad service | 85 | 85 | 35 | 20 | 30 | 0 | 0 |
| TextEdit service | 84 | 79 | 35 | 15 | 29 | 5 | 1 |
| Notepad without the ledger | 55 | 55 | 30 | 15 | 10 | 0 | 0 |
| TextEdit without the ledger | 55 | 50 | 30 | 10 | 10 | 5 | 0 |

The remaining 30 per weak arm had incorrect outcomes. For the service, all five unobserved TextEdit drafts were in the removal case. The archive was recorded once, the path was gone and no new reference was observed. The lookup reported “no window”. It could not establish whether the unsaved line was preserved. No loss of text is established. The distinct setup failure occurred in a late-approval case. The table leaves all earlier scores intact and adds a narrower claim.

## Two adapter errors

[TextEdit's helper](../journey/doc.swift) emitted a single string for a failed path lookup, missing text area or unreadable value. Its Python caller accepted that as success when checking disk and buffer agreement. The Notepad path returned success on a reference on disk alone. Neither required the entire planned draft when both sides happened to agree on new but incorrect contents.

The [prior comparison](../field/drafts/before.json) at 8230fe1 and [revised run](../field/drafts/after.json) exercise the Python adapter with in-memory observations in place of native I/O. The [cases](../field/drafts/cases.py) are constructed challenges, unsuitable for estimating population rates.

| Python adapter | Valid cases retained | False confirmations before / 17 | False confirmations after / 17 |
|---|---:|---:|---:|
| TextEdit | 6/6 | 10 | 0 |
| Notepad | 6/6 | 11 | 0 |

[AppDocument](../journey/desk.py) now checks the original draft, file basis and exact expected final text, including line endings apart from CRLF. The Notepad path rechecks the process and child editor association and requires the append to be visible before Save. An additional post-change test covers a replacement editor with identical text. The TextEdit path checks draft visibility before coordination and after the file change. An ambiguous observation holds, including a literal “no window” in the Mac helper. These policies can cause extra stops.

Future desktop trials record `task_result` and `draft_evidence` separately. An expected task outcome with insufficient draft evidence cannot receive a combined pass. A missing bystander draft matters too. The [four-program check](../field/offline.py) covers the Python decisions and saved records. The new adapter paths have **not** run on macOS or Windows. Neither foreground behavior, the new native binding code nor the live timing of the last check is qualified. An uncooperative editor can still change after a check. A positive mismatch after dispatch may indicate a partial write. Do not retry automatically.

The native rerun needs a second observer that retains the original document identity independently of the path. Capture both live buffers before the fixture closes either application, include deletion, rename, a second view of the same document and an inaccessible text area, and repeat the 17 historical cases unchanged. Use a disposable test desktop. The existing native harness can close applications and belongs only on an isolated image.

~~~sh
python3 -B field/offline.py --only drafts
~~~
