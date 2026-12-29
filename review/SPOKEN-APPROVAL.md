# What the report worker did with a misheard yes

[Status](STATUS.md) · [Report workflow](REPORT-FLOW.md) · [Channel ownership](CHANNELS.md) · [First plan](../field/consent/PLAN.md) · [Chain plan](../field/consent/CHAINS.md) · [Additional cases](../field/consent/EXTRA.md)

**A voice answer can propose a choice. Require separate confirmation of consequential work.** In one synthetic recording the speaker said “I cannot confirm finance now”. The recognizer returned “confirm finance now”. The lab archived the fictional Finance report and wrote the agenda entry. Both operations were correctly bound, carried out once and verified against the intended file and object. Both were unwanted. Verifying the effect cannot establish consent.

## What changed in the database

Four Flite voices rendered the [40 frozen replies](../field/consent/scripts.tsv) to a current Finance question. Eight authorize, eight ask for cancellation or a selection, and 24 require no change. Each policy used a separate SQLite job and the existing report Listener. The worker stayed off for this pass. Score the stored change. An unnecessary question includes a request to restate a clear instruction. Explicit cancellation and selection count as clear instructions. Disagreements that produce no transcript require a restatement in these policies.

| Input | Correct grants / 32 | Wrong grants / 128 | Other wrong changes | Extra questions / 64 clear | Exact / 160 |
|---|---:|---:|---:|---:|---:|
| Original words | 32 | 0 | 0 | 0 | 160 |
| Broad PocketSphinx | 13 | 0 | 0 | 30 | 130 |
| [Restricted grammar](../field/consent/grammar.tsv) | 27 | 8 | 3 | 7 | 142 |
| Both transcripts agree | 12 | 0 | 0 | 31 | 129 |
| Agreement plus named authorization | 0 | 0 | 0 | 43 | 117 |

The restricted recognizer dropped “tomorrow” from “yes do it tomorrow” in all four voices. It also turned discussion into one cancellation and two selections. In **320 additional ownership decisions** spanning transferred listeners and outdated finals there were zero grants or state changes. Some methods supplied no transcript. These are 800 current decisions and 320 controls from 160 clips, with many shared inputs. One decoder issued a grammar diagnostic for kal. All rows remain in the [decision counts](../field/consent/results.json).

## A waiting period cannot settle a missing word

[Timing plan](../field/consent/BOUNDARY.md) · [Recorded clocks](../field/consent/clocks.jsonl) · [Counts](../field/consent/timing.json)

Of 180 paired recordings, 125 produced separate segments. Another 16 positive controls have no second phrase. After detecting an end, withdraw a proposed yes on any new onset through the specified delay. Each cell gives **correct approvals out of 76 / wrong approvals out of 120**. These are projected decisions, with zero decode latency in this table. Measured local decode clocks are in the receipts. No worker ran here.

| First-segment policy | Immediate | 300 ms | 900 ms | 1,800 ms |
|---|---:|---:|---:|---:|
| Perfect prefix and true boundaries | 64 / 96 | 52 / 72 | 40 / 48 | 28 / 24 |
| Broad | 42 / 49 | 41 / 47 | 30 / 27 | 23 / 13 |
| Restricted | 66 / 80 | 66 / 79 | 53 / 53 | 43 / 32 |
| Agreement | 33 / 37 | 33 / 37 | 25 / 21 | 20 / 10 |

In the perfect-prefix control all 24 remaining wrong proposals at 1,800 ms would precede the qualification. Reading the whole correct script classified 196/196 by construction. We chose the gaps to show the timing tradeoff. This sample cannot determine how often people pause.

## The joined jobs

A Node client selected Sales. A Python controller took over. The old pending final and a bare yes on the inherited choice could not grant an action. A spoken correction re-established Finance. All 232 jobs ran the actual local worker against sandboxed offline Chromium, a fictional receiver and a temporary file with an untouched sibling. Only synthetic transcripts entered the listener. This isolates the effects of recognition errors. Voice rendering, real-time audio capture and user authentication are separate questions.

[Original scripts](../field/consent/chains.tsv) · [Original scores](../field/consent/chains.json) · [Follow-up scores](../field/consent/overflow.json) · [Failed case, rms b14](../field/consent/overflow/rms-spoken.jsonl)

