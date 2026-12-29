# One answer for a tool caller

An adapter can return the request receipt, effect counts and the next report state together. Use the result to explain what happened. A separate service admission still governs every change. This laboratory contract covers the Archive and Note job only.

## Calling it

On a supported mutation add `"with_view": true`. Supported public operations are `begin`, `choose`, `allow`, `take_back`, `cancel`, `hush` for a report, and `resume`. The trusted note-only approval uses its separate host method. For a current snapshot ask for `{"call":"view","job":"<existing job ID>"}`. The full legacy `status` also includes `goal`. Ordinary status still contains content and should stay on the host.

A mutation without a resolvable job, a malformed envelope or a request identity conflict can return a plain error. A client must not interpret a missing view as a successful mutation. The combined mode replaces the usual success shape, so an existing parser expecting `item` should use its current interface until explicitly adapted.

[Schema](../journey/report-view.schema.json) · [projection](../journey/effect_view.py) · [47 example snapshots](../field/allowance/views.json)

| Field | Interpretation |
|---|---|
| `receipt` | Null on a read. Otherwise gives the operation, a digest of its request ID and whether the service accepted the request |
| `goal.satisfied` | Requirements verified by recorded effect evidence |
| `goal.open` | All other requirements, including work that cannot proceed |
| `goal.uncertain` | Subset of open effects with unresolved, partial or prompt evidence |
| `goal.effects.archive`, `goal.effects.note` | Distinct requirement keys plus object, destination, payload, counts, permission and outcome |
| `next_view` | Job, generation, Stop count, phase, number of choices, selection and recommended next operation at the time of the snapshot |

The original answer is stored with the change in the same SQLite transaction. An identical request replay returns that answer, even if it once showed an available slot and the job has since finished. Ask for `view` to see later evidence. Never use a past view as a lease. A changed payload or a changed answer format under the same request ID is refused.

## One-count allowances

Each effect has a limit of one. Authorization records the historical extent of the matching grant. An approval can expire or be withdrawn after issuance. The usable count then goes to zero.

- `authorized` is one for a matching recorded grant, zero if there is none yet and null for inconsistent or missing history where the count cannot safely be reconstructed.
- `reserved` is one for a possible admission still awaiting resolution, including an open prompt. Its slot is unavailable.
- `consumed` is one for a proved effect, partial save or closed attempt known to have used the slot. A held action before admission uses no slot. A consumed attempt is not proof of success.
- `available` reflects recorded prerequisites at observation time. It is zero until the relevant grant and dependency are available. The upper bound for available plus reserved plus consumed is one. The permission field explains why work remains held.
- Object, destination and payload are comparison digests, not secrets. The trusted approval screen must present the actual values locally. Low-entropy labels are guessable from digests. The view omits free text, speech, report titles, raw request IDs, paths and the review challenge. Do not assume it is anonymous.
- The report projection keeps the original effect identity across cancellation. If the archive proof vanishes after completion, the recorded job phase can still be `done`, but the next operation is reconciliation and the report listener withholds a completion claim.

## Observed outcomes

Four inert schedules produced 47 snapshots. A cancellation during a save had Archive verified and Note uncertain. The last read preserved cancellation while verifying both effects. A note-only renewal kept Archive consumed. An old approval replayed after completion preserved its original response. A failed receipt insert rolled back the withdrawal and view together.

The [shape and consistency checks](../field/allowance/validate_views.py) accepted the 47 snapshots and rejected 37 variations. JSON Schema enforces structure and local conditions. The companion checks enforce relationships across the lists, permissions and phases. [Seven ledger and response tests](../field/allowance/test_views.py) passed. These tests exercise the in-process Python API. A [separate JavaScript reader](READER.md) now checks display order on these stored examples. No live transport, real browser or shipping library was qualified.

```sh
python3 -B field/offline.py --only allowance
# Additional schema check requires jsonschema with draft 2020-12 support
python3 -B field/allowance/validate_views.py
```
