# Browser handoff under an outstanding send

Starting point [400023e](https://github.com/bogusyogi/computer-use-lab/commit/400023e) and [ownership findings](OWNERSHIP.md). The original requirement is one authorized effect across callers and recovery, plus a truthful account when delivery is uncertain. The earlier copy experiment admitted workers through the ledger directly. This check exercised the browser's actual MailGate route in two isolated headless Chromium 156.0.8078.79 contexts with a local HTTP receiver.

| Case | Expected | Observed |
|---|---|---|
| Rewind approval database while the first response is pending | Negative control must expose a duplicate | Pass as a control. Two identical POSTs arrived. The unsafe configuration fails the single-send requirement. |
| Keep the ledger outside the rewind and attempt transfer during the pending response | Transfer refused, one delivery, unknown receipt | Pass. Exactly one arrived. The decision stayed unknown after the first reply was dropped. |
| Transfer an unused decision before either browser clicks | Old context held, replacement delivers once | Fail before fix. Neither delivered and the decision stayed given. Pass after fix. Zero before the replacement click, then one correct payload and an accepted receipt. |

The first two cases held the receiver response open until the second browser finished. Both measured overlap. The third case transfers ownership before dispatch. The page displays the same failure signal for refusal and reply loss, so results use receiver contents plus host decision state.

MailGate previously always called claim without a generation. The ledger correctly rejected that call for owned decisions. The host can now bind each route to its own generation when installing it. Reading the newest generation on each click would also authorize the stale page. The test supplies the two generations returned by transfer and keeps the original pass conditions. Legacy callers without a generation still cannot spend an owned decision.

[Initial results](browser-handoff-before.jsonl) and [focused rerun](browser-handoff-after.jsonl). The two successful control cases were not repeated. To run the repaired case from the lab root with Python Playwright installed:

```sh
CU_CHROMIUM=/usr/bin/chromium python3 -B recovery/browser_handoff.py --case before_claim
```

## Acceptance still open

- Production library integration and actual consumers remain unverified. This is a Python lab route. The cloud workspace lacks a Gate-enabled RightKit checkout. The host has to supply a trusted worker identity and install the correct generation on each new route.
- No live NOCA VM or socket snapshot was restored. The control copies a closed SQLite decision file before admission. Full restore requires a disposable VM host. This Linux environment lacks Multipass and KVM.
- Native Mac map and focus checks, Windows UIA parity, and native release tests were not run. They need their respective systems. Real voice chains need microphone access and the Voice lane's authorized input. Typed tests cannot settle them.
- Trained-model acceptance needs the candidate artifacts and locked scorer. Hosted spending, real-account actions and releases require separate authorization. No outside delivery, paid inference, CI or release was attempted.
