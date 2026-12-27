# Corrections to Edition 13

Read this before chapter 20. It takes precedence over chapter 20, the HTML reader, NEXT.md and Verification.md. These corrections were written after a separate recount of the raw records, which confirmed the published numbers. No study, test or reader build was run after they were added.

1. **"Restart safety is solved" is too strong.** The evidence covers controlled targets on one Linux machine, with the device killed by SIGKILL. Power loss, disk failure and a full disk were not run. No production application, Mac or Windows driver is qualified.

2. **The lost-reply fault is not proven by the campaign records.** In all 200 `lost_reply` trials the client closes its connection without reading, as [campaign.py](lab/durable/campaign.py) shows. The recorded timelines hold only the later replay, and [audit.py](lab/durable/audit.py) sets `injected` to true for every trial without an error. tests/Reliability.md asks for the injector's own record. Those 200 trials show one input and one effect after a replay. They do not independently show that the first reply was lost. **The "1,000 eligible" score depends on this assumption.** Status: open. It needs a recorded disconnect, a stricter audit and a new cohort.

3. **One cohort name was used for four campaign runs.** Each should have had its own name. All four reported 1,000 of 1,000 written once. They must not be pooled.

| Configuration | Finished (UTC, 27 December 2026) | Why it was run | Raw records |
|---|---|---|---|
| `918ef4f9` | 08:34 | First full recording | Not in this package |
| `e40d376a` | 08:46 | A weakened control had removed two guards and was split | [Restored](lab/durable/recorded/pilots/campaign-e40d376a/manifest.json) |
| `59fcc979` | 09:04 | The package review found another control that removed two guards | [The published run](lab/durable/recorded/campaign/manifest.json) |
| `59fcc979` | 09:17 | Live re-run from the extracted ZIP | Totals only, not in this package |

The kill matrices, guard scenarios and save study were also recorded again each time. The first browser and GTK matrices are in `recorded/pilots`. The second set is in this project's Git history at commit `a48c422b`.

4. **A completed effect cannot be authorized again.** Once an effect is consumed, a later task with an identical binding is refused for good, even with a new authorization. Chapter 02 allows such a request. The ledger treats a changed revision or payload as a different binding. This is a design gap and belongs in the build queue: add an authorization identity issued by the host and shared by competing routes.

5. **Code review found three defects that the trials had not shown.** All were fixed before the published recordings. tests/test_durable.py covers the first two, and the `touched` cases of the save study cover the third.
   - A click could be sent twice. If its readback was cancelled, the device treated the click as never sent.
   - Stop could report "released" while a write was still queued, if the grant's requirement had been renamed.
   - A file with only a new time stamp made Neovim ask a question in the middle of a save.

6. **Database rules are only part of the protection.** Python and the drivers decide when a slot is released. The first defect above was such a decision, and SQLite could not prevent it.
