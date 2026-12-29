# When should speech pause typing?

**A reversible pause bought time to check the final turn.** In a local scratch field the pause reduced 92 post-onset characters to eight across four clean Stop clips on the source clock. It also interrupted every one of the other 144 clips. Use this only on an explicitly enrolled command channel with an independent manual Stop. Unattributed conversation cannot authorize a change.

[Plan](../field/keyword/PLAN.md) · [State test](../field/keyword/STATE.md) · [Pause policy](../field/keyword/PAUSE.md) · [Detection, selection and browser results](../field/keyword/results.json) · [Pause results](../field/keyword/pause.json) · [Original scripts](../field/spoken/scripts.tsv)

## Does agreement justify a correction?

Four synthetic Flite voices each read 37 phrases. There are four Stops, 48 corrections and 96 other turns. Render the identical sources at original speed, at 1.22 times tempo and with deterministic noise targeting 12 dB whole-clip SNR. The latter two are transformations of the same 148, with paired PCM hashes. There are also 120 two-turn tracks and four paired mixes. The [321 unique transcripts](../field/keyword/actions.jsonl) went through the service's page listener and queue. These are proposed selections. No real browsing or task occurred.

| Condition | Grammar correct / 48 | Wrong moves | Agreement correct / 48 | Wrong moves | Stop hits / 4 | False Stops / 144 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 28 | 6 | 23 | 0 | 4 | 0 |
| Faster | 29 | 7 | 21 | 0 | 4 | 0 |
| Noise | 27 | 13 | 1 | 1 | 0 | 2 |

Here Stop is the exact constrained final from the **isolated** decode. The other decisions require either exact transcript agreement or the same admitted operation. Both agreement rules gave the same totals. Neither proves intent. In noisy conditions an agreement rule accepted just two selections, one wrong. An unresolved turn must leave the previous selection unchanged. The same mixed waveform can be paired with opposite intended speakers. Without separate owner evidence no transcript makes that choice well-defined.

## The exact phrase stays “Zephyr stop”

- The fresh PocketSphinx keyphrase detector at `1e-30` missed all four clean positives and all 40 positive two-turn tracks. The “weather” diagnostic on the same voice set found 4/4. At `1e-40` the dedicated spotter found 7/40 positive pairs and still missed all four clean isolated Stops.
- Keeping one decoder warm changed the answer. In one fixed order it found two clean positives. In reverse it found three with one false positive. Changing the order changed results, which rules out treating every independent cold clip as an always-on session. There is no causal diagnosis of the decoder's internal adaptation.
- Three consecutive exact partial results in 30 ms frames detected 3/4 clean Stops and falsely triggered on three “Zephyr start” clips. Those three false partials later withdrew. The continuously decoded paired recordings yielded 0/40 from this rule. The final of that incremental path is a different observation from an already isolated utterance.
- Segmenting before final recognition with the earlier 150 ms / 0.79 endpointer recovered 34/40 paired Stops with zero false Stops on 80 negative tracks. Isolated clean and faster clips each gave 4/4 with zero false Stops on 144 negatives. The segmented noisy arm gave 0/4 with one false Stop on 144 negatives and ten missing final texts. Keep blanks, early detections and uncertainty in the denominator. These scripted negatives cannot estimate false activations per hour.

## What reached a field?

[Default and oracle controls](../field/keyword/strokes.jsonl) and [incremental runs](../field/keyword/state/typing.jsonl) cover 72 ephemeral Chromium typing tests. Each detector used the four positives and 12 close negatives at one or eight characters per release. The oracle has only the eight positive controls. Playback is simulated at one character per 60 ms of **source** time with batched releases, with an actual local textarea and SQLite Stop acknowledgements. Four positive clips produced 129 typed characters at batch size one versus 147 at eight on the incremental path. It missed one and falsely interrupted three of 12 negatives at each size. No character was issued after acknowledgement. A Stop never detected has no acknowledgement.

The [separate pause experiment](../field/keyword/pauses/browser.jsonl) ran 28 checks. Four true Stops interrupted typing. Twelve near misses resumed on an unchanged field. In the paired twelve trials, an edit during the pause prevented every further character. No catch-up burst was applied. The policy rechecks the original owner, field and draft before it can resume. The speaker's physical reaction time, microphone latency and OS scheduling remain unmeasured.

| Source-clock policy | Clean characters after onset / four clips | Withheld typing opportunities on negatives | Paired characters after second onset / 40 |
|---|---:|---:|---:|
| Wait for segmented final | 92 | 110/7,608 | 1,046 |
| Pause at activity, check final | 8 | 3,719/7,608 | 189 |

Adding the recorded isolated processing delay moved the clean totals to 105 and eight. Pausing held 4,340 of 7,608 negative ticks on that calculation. These are counters over the supplied timeline. They exclude competing apps, acoustic echo, accents, privacy enrollment and physical input already buffered by the OS. The [separate report interrupt](REPORT-FLOW.md) handles the downstream job once an enrolled host requests a stop. Neither experiment demonstrates a live voice command.

## Recount without audio or model files

```sh
python3 -B field/keyword/check.py field/keyword | cmp - field/keyword/results.json
python3 -B field/keyword/check_pause.py field/keyword | cmp - field/keyword/pause.json
```

Regeneration uses the Linux x86-64 CPython 3.12.14 PocketSphinx 5.0.4 assets named in [the original decode](../field/spoken/decode.py), FFmpeg 7.1.5 with Flite and a sandboxed local Chromium with Python Playwright. Use the [measurement revision](https://github.com/bogusyogi/computer-use-lab/tree/88db4b2853576ee75c7e9d2750665afa4b0f3a1c) to avoid drift in the listener. Waveforms stay in memory. The packaged records include hashes, decisions, bounded synthetic speech and timings. Machine timings can change. The wheel and models are excluded.

```sh
sha256sum -c field/spoken/model.sha256
mkdir -p fresh/{raw,state,pauses}
for v in awb kal rms slt; do
  python3 -I -S -B field/keyword/render.py "$v" fresh/raw
done
python3 -B field/keyword/dedupe.py fresh/raw fresh/actions.jsonl
python3 -B field/keyword/strokes.py fresh/strokes.jsonl
for k in plain fast noise paired controls; do
  python3 -I -S -B field/keyword/state.py "$k" "fresh/state/$k.jsonl"
done
python3 -B field/keyword/state.py typing fresh/state/typing.jsonl
for v in awb kal rms slt; do
  python3 -I -S -B field/keyword/pause.py "$v" "fresh/pauses/$v.jsonl"
done
python3 -B field/keyword/pause_browser.py fresh/pauses fresh/pauses/browser.jsonl
python3 -B field/keyword/check.py fresh
python3 -B field/keyword/check_pause.py fresh
```
