# The same final can belong to two different tasks

Fixing which result a stream may correct still left a timing error. Someone starts saying “No, the other one” while looking at a pair of results. A report takes over before decoding ends. The new stream has a perfectly current report and a valid question, but the reply belongs to the previous conversation.

[Plan and untagged comparison](../field/channel/PLAN.md) fixed at `e29dda0`. The same [14 schedules](../field/channel/replay.py) send the final to the active client. Only the [bound version](../field/channel/paired.py) keeps the tag from when speech started. Both use the real SQLite request ledger and inert report and page fixtures.

| Expected result | Untagged stream | With a trusted onset |
|---|---:|---:|
| No report change from six obsolete recordings | 6 changes | 0 changes |
| No page change from three obsolete recordings | 3 Back and click pairs queued | 0 pairs queued |
| Complete five current corrections including two fresh turns after a switch | 5 admitted | 5 admitted |

[Before](../field/channel/before.json) · [after](../field/channel/after.json). The affirmative cases use a new local question that actually permits approval, so a correction-only handoff cannot explain the refusals. A separate positive control confirmed that an old yes was refused and a fresh yes authorized the new job. No action left the queue. These selected examples test the value of trusted onset metadata. They do not estimate error rates or identify the speaker.

## Host contract

- Attach one [Listener or PageCorrection](../journey/listener.py) after the host establishes which surface is intended. A report listener binds one job. A page listener can only correct one already observed pair, with the matching selection receipt. For ambiguity the host asks. Never let a model choose the channel after hearing the final.
- Save the tag from `onset()` with that recording. Deliver `final(tag, words)` even after a switch. Do not manufacture a new onset on final delivery. A discarded recording gets `abandon(tag)`. Replace the binding on transfer. A fresh instruction requires a new utterance.
- A shared live slot in this lab binds a recording to the host, owner, current job question or exact page evidence, Stop count and deadline. It is checked during submission. An old selection's own expiry still applies. The report listener uses [typed status](STATUS-ANSWERS.md) and rechecks ownership before releasing a read. The page channel refuses new navigation, report changes and unrelated commands.
- The untagged comparison remains callable. The ordinary stream, the generic HTTP interface and existing recognizers do not automatically gain these guarantees. The host still has to authenticate input, select a surface and prevent parallel untagged routing. The slot is global to this laboratory service, so a real multi-user host needs a distinct namespace per principal and interactive session. A correct tag cannot recover a mistaken origin.

## Checks

Ten channel tests passed, including eight competing finals, a handoff during submission, replacement during status, altered proof under the same step ID and a new approval. The nine selected offline programs passed across channel, listener and navigation. Each suite exercises mocked jobs. No live microphone, audio playback, browser, native app, hosted model or real transfer of user data.

```sh
python3 -B field/offline.py --only channel --only listener --only navigation
```
