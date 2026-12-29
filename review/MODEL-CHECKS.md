# A second opinion can share the same mistake

**Retain object and scope checks even when every model agrees.** Four standalone models and the current rule made the identical wrong choice on three of the 120 point3 cases. Two of the three were marked undo unavailable. Requiring all five to agree reduced 16 wrong choices or guesses to three, at the cost of increasing unnecessary questions from 27 to 73.

[Comparison specified at 930a8a5](../field/pointing/ALL-MODELS.md) · [source and scores](../field/pointing/all-models.json) · [comparison code](../field/pointing/all_models.py) · [second calculation](../field/pointing/verify_models.py)

## Three common errors

| Case | What all five selected | What the instruction required |
|---|---|---|
| s014 | Image two on the screen | The second image previously viewed was image four. The clicks were 1, 4, 2 with Undo between visits. |
| s097 | The first quiz link | “Hand in” required the Submit operation belonging to that quiz. A content link and its command are different objects. |
| s119 | Delete beside the top clip | The person excluded the top one. Two other candidates remained. Ask which one. |

The first requires typed interaction history with stable object references. The second requires an object-to-command relation. The third requires an exclusion and a uniqueness check. The [earlier relation rule](POINTING-TRANSFER.md) already held s119. A [fitted diagnostic](BINDING.md) projected s097 onto its button. Those facts explain possible improvements. No combined treatment has an independent generalization result.

## The comparison

Nine historical output files per set, each with 120 tightly aligned IDs, utterances and expected choices. Three public sets, 3,240 raw stored predictions. The scorer adds two existing rule variants and nine agreement policies per set. A separate script recomputed 60 summaries over 7,200 decisions including derived ones. There are 360 original examples. **No new model was run.** Historical Qwen 0.8B and LFM3 1.7B used Q8 and the larger Qwen models Q4. The planner comparison and training test remain separate.

Each cell below gives **exact / wrong / extra question** on the same 120 point3 inputs. A correct clarification is exact. Wrong includes guessing when the target was ambiguous. No invalid choice was present. The earlier hybrid used its own version of the rule before consulting a model. Agreement uses the saved standalone answer and asks on disagreement.

| Saved model | Alone | Historical hybrid | Agree with current rule | Agree with relation rule |
|---|---:|---:|---:|---:|
| Qwen 0.8B | 45 / 68 / 7 | 82 / 23 / 15 | 50 / 7 / 63 | 53 / 6 / 61 |
| LFM3 1.7B | 51 / 69 / 0 | 82 / 26 / 12 | 55 / 9 / 56 | 57 / 8 / 55 |
| Qwen 2B | 55 / 37 / 28 | 83 / 19 / 18 | 55 / 7 / 58 | 58 / 6 / 56 |
| Qwen 4B | 83 / 36 / 1 | 88 / 20 / 12 | 72 / 5 / 43 | 75 / 4 / 41 |

The current rule scored 77 / 16 / 27. Its relation variant scored 81 / 14 / 25. Agreeing with that variant and 4B prevented ten wrong choices relative to the relation rule at the cost of 16 additional questions. The trade pays only if avoiding one wrong proposal is worth more than 1.6 extra replies, ignoring inference cost. Three of the four residual errors were on the 60 no-undo cases. A high-impact route needs different evidence before dispatch.

At a hypothetical penalty of five questions for a wrong selection, the losses for the current rule, relation variant, relation plus 4B agreement, and unanimity were 107, 95, 61 and 88. At equal cost they were 43, 39, 45 and 76. This dependence on preferences is material. No threshold is chosen for a user.

## What another model cannot supply

At least one standalone prediction could correct 29 of the 43 current-rule misses on point3. Selecting the right suggestion requires evidence the runtime may not have. In 12 cases none of the raw predictions, current rule or relation rule proposed the labelled answer. A fallback that only selects from the proposed candidates cannot correct those examples.

The earlier public sets were used during rule development. The current rule scored 119 / 0 / 1 on point and 87 / 13 / 20 on point2. Unanimity scored 62 / 0 / 58 and 47 / 2 / 71. The effect varies sharply with the set. These examples were inspected during the wider study. Scope, language and risk must be reserved independently before another comparison. Keep a model's proposal separate from the host's authority to act.

~~~sh
python3 -B field/pointing/verify_models.py
~~~
