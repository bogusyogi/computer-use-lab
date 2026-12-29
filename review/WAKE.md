# The host checks the replacement before resuming

[Predeclared conditions](../field/wake/PLAN.md) · [host experiment](../recovery/wake.py) · [36 observations](../field/wake/evidence.json) · [13 tests](../field/wake/test_wake.py)

The [active Store experiment](ACTIVE-RESTORE.md) exposed two problems. A guest can forget a later Stop and it can retain an earlier permission. This separate host experiment keeps the last decision and a synthetic receiver call in the same host process. It accepts one previously approved operation and its existing request budget. No guest receives authority to dispatch.

## What the checks established

| When host evidence changed | Valid replacements | Altered observations | Old attempts admitted |
|---|---:|---:|---:|
| At wake | 1 of 1 accepted | 17 of 17 held | 0 of 18 |
| Between wake and submission | 1 of 1 accepted | 17 of 17 held | 0 of 18 |

The changes included missing or failed evidence, unverified clocks, another host boot, machine or instance, principal, account, grant and surface changes, unresolved or unreported effects, either clock moving backwards, each deadline boundary and a malformed time sample. The same control appears once in each group. An observation is a typed value from the test host. No identity check, machine clock, OS permission or real application was changed.

Eight competing transfers admitted one replacement. Eight competing submissions from that owner made one receiver entry. A failed activation transaction left the old owner retired. A failed request receipt rolled the debit back. A late acceptance was reconciled read-only after Stop with the job still marked stopped. A missing, unrelated or ill-typed receipt could not close an uncertain admission. The earlier four host limit checks passed, including the six-process cap, and replaying the active Store comparison on the changed primitives matched all 28 saved rows.

## Contract and limits

- Enrollment binds an unspent decision to the original actor, account, task, destination and exact content with a specific target and surface. The [legacy claim](../control/wire.py) and [direct cap](../recovery/budget.py) refuse enrolled work. Issuing the same decision again cannot extend it.
- The trusted supervisor retires the old lease in its own transaction before activating a new instance. A failed activation cannot undo retirement. The identity and observations must originate outside the copied runtime. Record the active generation and require it again at admission. A failed check quarantines that generation.
- Charge requests with a stable request identity. Deduplicate before decrement. Time must be trusted, within both absolute and elapsed bounds, and continuous with the previous sample. A stopped job cannot start again on the same authority. Evidence of a completed effect may still arrive.
- A durable unknown is recorded before calling a receiver. If the process dies between those events, a possible omission remains. Use a separate provider contract for retry. An elapsed deadline, stale evidence or a missing acknowledgement cannot prove the effect did not happen.
- This is a trusted in-process laboratory controller, sharing SQLite with the original Python code. Its receiver records data only in memory. The supervisor is assumed to supply a coherent boot, clock and instance, and short local observation reads. It cannot survive silent rollback of the authority store itself, enforce network isolation, authenticate a worker, or stop an already admitted action. It is separate from the mail browser route, the journey worker and any shipping library.

Run `python3 -B field/offline.py --only wake` for the saved Store recount and new local policy tests. The live upstream Store requires the pinned dependency environment documented in [the active comparison](ACTIVE-RESTORE.md#recount-and-reproduction).
