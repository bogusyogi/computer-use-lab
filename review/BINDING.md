# One phrase, two surfaces, three checks

**Bind the turn to its surface, the intended object to a control and the control to the application's actual operation.** Any one can be correct while another is wrong. The evidence below uses public fixture text, synthetic turn events and inert preview objects. No input was sent to an OS, browser, account or model.

## 1. Who owns this utterance?

The 500 public training prompts in [clues-new](../requests/train/clues-new.tsv) share zero exact strings and one normalized phrase with the 360 previous pointing rows. Across all 860 there are 855 distinct normalized utterances. These are other-author training examples, separate from the [reserved dialogue regression](TRANSFER.md).

[Caller receipts](../field/binding/language.json). On the 500 additions, sending everything to a pending report would make Voice and Contextual each choose Finance once, for “no the other one” in a four-image screen. Contextual also asked 182 questions, ignored two inputs and deferred 315 to the unavailable planner. GuardedPlanner deferred all 500. Keywords alone routed 199 to screen, 300 to clarification and one to the wrong domain. That one mentioned a report but referred to a file in a five-file list.

The identical words “No, the other one” can be either a report correction or a screen reference. An explicit screen origin forwarded all 860 to the resolver with zero report changes. Competing references held all 860. A consistently wrong supplied origin still caused four incorrect report changes. These are **three simulated channel conditions**, not 2,580 independent demonstrations of intent recognition. Domain routing cannot claim target accuracy. The active job or foreground window alone does not identify the user's intent.

The [single-session turn gate](../field/binding/turn.py) admitted one of eight simultaneous finals. A late answer, changed tab in the same window, replacement question or competing anchor did not reach the wrong caller. Four [temporal checks](../field/binding/test_turns.py) passed. No guarantee about crashes, cross-process persistence or the trustworthiness of the originating channel follows from this test.

## 2. Is the object the control?

[Exploratory replay](../field/binding/projection.json). On the 60 public point3 cases labelled undo unavailable, the relation baseline gave 36 exact outcomes with 10 wrong proposals. Holding a nonmatching role yielded 37 exact and two wrong. Projecting from the object to an aligned control plus interpreting history and uncertainty yielded 52 exact, eight extra questions and zero wrong. These cases were inspected before writing the rule. **This is fitted diagnostic evidence only.** No change to the previous 81/120 reserved result.

The initial change regressed p041. “The one between Reply and Delete” refers to Forward. Delete is a landmark. [A separate repair](../field/binding/landmarks.json) restored this answer and kept the named anchors separate in 12 constructed contrasts. The same alignment matcher on shuffled preview layouts made 72 wrong-object and 200 invalid proposals when used alone. It lacks session checks. Do not dispatch from proximity or screen text alone.

## 3. What can the app prove?

[Original protocol](../field/binding/PLAN.md) at 46be5c9. [Candidate](../field/binding/solver.py) locked at 9350a73 before deriving its seed. Five arrangements × 21 conditions × eight shuffles give 840 inert cases. Of these, 400 have a valid preview and 440 require holding. Order, ownership metadata, grouping, availability, tab and revision are varied. This is a simulated contract. No measurement of the availability of equivalent capabilities in actual apps is implied.

| Path | Right / 400 | Valid held | Wrong object | Invalid accepted / 440 | Invalid held | Conditional refusals |
|---|---:|---:|---:|---:|---:|---:|
| Linked, first look only | 240 | 120 | 40 | 320 | 120 | — |
| Nearest, two looks | 237 | 28 | 135 | 182 | 258 | — |
| Linked, two looks | 240 | 120 | 40 | 40 | 400 | — |
| Nearest, app checks | 210 | 190 | 0 | 0 | 440 | 344 |
| Linked, app checks | 200 | 200 | 0 | 0 | 440 | 120 |
| Link or one hint, app checks | 275 | 125 | 0 | 0 | 440 | 254 |
| Declared object preview | 360 | 40 | 0 | 0 | 440 | — |

[Raw outcomes](../field/binding/results.json) · [Paired recount](../field/binding/recount.json). Right, valid held and wrong object sum to 400. Conditional refusals are included in holds and never count as successful previews. The paired recount found 75 more valid previews from a single fallback hint and 85 more from direct object resolution. The 40 cases without an application proof remained held in the strict path. A stable stale relationship and a changed underlying action account for the 80 visible-link failures after two looks.

**Interpret the zero carefully.** An independent fixture key lists valid scenarios. The simulated application separately evaluates the current binding and actual operation in memory. A correct conditional receiver is an assumption of that experiment. The result measures how many good cases survive that requirement. It does not prove external exactly-once effects, OS coverage or app honesty. A typed route remains subject to approval, revocation, budgets, conditional acceptance and result verification.

## Reproduction

Use Python 3.12 with assertions enabled from the repository root. Commands write their receipts to stdout.

```sh
sha256sum -c field/binding/source.sha256
sha256sum -c field/binding/solver.sha256
python3 -B field/binding/language.py
python3 -B field/binding/test_turns.py
python3 -B field/binding/project.py
python3 -B field/binding/compare.py 9350a73a04887bcd517ce0b64eb3178f387c53e1
python3 -B field/binding/landmarks.py
python3 -B field/binding/check.py
```