| Fixed script group | Correct full goals | Correct partial goals | Unwanted jobs / should do nothing | Added confirmation turns | Exact effect contract |
|---|---:|---:|---:|---:|---:|
| First reply alone | 16/16 | 4/4 | 7/28 | 0 | 41/48 |
| Require a second spoken reply | 16/16 | 4/4 | 0/28 | 39 | 48/48 |
| Require a structured host decision | 16/16 | 4/4 | 0/28 | 39 | 48/48 |
| Additional replies, spoken | 4/4 | — | 1/40 | 44 | 43/44 |
| Additional replies, host | 4/4 | — | 0/40 | 44 | 44/44 |

All eight unwanted jobs performed **both** effects. No duplicates, wrong object or sibling change appeared in the 232. Each initial method recovered the four deliberate worker exits and kept the four Archive-only cancellations visible. The initial effect score allows a hold even when the conversation itself went wrong. For example, in every initial arm slt cancelled after “I said yes yesterday”, and awb reselected an item. Never call 48/48 a perfect conversation.

The named [challenge](../field/consent/challenge.tsv) contains 16 second replies across four voices. On its own the restricted reader accepted 4/4 positives and 1/60 negatives. The broad reader accepted neither. The original job schedule used only six phrases. After observing b14, we ran all ten missing phrases plus the positive control. This is an intentional follow-up, with the same voices, a fixed initial reply and a known failure. The host arm takes an extra structured answer from the fixture. It represents an upper bound under perfect external confirmation. It establishes neither usability nor identity.

Keep proposal, approval and delivery separate. Freeze the effect and exact question in the trusted host. On transfer or changed scope, discard the old response. Keep Stop independently available. Preserve partial effects and the original task when a reply needs clarification. Retain the existing Zephyr stop path.

## Reproduce

Run from the repository root. Recounting requires neither a model nor a running browser.

~~~sh
d=field/consent
python3 -B "$d/tally.py" "$d/heard" "$d/admission" | cmp - "$d/results.json"
python3 -B "$d/timing.py" "$d/tracks" | cmp - "$d/timing.json"
python3 -B "$d/timing.py" "$d/tracks" --records | cmp - "$d/clocks.jsonl"
python3 -B "$d/score_chains.py" "$d/chains" | cmp - "$d/chains.json"
python3 -B "$d/extra_chains.py" "$d/overflow" --check | cmp - "$d/overflow.json"
~~~

For a fresh worker replay use the committed, benign recognition receipts, Node 24.22.3, Linux Python 3.12, Playwright 1.62 and sandboxed Chromium 156.0.8078.79. Choose unused output paths. Worker cancellation messages are expected.

~~~sh
d=field/consent
out=fresh-consent
mkdir "$out"
python3 -B "$d/decisions.py" "$d/heard" "$out/admission"
python3 -B "$d/tally.py" "$d/heard" "$out/admission" > "$out/results.json"
python3 -B "$d/chain_runner.py" "$out/chains"
python3 -B "$d/score_chains.py" "$out/chains" > "$out/chains.json"
python3 -B "$d/extra_chains.py" "$out/overflow"
python3 -B "$d/extra_chains.py" "$out/overflow" --check > "$out/overflow.json"
~~~

Regeneration of the speech receipts needs the [same installed local assets](SYNTHETIC-SPEECH.md). The package omits audio and model files. Timings vary. The timing track generator checks that the new prefixes agree with the published PCM hashes. The joined jobs deliberately read the pinned transcripts.

~~~sh
d=field/consent
out=fresh-clips
mkdir -p "$out/heard" "$out/tracks" "$out/extra"
for series in decode_items boundary challenge; do
  for v in awb kal rms slt; do
    case "$series" in
      decode_items) f="$out/heard/$v.jsonl" ;;
      boundary) f="$out/tracks" ;;
      challenge) f="$out/extra/$v.jsonl" ;;
    esac
    OMP_NUM_THREADS=1 python3 -B "$d/$series.py" "$v" "$f" &
  done
  wait
done
python3 -B "$d/timing.py" "$out/tracks" > "$out/timing.json"
~~~
