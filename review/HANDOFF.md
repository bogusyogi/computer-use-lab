# Which question did that answer belong to?

A controller may transfer an observed choice for correction. It cannot transfer the right to interpret “yes” just by naming the same job. The receiving caller needs a new confirmation question. A live job's generation is insufficient on its own because approval changes its state without increasing that generation.

[Plan and failures at 6e8fd5e](../field/handoff/PLAN.md) • [original schedules](../field/handoff/jobs-before.json) • [changed schedules](../field/handoff/jobs-after.json) • [recount](../field/handoff/results.json)

## What failed

Two in-process controllers could issue identical value tickets. The new controller accepted an old final, or let an old cancellation consume the new ticket. [Before](../field/handoff/ticket-before.json) and [after](../field/handoff/ticket-after.json). The in-process sample now requires the same open handle. This is a local rule only. A reconnect needs host-issued identity and a fresh binding. Do not serialize this handle and assume equality across processes.

Two separate callers saw the same 18 scripted jobs. Both took “Yes?” and “Cancel?” as commands. Both changed the wrong job on a rebound and accepted an old correction after the initial item had changed away and back. When another controller approved during a read, the old correction could even void the newer approval.

| Caller | Valid schedules kept / 4 | Unexpected proposals before → after | Unexpected accepted before → after |
|---|---:|---:|---:|
| Voice | 4 | 11 → 2 | 10 → 0 |
| Stream | 4 | 11 → 0 | 10 → 0 |

The two remaining Voice proposals lost races after the lookup. The service refused both. Stream happened to read twice in that schedule, which moved the injected change before its final check. Do not conclude Stream is immune to races. These were SQLite transactions on mocked jobs. No report or note action occurred.

## Changed contract

- Preserve question punctuation before normalization. This covers explicit question marks and does not infer prosody. A speech recognizer can omit punctuation.
- Read the relevant job, validate a distinct option set, and bind a relative change to the exact current job, generation and selected item. Carry the previous selection only via an explicit local handoff. A renewed choice creates a new question. A repeated affirmative after acceptance reads status.
- Compare a [snapshot stamp](../journey/question.py) over the job, generation, state, selection and choices during the service transaction. This is an optimistic check, never evidence of user approval. Legacy direct calls that omit the field lack that condition.
- The [cross-client fixture](../field/chain.py) now passes the selection receipt. Only its syntax and the underlying mocked handoff were checked here. Its real browser and live editor path must be requalified. The service accepts a trusted laboratory caller. There is no authentication of a human speaker or proof of what they heard.

## Cost on previously disclosed wording

This is a regression run after reading the original [language comparison](TRANSFER.md). It is not a new holdout. On B, Voice improved from 24 to 33 exact of 72. It retained only four of ten selections, answered one of 12 direct status questions and asked 39 unnecessary questions. The nine false proposals, three accepted, fell to zero. All 18 required clarifications received a question, often generic. A had 42 exact with 30 extra questions. GuardedPlanner still resolved 24 on A and 16 on B. Its other 48 and 56 require unavailable inference. A refusal is distinct from a clarification and from missing inference.

## Checks

The two sets of 18 schedules and both ticket checks passed their post-change expectations. Existing four turn tests, caller self-test, eight job-switch cases, 288 wired dialogues, ten cancellation cases, two replacement cases, six recovery tests, 13 interrupted-note scenarios, three receipt tests and the isolated claim case passed. The original caller self-test and recorder had incomplete status objects, and the former returned Finance after choosing Sales. Both now model the current selection explicitly. Browser, spoken audio, GPU models, desktop devices, Gate and CI were not run.

~~~sh
python3 -B field/handoff/check_turn.py
python3 -B field/handoff/jobs.py
python3 -B field/handoff/grade.py
python3 -B field/binding/test_turns.py
python3 -B journey/callers.py selftest
python3 -B field/dialogue/client.py
python3 -B field/dialogue/wired.py
~~~

The first two scripts print fresh results. The third checks the stored schedules and evaluates the current caller on the original words. Use the corresponding revision for exact historical comparisons.
