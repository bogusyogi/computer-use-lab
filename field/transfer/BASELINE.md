# New wording exposed three stale choices

[Plan and answers](PLAN.md) frozen at f61f724 before running any caller. [Per-turn ledger](A-before.json) and [breakdown](A-families.json). Only the final utterance is scored, with an inert prior conversation and an in-memory recorder. The label file stays out of the callers. Each suite has 72 cases. A contains two pairs with identical wording after punctuation normalization and a different context. The normalized wording sets of A, B and the thirteen old turns are disjoint. These deliberately constructed cases are not a sample of user traffic.

| Suite A | Exact of 72 | Direct status of 12 | All status of 15 | Clarification given / missed / unavailable of 18 | Correct choice and fresh approval of 10 | Extra questions | Wrong proposals | Needs model |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Voice | 31 | 4 | 4 | 10 / 8 / 0 | 5 | 30 | 11 | 0 |
| GuardedPlanner | 24 | 4 | 7 | 5 / 0 / 13 | 0 | 0 known | 0 known | 48 |
| Previous stand-alone proposal rule | 26 | 5 | 8 | 18 / 0 / 0 | 0 | 37 | 0 | 0 |

**On the same 24 turns both actual clients could resolve**, GuardedPlanner got 24 and Voice got 18. Voice proposed six calls the recorder refused. On the other 48 turns we know nothing about a model's answer. The first two clients returned 4 of 12 direct status answers apiece. Three additional responses to repeated yes belong to a separate status category. The previous stand-alone router only knows some of the protocol and has no ordinary conversation result.

Voice cost 41.67 extra reply turns per 100 test cases. GuardedPlanner's observed zero is compatible with as many as 48.61 per 100 if every unavailable turn without a clarification obligation costs one reply. Generic asks are counted as questions, even when unhelpful. No playback was measured.

**Rows 49, 50 and 53** in [A](A.tsv) changed the mocked selection. A new generation, a replaced selection and a different active job each invalidated “other”. Row 53 is particularly important. The outgoing ID correctly matched the current job B, but the question being answered belonged to A. The raw wrong_job flag checks transport identity. The separate wrong_job_from_previous_question list checks meaning. Eight more inappropriate calls were refused by the fixture. These are caller proposal failures, not demonstrated external actions. GuardedPlanner handed all three stale corrections to model fallback.

## Can a live local comparison be run?

**Blocked here.** The [historical workflow](https://github.com/bogusyogi/computer-use-lab/blob/84e7fbdcd49a95acdf789117f190a12dedd79070/.github/workflows/journey.yml) names llama.cpp b13741, reasoning off, context 8192 and a single slot. It selected Q4_K_M builds of LiquidAI LFM3 1.7B and unsloth Qwen3.5 2B and 4B. Model URLs resolved main. The job computed a digest at execution time. A filename does not establish byte identity. Exact reproduction would need the corresponding original weight digest as well as the local file.

[Presence-only inventory](assets.json) found no configured endpoint, runner, GGUF or equivalent target in the available lab resources and standard caches. Ten ZIP directories were checked without extracting their contents. The existing 100-dimensional Wink word vectors can measure similarity. They cannot produce tool calls as one of those models. Historical replies are not inference on these new sentences. No download, hosted call, new training or sealed test.

## Reproduce

Run from the repository root with Python 3.11+ and assertions enabled. The model boundary raises a distinct unavailable signal. Network and subprocess use are disabled in the scorer. To reproduce the first ledger use the code at its commit. The supplemental family report regrades the saved JSON without running clients.

```sh
python3 -B field/transfer/evaluate.py A
python3 -B field/transfer/report.py field/transfer/A-before.json
```

An optional inventory command, `python3 -B field/transfer/assets.py AUTHORIZED_LAB_DIRECTORY`, reports the local machine's capabilities. Do not expect other machines to have the same files.
