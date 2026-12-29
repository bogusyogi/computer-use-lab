# When does adding a helper actually help?

[Plan](../field/paired/PLAN.md) · [Paired scorer](../field/paired/analyze.py) · [Raw command comparisons](../field/paired/raw/requests.jsonl) · [Input hashes](../field/paired/raw/sources.sha256)

**Keep the planner and proposal checker separable.** A larger helper recovered many missed commands and introduced two wrong proposals. Every tested fallback also preserved all four mistakes on the rule path. A mechanism invoked only when rules decline cannot correct an overconfident rule. Let a helper rank evidence or request a reread. Authorization, current identity and proof of what happened belong outside that choice.

## Which comparison is fair?

Across 57 saved inputs the command and pointing comparisons have the same task IDs, text and expected answers in both arms. Every one of the 184 command and 204 pointing replies on the model branches matched its corresponding model-only reply. Every rule branch matched the recorded rule answer. The matched comparison can be reconstructed exactly from the saved choices. It says nothing about which bytes generated them on another machine. There was no new inference, tuning, audio or dispatch. The tasks and labels were already visible.

The [command analysis](../field/paired/raw/requests.json) uses 160 utterances in 109 conversations. A complete conversation requires every turn to be exact. A prefix of a multi-step action, an action during conversation, an invalid action and an incorrect action count as wrong. An unneeded handoff or silence can lose correctness without proposing a wrong action. These are labeled proposals. An expected handoff can itself be the correct answer. No program executed a proposed command.

| Source of proposal | Exact / 160 | Wrong / 160 | Whole conversations / 109 | Multi-turn complete / 16 |
|---|---:|---:|---:|---:|
| Rules | 125 | 4 | 81 | 8 |
| Rules then Qwen 0.8B | 123 | 34 | 82 | 3 |
| Rules then LFM3 | 129 | 24 | 84 | 4 |
| Rules then Qwen 2B | 135 | 21 | 91 | 5 |
| Rules then Qwen 4B | 147 | 6 | 99 | 10 |

Each hybrid sent 46 of 160 turns to its model. The four model-only arms in that order scored 63/95, 77/62, 101/54 and 137/12 exact/wrong. Relative to rules the 4B hybrid gained 22 exact turns, lost none and added two wrong proposals. Resampling the 109 conversations as groups 5,000 times gives a paired central 95% interval of +7.91 to +20.37 percentage points for exact turns and 0.00 to +3.27 for wrong turns. These intervals describe the saved sample, including its authors' label choices. They do not cover a new language, app or client. The [separate adjudication](MODEL-CHECKS.md) and the original frozen pass bar remain separate.

## The hardest pointing set is the most revealing

Cells give exact / wrong, including guessing when the oracle says to ask. The remaining rows are missed opportunities to answer. Each column holds 120 tasks. Only 10, 22 and 19 of the 120 were passed to each model respectively.

| Proposer | [First](../field/paired/raw/point.json) | [Second](../field/paired/raw/point2.json) | [Third](../field/paired/raw/point3.json) |
|---|---:|---:|---:|
| Rule | 102 / 9 | 87 / 13 | 77 / 16 |
| With Qwen 0.8B | 103 / 14 | 93 / 23 | 82 / 23 |
| With LFM3 | 104 / 13 | 95 / 22 | 82 / 26 |
| With Qwen 2B | 105 / 11 | 95 / 17 | 83 / 19 |
| With Qwen 4B | 105 / 12 | 100 / 17 | 88 / 20 |

On the third set the 4B hybrid cut unnecessary questions from 27 to 12. Of the 15 recovered questions, 11 became correct and four became wrong. In the resulting 20 errors, 16 chose a wrong object and four guessed in ambiguity. Measure both sides of a question-saving rule. Do not turn a similarity score into permission.

## Cache and caller changes can change the answer

[Cache records](../field/paired/raw/cache.json) pair 40 common prompts, four model labels and two recorded machines. Within each machine repeating a fresh whole prompt produced zero textual changes in 320 pairs. Against the whole prompt, split and restored prefix each changed 38/320 texts and 29/320 normalized calls. Each comparison introduced six wrong proposals and repaired six. The split and restored answers themselves differed on four calls. Across machines the whole prompt differed on 16/160 normalized calls. Keep the cache configuration and the runner in the qualification identity. A lower count on the first prompt does not establish total cost.

[Service jobs](../field/paired/raw/jobs.json) pair 96 historical scenarios. The mixed and planner callers received identical first utterances on **0/96** pairs. For Qwen 2B each achieved 30/32 expected scenarios including stops, with 12/14 requested completions. The mixed Qwen 4B arm produced two extra notes. In this comparison the wording changed along with the caller. It cannot isolate the causal contribution of adding a helper. Preserve the original 288 jobs and [their actual effects](OUTCOMES.md).

## Reproduce from the repository root

Run in a directory with a new output name. Python's standard library suffices.

```sh
sha256sum -c field/paired/raw/sources.sha256
python3 -B field/paired/analyze.py fresh-pairs
diff -ru field/paired/raw fresh-pairs
```

For a prospective comparison pin the actual model file, runner, cache settings and client. Replay the same conversation with the same history through each arm. Mark missed work and overrun separately, including a change that arrives after Stop. A historical answer cannot qualify the absent model runner.
