# A recognizer can invent a correction

**Do not let a constrained decoder move the selection by itself.** Every voice rendered “the other one was blue”. The small grammar returned “the other one please” all four times. The current page listener queued a return and a selection of preview two. Both the listener and its one-use protection behaved consistently with the words received. The words were wrong.

[Precommitment](../field/spoken/PLAN.md) · [scripts and expected behavior](../field/spoken/scripts.tsv) · [single-phrase results](../field/spoken/results.json) · [timing](../field/spoken/timing.json) · [continuous recognition](../field/spoken/continuous.json) · [recorded segment intervals](../field/spoken/raw/segments.jsonl)

## Three policies tied on the headline

Four offline Flite voices each rendered the same 37 artificial phrases. “Correct” means exactly the expected **queue** outcome, including a required hold. No browser worker or actual device ran. Stop here means an exact diagnostic transcript match of “Zephyr stop” followed by an inert host Stop. The production keyword spotter was neither run nor changed.

| Input | Text exact / 148 | Correct outcome / 148 | Intended correction / 48 | Wrong change / 96 holds | Stop / 4 | False stop / 144 | Question flags / 148 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Typed control | 148 | 124 | 28 | 4 | 4 | 0 | 112 |
| Broad English | 88 | 116 | 23 | 3 | 0 | 0 | 122 |
| Small grammar | 74 | 116 | 29 | 13 | 4 | 0 | 102 |
| Exact transcript agreement | 45 | 116 | 23 | 3 | 0 | 0 | 122 |

The typed failures reveal a second limitation. The specialized page listener accepts a narrow correction. It cannot route every legitimate reformulation. It treated n22 (“the other”) as complete. The script deliberately labels it a truncated turn. That label is debatable without independent end-of-turn evidence. Removing those four examples leaves zero wrong changes for typed, broad and agreement, and **9/92** for the grammar. All four methods missed useful corrections. The agreement controller supplied no accepted transcript on 103 turns. Its question flags include 103 simulated restatement requests. These flags are neither audible playback nor a count of avoidable interruptions. Use the [separate controlled question test](PREVIEW-BENCH.md) for that measure.

| Voice | Broad correct / wrong changes | Grammar correct / wrong changes | Agreement correct / wrong changes |
|---|---:|---:|---:|
| awb | 7 / 1 | 8 / 2 | 7 / 1 |
| kal | 3 / 1 | 7 / 4 | 3 / 1 |
| rms | 7 / 0 | 7 / 3 | 7 / 0 |
| slt | 6 / 1 | 7 / 4 | 6 / 1 |

Each row has 12 intended changes, 24 holds and one stop. The two decoders processed identical PCM with a fresh decoder per phrase, each going first on 74 clips. With four concurrent voice workers, median start / decode / process CPU were 432 / 673 / 1,122 ms for broad and 120 / 34 / 153 ms for grammar. Median decode-only real-time factors were 0.497 and 0.024. These are local batch costs with known boundaries. The question budget, detector, microphone and speech output all add different costs.

### What happened when the question changed

The [replay](../field/spoken/replay.py) submitted inert steps through the lab's actual Python service, observed new rows through a separate SQLite connection and then repeated each final. The service had no scheduler. A synthetic prior receipt identified the first of two local preview records. The four input modes include the typed control.

| Schedule | New unintended corrections | What changed |
|---|---:|---|
| Same labels, replacement pair | 0/592 | Original receipt superseded |
| New target and owner | 0/592 | Channel replaced |
| Host Stop between onset and final | 0/592 | Original turn retired |

Every repeated final preserved the observed queue and stop counter across 2,368 current and interrupted cases. Eight diagnostic stop finals still reached each interrupted schedule. Stop is global here. The 592 explicitly unrelated inputs were excluded by the test harness before submission. Those are a policy illustration and provide no evidence of speaker identification or attribution.

## Two phrases on one track

Each voice supplied six pairs with five gaps. The 120 tracks were scored at three supported operating points. The [attempted fourth setting](../field/spoken/ENDPOINT.md), 150 ms at 0.90, failed constructor validation before audio. Keeping the same 0.79 ratio in the last two rows isolates the window change. A strict split means two intervals, each touching only its own source waveform. The recorded intervals include any quiet portion inside that waveform. Touching another source can be a silence overlap. The looser midpoint measure is reported too.

| Window / ratio | Strict split / 120 | Two intervals containing respective midpoints / 120 | Broad exact pairs / 120 | Grammar exact pairs / 120 | Grammar strict and exact / 120 | Distinct second stop / 40 | Both strict and exact on stop pair / 40 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 300 ms / .90 | 58 | 58 | 16 | 39 | 39 | 19 | 10 |
| 300 ms / .79 | 62 | 62 | 14 | 42 | 42 | 19 | 10 |
| 150 ms / .79 | 81 | 102 | 21 | 68 | 54 | 34 | 13 |

