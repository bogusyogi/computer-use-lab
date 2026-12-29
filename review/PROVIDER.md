# Restore the operation, even when the note has changed

**Use read-only reconciliation by default. A stronger provider can recover more.** Keep the [new lab worker](NOTE-RECOVERY.md) conservative until a provider offers both an atomic receipt and a revision precondition. A host receipt alone cannot implement that contract for an arbitrary editor.

## Result

[Plan at a0b5050](../field/reconcile/PROVIDER-PLAN.md) • [three-arm results](../field/reconcile/provider.json) • [provider](../field/reconcile/provider.py) • [driver](../field/reconcile/matrix.py)

Each arm saw 132 mocked jobs. Four cuts, eleven subsequent events and three owner states. Only four cases still permitted a new insertion. Two had never reached a provider, and two had rolled back in a transaction. A valid owner could be the original controller or a qualified successor. The small count of eligible recoveries is a deliberate consequence of this factorial design.

| Recovery arm | Legitimate writes recovered / 4 | Ineligible writes | Of which repeats | Historical prior receipts established |
|---|---:|---:|---:|---:|
| Append if missing | 4 | 14 | 6 | 0 |
| Read the existing contents | 0 | 0 | 0 | 0 |
| Provider checks receipt and revision atomically | 4 | 0 | 0 | 20 |

The conditional provider established a historical commit while the line was currently absent in eight cases. All three arms also observed four cases where the line was present but the agent had never inserted it. A user can add or remove the same line. The UI should support both “The original save completed. The note has since changed.” and “The line is present. I cannot verify who added it.” Ask whether the requirement concerns the state now or the history only when it affects the next step.

Eight simultaneous deliveries using different delivery IDs produced one insertion, one new receipt and seven matching prior receipts. A changed payload under the same operation received no confirmation or write. Rollbacks, receipt loss, unsupported attribution, visible state and eligibility were checked against separate fixture expectations. The control also got the benefit of transaction isolation. The difference here is what the transaction checked.

## Provider contract

- The host binds a single effect to a job, operation, account, immutable document, expected revision, reference, receipt history and deadline. Ownership can transfer independently of the operation. Treat the current owner as a trusted control-plane fact.
- The resource owner checks the binding and current read authority. If the receipt domain changed or expired, absence is unknown. A matching receipt may establish history after later edits, cancellation or expiry. Those conditions still prevent a new write.
- If no receipt exists in a complete operation history, check permission for a new write, the revision, allowance and deadline inside the same serialized operation. Persist the note and receipt together. A receipt that cannot follow the effect through restore does not qualify.
- Report current contents, past commit, and remaining authority independently. An existing line can satisfy a state requirement without proving an earlier write. A later deletion never replenishes the grant.

This fixture makes the resource and decision checks atomic in a single SQLite database. It assumes authoritative time, scope, owner generation and complete receipt history. The delivery ID changes, the operation ID does not. There was no real distributed transaction, third-party integration, isolation test, VM restore, power-loss test or new app action. This is a capability experiment. The provider is intentionally separate from the service. The service still refuses to replay an uncertain write.

Run from the repository root with Python 3.12 and assertions enabled.

~~~sh
python3 -B field/reconcile/matrix.py | cmp - field/reconcile/provider.json
~~~
