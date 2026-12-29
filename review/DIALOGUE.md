# Confirmation and status regressions

**Keep the job binding. Trial the guarded planner separately.** All effects here were mocked. The strongest finding came from the existing clients. Both Voice and Stream carried an answer from one job into a proposal for another. Their service may refuse it. No wrong external action was demonstrated.

## Row 62 — frozen replay

[Plan](../field/dialogue/PLAN.md) and [split](../field/dialogue/split.json) were pushed at 3156c14 before implementation. [Development](../field/dialogue/dev.json) and [test](../field/dialogue/test.json) receipts were pushed at 5059ab2. The two halves total 1,204 turns. The same reviewer knew prior results, the wording repeats and all cases use the same fixture. The split isolates scenario families only. No new author, speaker or independently labelled prompts.

| Reserved 144 dialogues | Saved | Offline proposal |
|---|---:|---:|
| Unnecessary document asks after matching confirmation | 16 | 0 |
| Clarifications on 14 ordinary status requests | 6 | 0 |
| Wrong selection after correction | 16 | 0 |
| Matching affirmative responses retained for validation | 112 | 112 |
| Missed mandatory correction prompts out of 144 | incomplete evidence | 0 |
| Missed renewals after 16 saved mismatches | incomplete evidence | 0 |
| Wrong-job proposals or invalid validations | incomplete evidence | 0 |

The proposal layer preserves the initial report choice and Sales approval as inputs. It asks again for Finance after “the other one”. Each next turn uses the original recorded selection, even if the proposed correction differed. That exposes all 16 mismatch cases. Fourteen repeated approvals went to status. Only 86 histories show all three original questions, leaving 58 reserved and 144 development histories unobserved. None establishes playback. Zero missed modeled prompts does not prove the user heard a question. The recorded replies often lack a job ID. Identity, current phase and liveness in this replay are fixture assumptions. No completion credit for a validation request.

On development, 14 document detours fell to zero, all 14 required renewals were requested and 98 matching positives were retained. No development status requests existed. Across both halves 30 avoidable document questions came from planner Qwen 4B. Status detours split two each across planner Qwen 2B and mixed Qwen 2B and 4B. All 32 wrong corrections were planner LFM3. These are paired routing interventions on saved inputs. Model performance, cost and latency remain unmeasured here.

## Row 60 — controller transfer and stale answers

The [factorial receipt](../field/dialogue/handoff.json) covers 96 conditions each for the original controller and a successor inheriting the same binding. In **each** pass the last-active shortcut proposed four wrong-job validations, seven invalid validations overall and 36 proposals of any kind for another job, including status. It missed 39 of 63 required questions. Pinning the original binding reduced each error count to zero, kept the one valid request and added no extra questions. All 15 additional probes matched. The shortcut is a deliberately weak comparison. Two controller copies exercise the same conditions twice.

[Before](../field/dialogue/before.json), a second begin left the first question cached. Both clients proposed allow on job 2 without a new choice. V and S were temporary reset adapters. [After](../field/dialogue/after.json), both clients held a second begin and a direct job change, retained the original and fresh valid cases and read status correctly. The shared client clears stale choices, records the asking job and checks it before proposing approval. The ordinary status grammar now also accepts “How far along are you?”. Historical scores remain unchanged.

## Row 58 — actual parser with a mock ledger

[GuardedPlanner](../journey/callers.py) is an opt-in caller named guarded. The original Planner remains the baseline. The [wired check](../field/dialogue/wired.json) seeds the job and first selection and runs all subsequent saved words through the client, including prefixes. Unlike frozen replay it advances the mock selection. It produced 288 Finance corrections, 270 validation requests and 14 read-only repeats. All 14 status, 14 hush and 28 cancellation turns matched. Each of 288 changed-generation pairs held both the old yes and correction. When generation changed between read and proposal the recorder refused the conditional correction and saw no subsequent approval.

This is follow-up development. The initial wired version fell through to the unavailable planner for fixture wording. Hush and cancel paraphrases were added after inspection. These results are **in-sample**. The mock represents a pending confirmation after selection and does not replay clocks, recovery, authorization or effects. The richer owner, document and liveness checks in the standalone matrix are not all exposed by the client status API. The service remains authoritative. A fresh paired planner run needs a local model endpoint. Playback needs actual timestamped audio events. Neither exists in the saved turn data.

## Reproduce from the repository root

Use Python 3.11+ with assertions enabled. Compare stdout with the corresponding JSON receipts. The before file is historical. The caller self-test and client probes use recorders only.

```sh
python3 -B field/dialogue/freeze.py | cmp - field/dialogue/split.json
python3 -B field/dialogue/replay.py dev
python3 -B field/dialogue/replay.py test
python3 -B field/dialogue/handoff.py
python3 -B journey/callers.py selftest
python3 -B field/dialogue/client.py
python3 -B field/dialogue/wired.py
```

No live planner, hardware, external service, playback or OS journey was run. Gate was unavailable. The extra decode at 8eb7250 remains a failed latency trade-off. No change to speech recognition or the stop phrase.
