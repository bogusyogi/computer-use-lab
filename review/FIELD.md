# What survived a controller change

Continuation of [a06013c](https://github.com/bogusyogi/computer-use-lab/commit/a06013c) after reviewing the f8eb705 findings, the retained handoff gap, [STATUS](STATUS.md), [CONTINUE](CONTINUE.md), [OWNERSHIP](OWNERSHIP.md) and [the pending-send test](BROWSER-HANDOFF.md). Scope is local, headless CUA research. The ZIP is a comparison point. This is not release qualification.

## One job across two applications

A script starts the job. A separate caller chooses a report. A new client corrects it to Finance. A fresh client with only the job ID cannot approve a question it never asked. The correcting client approves. In the speech arms the first selection, correction and approval pass through FFmpeg Flite audio and the PocketSphinx English recognizer, then the rules caller. The harness passes saved recognition output without editing it. A separate client resumes after process death. This exercises a real acoustic model and deterministic controller. It does not exercise a live microphone, a language model planning the same job, or audio playback.

Chromium has two similar reports in one window. During the job the test moves focus to the other tab and appends an outside edit to the intended file. A separate Qt process owns two same-title tabs with unsaved drafts. The independent checks are the report receiver's POST list, both files, both live text buffers, the visible editor tab, browser window IDs, focus events and the offscreen clipboard. The editor exports its own buffer contents for comparison. This is a cooperative fixture protocol, not OS-wide accessibility.

| Final Qt arm | Expected and observed | Receiver and note |
|---|---|---|
| Tab reorder | Pass, completed | One Finance archive, one reference on disk and in the intended draft |
| Overwrite dialog | Pass, stopped for user | One archive, no note, dialog retained focus |
| Callback before save | Pass, stopped for conflict | One archive, no note |
| Callback after disk write | Pass, stopped with partial save | One archive, one on disk, zero in draft |
| Synthetic speech, crash after Archive | Pass, resumed and completed | One archive, one on disk and in draft |
| Synthetic speech, crash after Save | Pass, reconciled and completed | One archive, one on disk and in draft |

[Six final observations](../field/verified.jsonl) comprise three completions and three expected stops, one trial each. All retained the other draft, the outside edit, and the offscreen clipboard. No blur or visibility event occurred in the monitored interval from pre-press to 300 ms after terminal observation. No system clipboard, physical pointer or user display was sampled. In the [initial controller trials](../field/chain.jsonl) a typed cancellation and a recognized cancellation after Archive each left one archive and zero references. Those early trials recorded focus samples only.

### Why the changes matter

- The [closed-file baseline](../field/desktop.jsonl) reported done in all four runs. Only the explicit post-job merge arm showed the reference in the open draft. The declared editor route now checks the live target and revision, writes through the existing Linux file adapter and verifies the merge before completion. It is enabled only for this lab's opt-in Qt fixture. It assumes append-only outside edits, a single live editor and a trusted local channel. Draft-only text stays unsaved.
- [A late edit](../field/late-before.jsonl) exposed a false “not done” receipt. The file already held the note. The [repair](../field/late-after.jsonl) marks the save partial. If both copies already agree on recovery, [the old stop](../field/save-before.jsonl) becomes [a verified completion](../field/save-after.jsonl). A restarted editor that lost its own memory still needs independent reconciliation.
- [A blur event](../field/focus-before.jsonl) was visible even when three focus samples were positive. The browser now requests a background tab and binds the exact returned target. The [focused rerun](../field/focus-after.jsonl) had no interruption. Chromium CDP is the only browser driver tested here.

## Mapping and visual evidence

| Method | Observed outcome | Decision |
|---|---|---|
| Chromium live AX lookup | 8/10 expected, four commands completed | Two hidden commands unavailable |
| Checked map alone | 6/10 expected, two completed | Also lost reordered controls |
| Declared path plus live lookup | 10/10 expected, six completed | Use where the opener is known |
| Checked map plus declared path | 10/10 expected, six completed | No demonstrated gain over declared path |

[Forty rows](../field/map.jsonl) cross two new local panels with five changes. Four holds per arm are required for duplicate and missing labels. All other holds count as misses. The role locator executes after the Chromium AX query. Map construction makes no presses. No wrong receiver records. These fixtures share one implementation and are not a blinded population of apps.

[Installed catalog and real application](../field/native.jsonl). Six approved system launch descriptors, no home directory scan. Substring selection matched 10/12 queries. Character n-gram hashing matched 9/12 and chose an editor on ambiguous “editor”. It missed two paraphrases. Scores only proposed candidates. This is a lexical alternative, not a trained semantic embedding. Inkscape 1.4 separately exported generated chart objects in fresh files. The PNG center pixel identified which object it exported. Ordinal selection matched 1/4, checked saved ID 3/4, and unique live label 4/4 including the required ambiguity hold. This is a native command interface. GTK initialization warnings occurred without blocking the PNG exports.

[Ten chart observations](../field/chart.jsonl). Two AX labels sufficed, two charts required the exported data, and two contradictory labels were held. Four charts used Tesseract on generated 220 × 116 canvas regions. Two changing charts needed a third observation for two matching reads. The single first reads would have been stale. This is ten local regions total and no desktop captures. The distribution is constructed, so it cannot estimate how much of a real workload needs vision.

## Speech and incomplete answers

[First 20](../field/speech.jsonl) and [eight additional](../field/additional.jsonl) synthetic clips. SLT matched 10/14 phrases literally, Kal 0/14. The successful short approval was selected after observing errors on the longer version. No generalization claim follows. [Short navigation](../field/route.jsonl) reached the loopback destination for SLT and asked once without navigating for Kal. [Long navigation](../field/long.jsonl) failed for both. SLT searched for “the new landing” instead of “the moon landing”. Kal issued no navigation. Grammatical completeness does not guarantee correct arguments. Hold uncertain names and destinations for readback. No recognition scores or microphone timings were available. The stop phrase was unchanged.

[Recount](../field/rescore.json) on the 160 public requests in 109 conversation groups, using the original score and a supplementary exact-argument grade. The final sealed test remains untouched. The 25 ordinary turns include instructions not to act. A malformed chain containing an action still counts as a proposed action. These are text proposals, not executed actions.

| Strategy | Published right | Published wrong including talk | Strict right | Any wrong action | Actions on ordinary turns | Incomplete correct prefixes | Invalid structure |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rules | 127 | 2 | 125 | 4 | 0 | 1 | 0 |
| Rules + Qwen 0.8B | 125 | 31 | 123 | 34 | 5 | 1 | 5 |
| Rules + LFM3 1.7B | 131 | 22 | 129 | 24 | 1 | 1 | 3 |
| Rules + Qwen 2B | 137 | 19 | 135 | 21 | 0 | 2 | 4 |
| Rules + Qwen 4B | 149 | 4 | 147 | 6 | 0 | 1 | 0 |

Risk columns overlap. Explicit “agent” outputs cannot be distinguished from parse failures in normalized files. No score for intent to delegate is justified there. The saved raw prompt-cache study contains 1,280 outputs on 40 repeated development examples. All parsed as JSON. Ten failed the structural checks and 28 were a strict shorter prefix of the expected action sequence. Artificially cutting one final character rejected all 1,280. This is a sensitivity control. It does not measure real truncation rates. No ordinary-turn rows were present in that raw subset.

Three thousand paired conversation resamples give the 4B hybrid a strict accuracy difference of +7.98 to +20.26 percentage points at the central 95% interval. The other hybrids' intervals include zero. The 4B result still increases wrong proposals. Replaying checked rules before the saved 4B model-alone proposals yielded 148 exact and five wrong actions. This is an offline routing comparison with shared examples, not a live inference result.

[Pointing agreement](../field/consensus.jsonl) across three different sets of 120. Code had 266 right, 38 wrong or guessed and 56 unnecessary questions. The 4B hybrid gave 293, 49 and 18. Requiring agreement of code and model alone gave 250, 12 and 98. Retain disagreement as a reason to seek evidence for consequential choices. These sets changed during development. The totals are descriptive.

[Saved journey interruptions](../field/interruptions.json). Script and typed voice each matched 96/96 service scenarios, including only 42 two-effect completions and 18 archive-only outcomes. For mixed 2B, 14/32 had both effects and 12 met every criterion. Two clarification replies on finished jobs give 0.143 per finished job. The 4B planner alone had 30 clarification replies and zero finishes. Its per-finish rate is undefined. A reply with an ask field is a proxy for interruption. The files cannot show whether it was audible, avoidable or useful. Score that separately before choosing a planner.

See [remaining gates and reproduction](../field/README.md).
