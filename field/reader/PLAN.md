# Can another client report the current job?

The service keeps the original approval reply, so a retry can return “ready” after completion. A generation tracks the conversation. It need not change between admitting an operation and verifying it. Test a read-only client across a real process and language boundary, using the [frozen service snapshots](../allowance/views.json) at a63d612. The scenarios and answers below use the earlier fixture's contract. No extra task, app, network, inference, audio or action is needed.

## Expected replies

The four traces are separate runs. Their job IDs coincide because the original begin requests coincide. Preserve their order within each run. A display may describe the last observed state only. Its input is an explicit read. A mutation acknowledgement is useful for request history. It cannot refresh the current-status panel.

| Stage | Expected phase and evidence in the panel |
|---|---|
| unselected | choose, unattempted, unattempted |
| archive_pending | ready, unknown, unattempted |
| archive_verified or note_only | ready, verified, unattempted |
| review | stopped, verified, unattempted, show a host review is needed |
| note_pending | ready, verified, unknown |
| end, ordinary or expired | done, verified, verified |
| end, cancel_early | cancelled, held, unattempted |
| end, cancel_late | cancelled, verified, verified |
| lost_proof | done, unknown, unknown, direct the host to reconcile and never announce success |

## Trials and controls

- Accept 21 individually requested reads. Exclude all 26 mutation replies from current status, even a fresh-looking success. Include the four late replayed approvals.
- For every ordered-in-time pair of distinct read positions in each trace, start both reads, return in both orders. Publish exactly the newer requested position once. Record both wrong final state and transient stale display. Count publications even when a pair has the same visible summary.
- For each read, test a change of job, a Stop, a switch away then back to the same job, and a detached client. A previous response must stay silent. Show a positive fresh read after each rebound and Stop. Test duplicate delivery on each individual read. Suppress the duplicate.
- Compare last-arrival display, job plus conversation generation and Stop floors, those floors plus only read replies, and a one-use request handle invalidated on every new read or binding change. Give the floors the newest known generation when issuing calls. None may act.
- Reject inconsistent evidence, a wrong job or epoch, a stale recommendation, a bad count, and non-interoperable integers. Check that a later valid read still works. Test host validation separately from display ordering.

No claim about real IPC scheduling or speaker intent follows. A perfect order result cannot detect an unseen external change, a stale backend serving the latest request or a corrupt transport binding. The emitter and the adapter which connects a request to its response must be trusted.