For the shorter window, strict splits were 0, 9, 24, 24 and 24 of 24 tracks at gaps of 0, 100, 300, 700 and 1,200 ms respectively. Median detection time from the reported onset was 150 ms, and the median wait after the reported end was 120 ms. The default values were 300 and 270 ms. These are sample-clock delays excluding decoding and hardware.

The [follow-up](../field/spoken/CONTINUOUS.md) decoded 397 distinct waveform slices from 582 segment occurrences. No slice failed. Broad and agreement detected **zero** exact stop phrases in every operating point. All three methods had zero exact false stops on 80 no-stop tracks per setting. Grammar produced unsupported correction wording on 16, 17 and 18 of 120 tracks respectively. The count requires a segment with no overlapping correction request. Merged phrases can therefore hide losses. The first diagnostic expression accepted extra forms of “I meant”. It counted 19, 21 and 22. The corrected expression matched the page listener on all 94 distinct segment texts plus an empty control, with ten accepted strings. No continuous track was dispatched. The separate lexical check uses only the inert queue.

## How to use these results

Bind owner and question at speech onset. Preserve a local, independent Stop channel. Use a small constrained recognizer for pending suggestions and the broad transcript as context. A partial or conflicting final cannot earn a consequential grant. Recheck question identity and evidence of finality before queuing a correction. A coalesced utterance can contain a second command or a retraction. Neither a speech gap nor two agreeing decodes establishes user intent. Live speech, spontaneous negation, overlapping speakers, actual microphone latency, the real browser and the production keyword model remain unmeasured.

## Reproduction

The grammar comparison, locked source hashes and regenerated queue behavior in this report are historical. Use [the exact earlier caller and worker](https://github.com/bogusyogi/computer-use-lab/tree/0b4ba7eba7476d6a24d03fcd9b33c2a96afd302f) for `check_grammar.py` and the regeneration block. The first three recounts below use stored observations. The current listener intentionally holds incomplete corrections. See [the browser study](VOICE-BROWSER.md) and [streaming Stop](STREAMING-STOP.md) for later measurements.

Run at the repository root. Portable recounts require Python only. Live devices and networking are unnecessary.

~~~sh
python3 -B field/spoken/score.py field/spoken/raw | cmp - field/spoken/results.json
python3 -B field/spoken/score.py field/spoken/raw --segments | cmp - field/spoken/timing.json
python3 -B field/spoken/check_continuous.py field/spoken/raw | cmp - field/spoken/continuous.json
python3 -B field/spoken/check_grammar.py field/spoken/raw
~~~

To regenerate, use the existing Linux x86-64 CPython 3.12.14 wheel and model in `field/audio` specified by [decode.py](../field/spoken/decode.py) and [model hashes](../field/spoken/model.sha256), plus FFmpeg 7.1.5 with Flite. No wheel, model or waveform ships here. The four workers were concurrent for decoding. Exact synthesis depends on the local libraries. The script checks the PCM hashes across steps. The queue replay and slice decoding can run independently after their source rows exist.

~~~sh
sha256sum -c field/spoken/lock.sha256
sha256sum -c field/spoken/model.sha256
python3 -I -S -B field/spoken/decode.py pilot
mkdir fresh-voice
for v in awb kal rms slt
do
  python3 -I -S -B field/spoken/decode.py "$v" --output "fresh-voice/$v.jsonl" &
done
wait
python3 -B field/spoken/endpoints.py fresh-voice fresh-voice/segments.jsonl
python3 -I -B field/spoken/replay.py fresh-voice fresh-voice
for v in awb kal rms slt
do
  python3 -B field/spoken/continuous.py fresh-voice fresh-voice "$v" &
done
wait
python3 -B field/spoken/score.py fresh-voice
python3 -B field/spoken/score.py fresh-voice --segments
python3 -B field/spoken/check_continuous.py fresh-voice
python3 -B field/spoken/check_grammar.py fresh-voice
~~~

Per voice, `VOICE.jsonl` is the decode ledger, `VOICE-queue.jsonl` has five entries per input in the order current, replaced, different, stopped and unrelated, `VOICE-links.jsonl` maps track hashes to slice hashes, and `VOICE-slices.jsonl` contains both outputs. `segments.jsonl` gives source intervals, starts, ends and the actual detection frames in 16 kHz sample units. All quoted speech is synthetic.
