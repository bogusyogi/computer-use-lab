# When “the other one” changes a real page

**A correction can be valid at onset and obsolete at delivery.** The lab worker now checks the original selection, host, deadline, listener ownership and Stop counter immediately before Back and again before following the alternate link. One durable record per step separates a pending action from one already released to Chromium. After that boundary the host can only observe and report the result.

[Comparison plan](../field/landing/PLAN.md) · [before](https://github.com/bogusyogi/computer-use-lab/commit/0b4ba7eba7476d6a24d03fcd9b33c2a96afd302f) · [change criteria](../field/landing/DELIVERY.md) · [worker fix](https://github.com/bogusyogi/computer-use-lab/commit/40fde596a106f7b7fde972dada198fc35702d548) · [106 new attempts](https://github.com/bogusyogi/computer-use-lab/tree/879ecff4e7fcd77f669ff9bca0e3210740dddc6e/field/landing/worker) · [integrated counts](../field/landing/checked.json)

## What actually ran

Each trial opened a fresh isolated context in sandboxed headless Chromium 156 on Linux. Only local pages existed. An offline handler supplied swatch documents on a reserved .invalid origin. A host listener bound the onset to the original pair. A temporary SQLite service held the real selection proof, correction and dependencies. Browser target IDs, history entries, the ordered link set and last-page DOM were checked. A separate frame observer recorded the actual sequence, including partial returns and unknown destinations. Both tabs in each two-tab trial had the same Chromium window ID and distinct page objects. No peer moved. Headless visibility does not establish who owns a physical foreground window.

The runner controls scheduling in process and supplies the page lifecycle. The integrated path uses the actual [service step](../journey/service.py), [permit transaction](../journey/page_release.py), [adapter navigation](../journey/adapters.py) and [page listener](../journey/listener.py). No personal profile, account, microphone, external driver, long-running daemon, Mac or Windows endpoint took part. This qualifies the observed offline schedules only.

## Stop before and after release

The [first 64 two-tab trials](../field/landing/tabs/tabs.jsonl) comprised 16 conditions × two initial choices × two policies. Both ordinary and sibling-active corrections finished 4/4 per policy. With only the original queue check there were four navigations after Stop, two Back and two alternative clicks. Expiry after the click was claimed allowed two more alternative clicks. The scheduled final check prevented all six. A missing tab, replaced listener, changed order or history prevented completion. The local redirect condition ended unknown twice per policy. The fixture did not establish successful redirection to a final resource.

The [new 64 trials](../field/landing/worker/tabs.jsonl) enable the actual worker check throughout. The two scheduling labels now place the interruption at queue claim or at the final boundary. All eight ordinary and sibling-active corrections completed. Both schedules recorded zero post-Stop movements and zero clicks past the tested deadline. **20/64 ended back on the list.** A stopped second step does not undo Back. Four redirects remained unverified. All 64 sibling tabs stayed unchanged.

[Eight additional boundary trials](../field/landing/worker/edge.jsonl) place Stop immediately around the SQLite release commit. The host reported four revocable steps. No movement followed those stops. The four already released steps were reported in flight and all four moved. Two ended on the list and two reached the alternate result. A host-only check does not provide atomic cancellation at the renderer.

**Worker recovery.** The [11 focused checks](../field/landing/test_release.py) include eight contenders for one permit, short listening and original selection deadlines, ownership transfer and a worker ending before or after release. A registered unissued step can be classified as unsent. A released one stays unknown. Ordinary browser commands without this receipt remain separately untracked. Nine affected navigation, listener and channel programs also passed. These checks cannot prove durability after physical media loss.

## Where speech failed

[All 592 original browser trials](../field/landing/finals.json) reused synthetic finals from the [single-clip test](SYNTHETIC-SPEECH.md). All admissions agreed with the earlier queue study. Every admitted correction navigated to the other swatch. Some users in the test contract never asked to go there. An exact hold on an unrelated or unfinished phrase means the browser did not move. A clarification can still interrupt the user.

| Route, 148 each | Correct outcome before | Wrong movement / 96 negatives before | Correct after, paired projection | Wrong movement after | Actionable turns asked again after / 52 | Exact Stops after / 4 |
|---|---:|---:|---:|---:|---:|---:|
| Typed reference | 124 | 4 | 128 | 0 | 20 | 4 |
| Broad decoder | 116 | 3 | 119 | 0 | 29 | 0 |
| Constrained grammar | 116 | 13 | 122 | 6 | 20 | 4 |
| Exact agreement | 116 | 3 | 119 | 0 | 29 | 0 |

The short phrase “the other” was transcribed literally and the old page parser accepted it. The new parser requires the complete “other one” form in a relative page correction. The separate report parser and Stop phrase are unchanged. All 592 finals were checked again in the local queue. We [ran the 18 differing decisions in new browser contexts](../field/landing/worker/changes.jsonl) and reused 574 original page outcomes explicitly as a projection. Seventeen incorrect movements stopped. One valid request, awb-a10, was lost when its grammar decode ended early. None of the six remaining grammar-only false corrections has an identical broad transcript. Agreement also lost every exact Stop. Do not require an ordinary transcript agreement before honoring an independent Stop.

**Fresh path.** Sixteen selected speech checks were run [before](../field/landing/audio/audio.jsonl) and [after](../field/landing/worker/audio.jsonl). They included the four voices saying each of a02, n05, n22 and k01. The test regenerated audio in memory, checked the waveform, began the listening turn before recognition and followed the resulting queue through Chromium. All 16 transcriptions matched the old records. Before the change, four n22 fragments navigated. After the change, all 16 met this narrow contract. This is targeted regression evidence. It cannot establish performance on spontaneous speech or the actual keyword listener.

## Reproduce

Portable checks use Python at the current lab root. They read receipts, never launch a page or consume audio.

~~~sh
python3 -B field/landing/score.py field/landing/finals | cmp - field/landing/finals.json
python3 -B field/landing/score.py field/landing/tabs | cmp - field/landing/tabs.json
python3 -B field/landing/score.py field/landing/audio | cmp - field/landing/audio.json
python3 -B field/landing/check_worker.py field/landing/worker | cmp - field/landing/checked.json
~~~

Run the changed service checks with Python 3.12, current lab code and an empty destination directory. For browser runs use Playwright 1.62.0 and a sandbox-enabled Chromium. For fresh audio use the existing pinned PocketSphinx wheel, English model and FFmpeg with Flite described in [the speech study](SYNTHETIC-SPEECH.md). No browser endpoint or profile is necessary.

~~~sh
python3 -B field/landing/test_release.py -v
python3 -B field/offline.py --only navigation --only listener --only channel
python3 -B field/landing/compare_finals.py fresh-delta.jsonl
cmp fresh-delta.jsonl field/landing/delta.jsonl
mkdir fresh-worker
for p in edge audio changes tabs
do
  python3 -B field/landing/integrated.py "$p" "fresh-worker/$p.jsonl"
done
python3 -B field/landing/check_worker.py fresh-worker
~~~

The earlier experiments require the [pre-fix source](https://github.com/bogusyogi/computer-use-lab/tree/0b4ba7eba7476d6a24d03fcd9b33c2a96afd302f). The historical [lock](../field/landing/frozen.sha256) intentionally names that version of the service, adapter and caller. Do not mix those hashes with the revised worker. To repeat the original measurement there, use new output names.

~~~sh
sha256sum -c field/landing/frozen.sha256
python3 -B field/landing/browser.py pilot new-pilot
for p in tabs audio finals
do
  python3 -B field/landing/browser.py "$p" "new-$p"
  python3 -B field/landing/score.py "new-$p"
done
~~~
