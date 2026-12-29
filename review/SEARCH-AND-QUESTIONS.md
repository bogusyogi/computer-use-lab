# Spoken search and interruption audit

Follow-up to [6b61abd](FIELD.md). **The extra decode failed the latency trade-off.** It prevented both wrong held-out searches, preserved one correct search and needed clarification on 11 of 12 clips. It did not increase unaided completion. All browser destinations were mapped to the disposable local receiver.

## Where the two long searches failed

| Input for the original moon landing task | Parsed result | Local receiver |
|---|---|---|
| Typed reference | Correct navigation and search | Exact query |
| SLT recognition | “the new landing” | Wrong query, faithful to the recognized text |
| Kal recognition | “hm” | No dispatch |

The typed parser and browser executed all seven references correctly. The first observed divergence in each original failure was recognition. The parser cannot detect every plausible transcription error. The saved [original outcomes](../field/long.jsonl) were retained. The original study saved words rather than waveforms. Regenerating the two clips using the original offline pipeline reproduced both baseline transcripts. No microphone or personal audio was used.

## Bounded experiment

The [plan](../field/turns/plan.json) was written before recognition. Six new phrases were held out from tuning, with both synthetic voices per phrase. There was no external blind review or sealed model test. Each generated 16 kHz mono clip was decoded twice, once normally and once at 0.94 tempo. Both decodes used identical source PCM. In this explicit search mode, require two complete, identical Wikipedia search plans. Otherwise ask for a restatement before any action. No topic substitution, fuzzy match or model change.

| Held-out result | Original | Agreement |
|---|---:|---:|
| Exact unaided searches | 1 | 1 |
| Wrong searches | 2 | 0 |
| Holds | 9 | 11 |

The wrong queries were “the seller system” and “snow letter is sent”. Both were held. The correct green tea query still went through. The original columns classify the recorded plans, with every eligible search checked against the browser receiver. The new controller ran through the local browser harness. The second decode took a median 3,607 ms extra on this machine with two concurrent clip workers. This is offline process time, not interactive latency. The same decoder can agree with itself on a wrong answer. The sample does not estimate real-world safety.

**Row 60 advanced.** In the two development cases the controller withheld the request and accepted a synthetic cancel event. No page was served. In the held-out cases one request proceeded directly and 11 were held with no queued steps or receiver entries. Another client then supplied each full typed reference, and all 11 reached the correct destination. These are assisted recoveries. The harness supplies the restatement and cancellation events. It does not establish that a user heard a question, spoke again, or that a stop word was recognized. The paired route is a research adapter only.

[Typed pages](../field/turns/typed.jsonl) · [PCM hashes and transcripts](../field/turns/decoded.jsonl) · [paired decisions](../field/turns/paired.jsonl) · [browser and handoff receipts](../field/turns/live.jsonl)

## Row 62, question necessity

I classified the [13 distinct user phrasings](../field/turns/labels.json) against the task and approval policy independently of the original success labels. I had seen the previous results. This is one retrospective reviewer, without a blinded second rater. Each saved case is indexed by file and zero-based row in the [label ledger](../field/turns/necessity.json). The ledger includes input hashes. Required prompts, user answers, model clarification replies and playback are different observations.

- All 384 service rows were examined. There were 288 user-turn traces with 1,204 turns. The other 96 were script runs without user-turn traces. Script runs are excluded from the avoidable-question rate.
- **110 saved histories** were available, 80 in resume replies and 30 in user-turn replies. Each contained one necessary disambiguation and two approval prompts. Sales needed approval at the time it was selected. The correction superseded that choice and required fresh approval for Finance. These are 110 choice prompts and 220 approval prompts, not 220 grants. A draft question superseded before playback need not be spoken.
- **36 explicit avoidable replies** were found across 288 traces. Thirty asked for an invented document after a Finance confirmation, and six requested clarification of an ordinary status check. The same reply mirrored in a service record was counted only once. Six avoidable replies occurred across 100 dialogues with both verified effects, or 0.06 per such finish. Across all traces the rate was 0.125 per dialogue. The broader denominator exposes failures omitted by time-to-completion metrics.
- In 32 traces the first item remained selected after correction. Thirty then contained a Finance yes against a Sales selection. A stop and renewed confirmation are required in those cases. No archive was recorded. A missing clarification is not a successful low-interruption outcome. Fourteen repeated approvals were refused separately.

| Caller | Both effects / traces | Avoidable replies | On finishes |
|---|---:|---:|---:|
| Typed voice rules | 42 / 96 | 0 | 0 |
| Planner LFM3 | 0 / 32 | 0 | Undefined |
| Planner 2B | 14 / 32 | 2 | 2 |
| Planner 4B | 0 / 32 | 30 | Undefined |
| Mixed LFM3 | 14 / 32 | 0 | 0 |
| Mixed 2B | 14 / 32 | 2 | 2 |
| Mixed 4B | 16 / 32 | 2 | 2 |

The saved histories contain service state labels, not independent playback receipts. No audible interruption count, duration, timing or user annoyance is inferred. The smallest next check is to join prompt IDs to authorized playback start, stop and supersession events. Also score missed clarifications alongside needless ones. Live speech, native devices, VM restore and production integration retain the [existing blockers](../field/README.md). No paid calls, CI, training, new hardware session or release.

## Reproduction

From the repository root with the [previous environment](../field/README.md), run the following commands. The first four print new observations to stdout and consume the committed files for their inputs. In a disposable checkout redirect them to decoded.jsonl, typed.jsonl, paired.jsonl and live.jsonl respectively under field/turns to rebuild the chain. The fifth writes the label ledger to stdout. The final check validates the saved inputs, joins, receiver records, plan hash and decision bar.

```sh
export CU_CHROMIUM=/usr/bin/chromium
python3 -B field/turns/recognize.py
python3 -B field/turns/compare.py --typed
python3 -B field/turns/compare.py
python3 -B field/turns/live.py
python3 -B field/turns/necessity.py
python3 -B field/turns/verify.py
```

[Aggregate results](../field/turns/summary.json)
