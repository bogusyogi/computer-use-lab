# A delayed yes after Stop

The [channel comparison](CHANNELS.md) extends the onset check to a pair of page results and a report conversation. The evidence below describes the earlier stage.

The service accepted a pending affirmative after Stop. It also accepted a correction from the same stale question. A fresh report choice now earns a fresh question. The keyword and its recognizer stay unchanged.

## What changed on the existing stream

[Plan and original cases](../field/listener/PLAN.md) frozen at `6bbe673`. [Before](../field/listener/before.json) and [after](../field/listener/after.json) are observations from real temporary SQLite ledgers with an inert scheduler and fixture reports. Each run stops before any archive or note.

| Typed event before the final | Expected | Before | After |
|---|---|---|---|
| No interruption | Accept | Ready | Ready |
| Interrupt speech only | Accept | Ready | Ready |
| Local Stop, then yes | Hold | Ready | Held |
| Local Stop, then the other one | Hold | Switched to Finance | Held on Sales |
| Stop from another controller, then yes | Hold | Ready | Held |
| Stop between reading status and submitting the yes | Hold | Ready | Held at mutation |
| Cancel, then yes | Stay cancelled | Cancelled | Cancelled |

A successful status reply after cancellation means the read succeeded. It supplies no permission. Stop cuts speech, stops queued work, increments a persisted counter and invalidates the pending listening turn. A running operation can finish. Use cancellation to end the job. Neither mechanism recalls an effect already sent.

The report service returns one read snapshot, including the counter, job state, steps and speech. Selection receipts and the checked question include the counter. The caller checks it before interpreting a relative change or affirmative. The service compares again inside the write transaction. A legacy script that omits the precondition does not gain these guarantees.

## An optional boundary at utterance onset

The old stream cannot distinguish a new explicit selection from a delayed explicit selection that began before Stop. For a trusted recognizer that can mark onset, [Listener](../journey/listener.py) binds one live report utterance to a host instance, owner, job, question, selection, Stop count and host monotonic interval. A subsequent onset, a new owner or Stop closes the old turn. Attaching after restart creates a new ownership record. The 30-second ceiling is a lab setting. Real devices still need suspend and restore handling.

Only a completed report turn can issue one change. A clarification or abandoned recording ends the turn. At submission the service consumes the matching turn, checks the observed state and commits any accepted change and request receipt together. Replaying an identical service request gives its original receipt. A second delivery to the listener after completion is obsolete. Retries must use the original request identity. A failed receipt insert rolls back the mutation and consumption together.

[15 offline checks](../field/listener/test_listener.py) passed. Eight simultaneous submissions of one turn produced one selection and one generation increment. The winner replayed its receipt and a changed request was refused. Five interleavings after reading status stayed held, including another selection, a newer onset, a change of controller, expiry and Stop. The suite also checks two identically described jobs, a clock moving backwards, a transfer that permits a correction only, status during Stop and the retained ordinary path.

This is an in-process report client. The ordinary stream and HTTP interface can still submit untagged work. A caller with the shared lab key is trusted. The turn is neither caller authentication nor proof of what a person said. No microphone, keyword accuracy, live model, running application, VM restore or production transport was tested. Attach the recognizer through an authenticated host before treating this as a mandatory boundary. Confirm the remaining effects separately after any interruption.

Run from the repository root with Python 3.11 or later.

```sh
python3 -B field/listener/legacy.py | cmp - field/listener/after.json
python3 -B field/listener/test_listener.py -v
```
