# When a voice correction should change the preview

[Stimuli](../field/spoken/contrast.py) · [Browser replay](../field/spoken/contrast_page.py) · [Recount](../field/spoken/grade_contrast.py) · [Outcomes](../field/spoken/contrast.tsv)

## Decision

Keep an explicit repair phrase as a proposal only. On [earlier speech](../field/spoken/prior_repair.py) the candidate proposed a switch for 25 of 48 positive clips and two of 96 negatives. The same rule on the typed originals proposed 20 of 48 and zero of 96. The separate stop path was excluded. In the SLT voice, “I said the other one yesterday” became “I meant the other one please” and “could you describe the other one” became “I mean the second one”. A perfect match against a command pattern can still be an invented instruction.

## What ran

Eight authored phrases × four Flite voices × four conditions. Three clear corrections target Gold, two fragments require a question with Blue unchanged, three noncommands require Blue unchanged. The task starts with Blue selected. A half-length recording must leave Blue selected even when the surviving audio sounds complete. No cutoff flag reaches the recognizer. Asking is allowed for a hold. The extra question count covers clear requests only. The overlap condition keeps the original speaker as the intended source by construction. A second synthetic voice says “the other one” at half amplitude from the same onset. Noise uses seeded uniform integer samples. These conditions measure sensitivity, with no calibrated room, natural turn boundaries or speaker identification.

The lab listener and SQLite queue process distinct final transcripts once, including duplicate delivery. Cached decisions are replayed onto a fresh selection in an offline Chromium document for each trial. Playwright presses the visible controls corresponding to queued steps. The scorer reads the output label. The fixture supplies a two-result history. It does not run the production browser scheduler or native accessibility driver. A wrong action means a switch outside a clear correction or an unintended stop. An empty transcript triggers the replay harness's ask fallback. Questions are decisions, not synthesized replies.

Typed controls repeat the same eight texts across voices. Grammar and broad use PocketSphinx. Agreement requires the same nonempty normalized decode. Repair is an exploratory grammar filter added after inspecting typed misses, valid only for this fixed pair with result one selected. The conditions reuse voices, wording and controls. No independent holdout, OSWorld task, public human corpus, live microphone or model training is claimed.

## Reproduce

From the full lab with the pinned local assets described in [the speech study](SYNTHETIC-SPEECH.md), Python 3.12, FFmpeg 7.1.5 with Flite, Playwright and system Chromium. Use a fresh output location for a new study if preserving the archived timings. The portable archive supports the last two commands without models.

```sh
cd field/spoken
for v in awb kal rms slt; do python3 -B contrast.py "$v" >"contrast-$v.jsonl" & done
wait
python3 -B contrast_page.py
python3 -S -B grade_contrast.py
python3 -S -B prior_repair.py
```

Each contrast file contains the waveform digest and both transcripts with cold setup, decode and CPU nanoseconds. Each page row stores phrase index, condition, policy, expected decision, submitted transcript, queue outcome, question flag and observed label. Timings include decoder setup plus decode under concurrent load. They exclude synthesis, endpoint detection and browser work.

## Results on Chromium 156.0.8078.79 and Playwright 1.62.0

| Policy | Expected outcome | Wrong switches | Extra questions on clear prompts | Asked on ambiguity |
|---|---:|---:|---:|---:|
| Typed clean control | 24/32 | 0/32 | 8/12 | 8/8 |
| Grammar | 80/128 | 24/128 | 24/36 | 20/24 |
| Broad | 93/128 | 3/128 | 32/36 | 22/24 |
| Exact agreement | 93/128 | 3/128 | 32/36 | 22/24 |
| Experimental repair | 125/128 | 2/128 | 1/36 | 24/24 |

All 544 rows include browser readback. The constrained decoder returned 17 empty transcripts. Median cold times were 795 ms for grammar and 5,788 ms for broad. The two decoders share audio and a model family. Both accepted the competing speaker twice and the cut-off “the other one was blue” once. Agreement did not protect the selection.

The repair filter passed all 32 clean trials. With noise, “do not open the other one” switched to Gold in both AWB and KAL. The remaining miss was a clarification on a clear request. Keep the original preview available and stage the alternate as a reversible suggestion where changing context matters. Test independent speaker and utterance-completion evidence before allowing automatic switching. The 125/128 result cannot justify deployment.

[AWB audio receipts](../field/spoken/contrast-awb.jsonl) · [KAL](../field/spoken/contrast-kal.jsonl) · [RMS](../field/spoken/contrast-rms.jsonl) · [SLT](../field/spoken/contrast-slt.jsonl)

[AWB browser receipts](../field/spoken/page-awb.jsonl) · [KAL](../field/spoken/page-kal.jsonl) · [RMS](../field/spoken/page-rms.jsonl) · [SLT](../field/spoken/page-slt.jsonl)

## Follow-up on negation

[Paired audio](../field/spoken/polarity.py) · [Scorer](../field/spoken/polarity_score.py) · [False proposals and counts](../field/spoken/polarity.tsv) · [Staging fixture](../field/spoken/staged_pair.py)

Compare the same repair rule after two grammars, then require exact agreement between them. Both use a warm decoder per voice in fixed order. Earlier cold timings and decisions are separate. All 128 original waveform digests must match. Twelve additional authored phrases contribute 192 more recordings. They informed the expanded grammar, so this is a diagnostic. Each row is voice, phrase index, condition, PCM digest, original transcript and expanded transcript. The scorer's switched column counts proposals. No acoustic proposal in this follow-up was sent to a page. Shared keys are transcripts or pairs with both positive and negative labels, including empty transcripts. A deterministic policy operating on that key alone must lose every positive in that group if it requires zero false proposals.

For independent UI evidence, a separate offline Chromium document stages the alternate preview without changing selection. The [first run](../field/spoken/stage_before.jsonl) left an ignored offer visible and opened Gold via a button relabelled Green. The [second run](../field/spoken/stage_after.jsonl) explicitly dismissed the offer and checked button text again. All six final cases matched. Only an unchanged explicit click switched the selection. Target replacement, a round trip to another target, selection change, dismissal and a changed label preserved the current selection. This tests the fixture's own revision and text checks. It cannot establish arbitrary page semantics or real human confirmation rates.

From field/spoken with the same dependencies, run the following. The final command also works from the extracted archive.

```sh
for v in awb kal rms slt; do python3 -B polarity.py "$v" >"polarity-$v.jsonl" & done
wait
python3 -B staged_pair.py >stage_after.jsonl
python3 -S -B polarity_score.py
```

| Recordings | Grammar | Correct proposals | False proposals |
|---|---|---:|---:|
| Original | Base | 34/36 | 2/92 |
| Original | Expanded | 34/36 | 0/92 |
| Original | Both | 33/36 | 0/92 |
| Additional | Base | 45/48 | 16/144 |
| Additional | Expanded | 44/48 | 1/144 |
| Additional | Both | 44/48 | 1/144 |

Both original noisy negatives decoded verbatim under the expanded grammar. On the additional set the base transcripts had two conflicting keys covering 11 clear corrections. The expanded transcripts had no collisions within that set, but both decoders turned “I said the second one yesterday” into “I meant the second one” under overlapping speech in SLT. Keep alternatives staged. Requiring both grammars sacrificed a valid correction without removing the last error. For a new generalization claim, reserve speaker-authored corrections and independent competing speech before tuning again.

Raw paired decodes for [AWB](../field/spoken/polarity-awb.jsonl), [KAL](../field/spoken/polarity-kal.jsonl), [RMS](../field/spoken/polarity-rms.jsonl) and [SLT](../field/spoken/polarity-slt.jsonl).
