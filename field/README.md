# Offline entry point

Run `python3 -B field/offline.py` from the lab root with Python 3.11 or later. The 40-program result belongs to the earlier 859087a checkpoint. For the later scoped runs and read-only recount commands see [tab identity](../review/SAME-WINDOW.md), [editor recovery](../review/EDITOR.md) and [spoken consent](../review/SPOKEN-APPROVAL.md). The runner disables ordinary process, socket and browser launches inside each test. This protects against accidents in the listed programs. It is not an isolation boundary. The optional [schema](../review/REPORT-VIEW.md) and [second client](../review/READER.md) checks have extra dependencies.

[Findings](../review/STATUS.md) · [current tests and blockers](../review/TRACKER.md) · [design](../review/DESIGN.md)

## Earlier field study

The commands in the original study below include live fixture programs, native tools and separately acquired assets. Those commands are historical records. Use the offline entry point for the handoff.

See [dialogue regressions](../review/DIALOGUE.md) for updated rows 58, 60 and 62. All actions were mocked.
The [field report](../review/FIELD.md) separates new observations from historical scores. This register supplements [Coverage](../review/Coverage.md). Previous successes were not rerun just to refresh dates. One observation per new arm is a regression check. No release or acceptance decision follows.

| Coverage | Evidence or concrete blocker | Smallest next check |
|---|---|---|
| 1–7, 9, 20–24, 28 | New browser focus, receipt, correction and cancellation observations. Only the Qt fixture and Chromium are joined here. Shipping RightKit checkout and Gate are unavailable. | Run the same handoff through the owning libraries with the fixture adapters disabled on a Gate machine. Measure pointer motion and target changes between keys. |
| 8, 45 | Prior [Linux faults](../review/CONTINUE.md) include revoked file permission, replacement and advisory locking. No native permission switch or uncooperative writer assurance. | Withdraw accessibility permission during the last look on a disposable native host. |
| 10–17, 53–56 | New map, discovery and Inkscape receipts. No pre-reserved unseen family or resettable native image. | Reserve a new family and restore an identical image per randomized cold, hints and recipe arm. Measure idle maintenance and post-update recovery. |
| 18–19, 23, 36, 46–49, 51 | Earlier rival comparisons stand. No Intel or Apple silicon Mac, Dell UIA, Kate, or native permissioned session here. | Run Script Editor foreground and background, the Electron export recipe, then Windows parity and the 1,000-run exit tests. Use Kate on a Linux image with that app installed. |
| 25, 35, 41 | No real accounts, user profiles, second OS login, iPhone, signing or release authorization in scope. | First use two disposable pre-provisioned users on a dedicated host. Obtain separate authorization before account, device or release work. |
| 26–27, 37–40 | Prior [NOCA Store](../review/RECOVERY.md), [copy](../review/OWNERSHIP.md), [in-flight](../review/BROWSER-HANDOFF.md) and new after-save evidence. There is no Multipass, KVM or guest image here. | Snapshot a disposable guest mid-dispatch with external receiver and host counter. Separately test power loss, clock drift, host rollback and an old guest still running. |
| 29–30, 48 | AX, artifact, generated crop, temporal and native PNG comparisons have receipts. | Export the matched charts through Mac and Windows drivers. A user screen or broader capture requires a separate grant. |
| 31–34, 57, 60 | Two synthetic voices, partial events and local navigation tested. Both long speech commands failed. No mic, LFM3-Audio, Omni, speaker endpoint or live duplex host. Existing shortcut-language tests retained. | Use authorized Voice clips and the identical frozen prompts through a real streaming client. Record recognition delay, stop latency and exact argument changes. |
| 42–44, 50, 52 | Separate Qt editor, draft conflict, callback, modal and offscreen clipboard covered. The clipboard was observed for preservation, not exercised as a system transfer route. | Repeat with a real editor plug-in and an isolated OS clipboard. Verify unsaved edits after app restart. |
| 58–59, 61 | Matched saved proposals and pointing arbitration available. No local planner weights/server, final adapters or sealed candidate outputs present. The local acoustic model is not an LLM. | Use the same authorized local planner with and without a helper on identical wording and fresh process state. Run locked evaluation only when eligible. Hosted spend and external data transfer need separate authorization. |
| 62 | Actual saved ask-field counts and two-effect denominators available. No independent labels for necessity or playback. | Independently label the recorded asks, then join to playback events and distinguish required approvals from avoidable questions. |

The nine earlier questions have separate evidence limits. Learning an app and plan reuse were exercised through the two fixture families. A declared opener supplied more information. Headless exports and small local OCR regions tested display requirements and visual questions. Ordinal exports rehearsed a poor alternative on disposable files. Controller changes and two recovery points ran through one service. The cheapest sufficient route is unproven without paired client costs. Counterexamples motivated concrete focus and receipt changes. Generalization to a truly unseen application remains blocked on blind reservation and matched reset.

## Reproduce from the repository root

Use a disposable Linux environment with Python 3.12, Playwright 1.62, Chromium 156, Python 3.13 with Qt 5.15.15 via PyQt5 at /usr/bin/python3, FFmpeg 7.1.5 with Flite and ASR, Inkscape 1.4, Pillow, scikit-learn and Tesseract 5.5. The installed catalog probe reads six named system desktop files only. Set ASR_DATA to the en-us directory containing the acoustic model folder, dictionary and language model from the PocketSphinx 5.0.4 wheel. Only those data files were extracted. The Linux CPython 3.12 wheel SHA-256 was efd1ab4a14560764b4d635f4995994e6d94d6fa70a00f5e38d08418a90ea8547. No audio, model or binary is bundled.

```sh
export CU_CHROMIUM=/usr/bin/chromium
python3 -B field/map.py
python3 -B field/native.py
python3 -B field/chart.py
python3 -B field/speech.py
python3 -B field/speech.py --additional
python3 -B field/audio_route.py
python3 -B field/audio_route.py --chain
python3 -B field/chain.py
python3 -B field/chain.py desktop_bound_reorder desktop_bound_modal desktop_bound_callback desktop_bound_late desktop_bound_audio_restart desktop_bound_audio_recover
python3 -B field/rescore.py
python3 -B field/consensus.py results/final
python3 -B field/check.py
```

Commands print new results to stdout. Audio routing and controller runs consume the committed recognized words, which can be regenerated with the two speech commands. The first controller run covers script, typed correction, cancellation and recognition refusal. The last six cases use the opt-in editor route. The historical baseline and before-fix files are observations from earlier iterations. The check script validates committed receipts and calculates interruption counts. Use fresh filenames for independent runs. A completed script is not a passing score. Check the result fields.

## Boundaries for use

The Qt adapter defaults off and the test harness enables it explicitly. It uses an explicit local directory and a cooperating editor on a private socket. It is not a production approval channel. The headless browser harness uses a dedicated temporary context. No personal browser, user screen, microphone, external delivery, training job, hosted model, CI, release or Colab reservation was used. Decisions on system-wide rollout, shared account access, data retention and acceptable risk remain with the owner.
