# Who can act after a restore?

A single recorded send is insufficient evidence of correct recovery. The authorized worker has to be the one that sent it.

## Live-copy experiment

Used the same pinned [NVIDIA Store](RECOVERY.md#noca-experiment) and loopback receiver as the rollback study. Two Linux child processes each entered a real Store runner and held it open. Both started from separate copies of a cold task directory. A third runner on the first directory was refused with runner_active. The two copies ran concurrently. This is expected for a directory-local lock.

The controller deliberately schedules the old worker first after the new one arrives. Each arm has a fresh decision. Both processes use the same external database. The receiver records the actual payload. The test controller records which process was admitted and directs only successful claimants to send. The source identity comes from the controller, not a receiver attestation.

| Condition | Old worker | Replacement | Received |
|---|---|---|---:|
| Shared approval only | Admitted | Refused | 1 |
| Host changed owner before either claim | Refused | Admitted | 1 |
| Original already claimed before transfer | Admitted | Refused | 1 |

The first and second rows look identical if the only metric is duplicate sends. Keep stale-owner admission as a separate failure count.

## Design rules

- Route changes through a host process that controls the decision ledger, budgets and the sole path to dispatch. Keep those outside guest rollback. Use a new host-issued generation for each transfer. The host derives that generation from the authenticated worker connection. A number supplied by a planner is not proof of identity.
- Serialize ownership transfer and final dispatch admission in the same database. Reject missing or stale ownership on transferred decisions, including requests from older clients. The lab's transfer and claim methods implement this comparison. Its worker processes cooperate and access SQLite directly. It does not implement independent isolation, authentication or a network gateway.
- Transfer only an unconsumed decision. A possible send remains unknown until independent evidence arrives. A transfer cannot recall a packet or undo a completed action. If the user presses Stop after admission, report the unresolved effect and hold dependent steps. Never interpret a disconnected worker as proof of non-delivery.
- Assign a stable intent and bound effect across sessions. Keep retry identity separate from the owner's generation. Reconnecting a voice client or changing planners must not issue a new allowance. Renewing an expired approval is a separate explicit decision.
- Cold-copy tests do not cover a live VM snapshot with sockets or in-memory work, controller restore, remaining guest authority, account changes, or rollback of the host ledger. Before enabling unattended mode, test those with the actual host and guest configuration. Test blocked writes as well as allowed ones. Leave the native Mac and Windows, speech and model checks in the [open work](CONTINUE.md#open-work-and-design-decisions).

## Reproduction and evidence

Use the same Python 3.12, upstream agent source and dependencies as [the recovery experiment](RECOVERY.md#reproduce). From the lab root run

```sh
PYTHONPATH="$NOCA_SRC" python3 -B recovery/clone_race.py
python3 -B recovery/test_limits.py
```

[Raw observations](ownership-results.jsonl) cover one forced ordering for each arm. The tests exercise real simultaneous processes with controlled ordering. They do not estimate race probabilities.
