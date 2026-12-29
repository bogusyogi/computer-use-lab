# Restoring the decision is different from restoring the dispatcher

**Keep the final act on the host.** An external ledger recorded exactly one claim and the inert receiver still accepted twice when the guest retained a usable copy of the affirmative. A host can lose a send between recording and dispatching it. A cooperating provider can close that gap, subject to its own durable operation key, an explicit retry contract and a live grant.

## Experiment

[Plan](../field/wake/PLAN.md) fixed at `d2ec7e3` after a one-case import check. [Runner](../field/wake/store.py) · [28 rows](../field/wake/store.json) · [recount script](../field/wake/verify_store.py). This follows the [cold directory study](RECOVERY.md), [overlapping runners](OWNERSHIP.md) and [pending response](BROWSER-HANDOFF.md).

Used the unmodified [NVIDIA Store](https://github.com/NVIDIA/NOCA/blob/e95d9cdebf7e19576e6bfa991a8771b59ba02c01/agent/src/noca_agent/store.py). SQLite online backup copied the task database while the original runner still held it. Another runner opened the restored copy in a different directory, in the same Python process. The Store recorded an interruption in 28/28 recoveries. The request charge was present in every copy made after charging and absent from every earlier copy. All four originals with a later Stop had its control record. Their restored copies had none.

**The lab controller decides to replay.** A boolean kept in test memory represents resuming a guest after it has received permission. The Store does not produce that boolean. A local SQLite receiver counts simulated submissions and recognises the exact operation. There was no actual delivery, inference, virtual machine, application, account, network or clock change. The result compares placements under the given schedule. It does not measure stock agent behavior or a real VM checkpoint.

## Results

Each cell gives **budget grants / submissions / accepted effects** across the original and restored paths for a single schedule. A grant is bookkeeping. No compute was purchased.

| Snapshot and later events | Both ledgers copied | External decision, guest uses answer | Host dispatch | Host plus idempotent provider |
|---|---:|---:|---:|---:|
| Before charge, original finishes | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| After charge, before claim, original finishes | 1 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| After claim, original goes on to deliver | 1 / 2 / 2 | **1 / 2 / 2** | 1 / 1 / 1 | 1 / 1 / 1 |
| After claim, original loses execution | 1 / 1 / 1 | 1 / 1 / 1 | **1 / 0 / 0** | 1 / 1 / 1 |
| Accepted, answer missing | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| Before a later Stop | 1 / 1 / 1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Host rolled back too | 2 / 2 / 2 | 2 / 2 / 2 | 2 / 2 / 2 | **2 / 2 / 1** |

One cannot choose the guest-held affirmative based on the apparent rescue of the lost execution. The controller cannot distinguish that case from the previous row without outside evidence. Host dispatch held the lost attempt as unknown. Only the cooperating provider had one separately preauthorized, operation-bound retry. A positive receipt closed all four lost acknowledgements without any retry. On host rewind the provider prevented a repeated effect, but two requests still consumed budget. Keep cost accounting outside the host's own rollback domain or stop on unverified continuity.

## Recount and reproduction

The first command checks the saved matrix without third-party packages. The second requires the pinned upstream source and its Python 3.12 environment as described in [the earlier instructions](RECOVERY.md#reproduce).

```sh
python3 -B field/wake/verify_store.py
PYTHONPATH="$NOCA_SRC" python3 -B field/wake/store.py | cmp - field/wake/store.json
```

A real restore still needs an isolated target, a separately governed network, a durable external broker and a receiver outside both reset domains. Repeat with preserved RAM, an open transport, a suspended clock and a surviving old guest. A full NOCA/OpenShell placement remains untested.
