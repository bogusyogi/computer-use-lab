# Request replay, browser admission and NOCA recovery

Follow-up to [the first continuation](CONTINUE.md). [Selected results](recovery-results.json) include the original request failures. The work is in the CUA lab only.

## What to carry into the design

1. **A repeated correction must return the original answer.** Eight simultaneous calls with the same request ID changed the selection eight times. With a receipt write failure, retrying “the other one” returned to A after choosing B. A changed payload under the same ID also received the old success. All three failed before and passed after the fix. A mutation, its request fingerprint and its answer now commit together. Callers with a changed payload or an unbound legacy receipt get a refusal. Preserve request IDs across retries. New IDs still require a separate decision per effect.
2. **Check the outbound request.** A correct button label does not prove the recipient at dispatch. The control experiment's target arm now checks the actual destination and exact body bytes against the host decision. Two Chromium pages sharing one decision produced one received message. A recipient edit in the click handler produced zero. A 307 produced no follow-up delivery. Expired and withdrawn decisions produced zero. A delayed delivery, dropped request and lost reply all remained unknown until independently established. Never infer failure from silence.
3. **Put both approvals and spend limits outside rollback.** A request counter in the guest survives an ordinary process crash and can still be rewound by restoring earlier storage. Use a trusted stable task ID, reserve at the host before forwarding, count unknown outcomes against the cap and reconcile before resuming. Protect the host itself against rollback. Defense against concurrent live clones needs independent fencing.
4. **Report partial effects explicitly.** A stopped job can have an archived report. A retry of a service call returns the original receipt. Ask for live status to see later effects.

## NOCA experiment

Used NVIDIA's unmodified [Store at e95d9cd](https://github.com/NVIDIA/NOCA/blob/e95d9cdebf7e19576e6bfa991a8771b59ba02c01/agent/src/noca_agent/store.py). Each arm creates a task and copies the cold state directory. A separate process reserves the sole model request, writes an audit event, sends to a local receiver, then dies by SIGKILL before saving an acknowledgement. Recovery opens the crashed store or the earlier copy. The lab explicitly attempts a second reservation and a replay, each under its own guard. No model call, VM or paid request took place.

| Recovery | NOCA remembered charge and audit | New reservation admitted | Receiver count |
|---|---|---|---:|
| Same directory after process death | Yes | No | 1 |
| Restore including lab approval DB | No | Yes | 2 |
| Restore with external approval DB | No | Yes | 1 |
| Restore with external approval DB and host cap | No | No | 1 |

The duplicate came from the deliberate lab replay. This does not establish that NOCA's planner automatically retries. Only the crashed directory reported an interrupted runner with unknown unfinished effects. The external counter refused before calling the restored Store. The host guard is a lab experiment and has yet to be integrated into a live model router. The full OpenShell and VM restore, a live snapshot between claim and dispatch, clock skew and running clones remain open.

## Verification

- Service replay tests passed 3/3. Six processes making 36 attempts obtained one send and three budget reservations out of three allowed. Scope, binding and expiry tests passed 3/3 including the concurrency case.
- The browser mail suite passed 9 transport scenarios and 9 existing approval scenarios. The Playwright gate covers the dedicated mail fixture only. The route is installed on the page for the operation. It cannot govern every page, service worker, open socket, browser process or application. Its acceptance check is specific to this receiver. SQLite database access belongs to trusted host code.
- Linux script and typed voice each matched 17/17 expected outcomes. The file suite including its plain control matched 5/5. The typed stream matched 15/15. These are single passes including expected holds. They are not reliability estimates or microphone tests.
- The four Store runs matched their expected outcomes. Checks use actual SQLite files, processes, browser calls and a loopback receiver. No private workspace code or user recordings are in this change.

## Reproduce

Use the previous [Linux setup](CONTINUE.md#reproduce-on-unprivileged-linux) in a disposable environment. Run the script, voice, files and stream commands there for integration coverage. Additional commands from the repository root follow.

```sh
export CU_CHROMIUM=/usr/bin/chromium
python3 -B journey/test_receipts.py
python3 -B recovery/test_limits.py
python3 -B control/test_wire.py
```

For the NOCA check use Python 3.12 with the upstream agent dependencies at the pinned commit, including pydantic-ai-slim 2.54.0. Set NOCA_SRC to that release's agent/src directory. Store source SHA-256 was 26ee8cfa45cd6cbccf568210c9c1f4a772a89a6a87b6dae3298a70ea39b4b155.

```sh
PYTHONPATH="$NOCA_SRC" python3 -B recovery/noca_store.py
```

## Remaining work

The private Mac handoff and Gate-enabled RightKit checkout are unavailable here. The GitHub connector can read the two library entry points. The shipping libraries were neither edited nor built. Use real consumers with the lab gates disabled before crediting a production fix. Keep the separate Mac map and focus runs, Windows parity, real speech through Voice, trained-model scoring and competing routes open. No CI, remote spending, release or merge was initiated.
