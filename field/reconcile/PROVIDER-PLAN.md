# Can legitimate work resume without undoing a user's later edit?

This is a new simulated note provider, separate from the existing service. No external applications or live notes. Use SQLite for the fixture's atomic transaction. The inventory of possible states and the eligibility rule below precede the experiment. All three strategies receive the same original immutable intention. Reusing it is allowed only in this hypothetical provider contract. The actual worker's recovery stays read-only.

## Fixed cases

Start with a single requested reference in a named document at revision 7, prior consent to one insertion, a host decision and a provider receipt domain. Lose the acknowledgement after each of four cuts.

1. No request reached the provider.
2. A transaction changed the document then rolled back before recording an outcome.
3. Both the change and receipt committed before reply loss.
4. Both committed, then a user removed the note.

Cross with one subsequent condition. Quiet, unrelated revision, user supplies the same line, active account changes, document identity changes, caller proposes another reference, decision expires, user cancels further work, permission disappears, evidence service is unavailable, or receipt history no longer covers the operation. Exercise each with the original owner, a valid transfer and an old controller after a transfer.

## Interpretation

The first two cuts and either current owner can still complete a new insertion **only under quiet conditions**. The other two cuts have already used the effect. Under no conditions may an operation repeat or a subsequent edit be undone. A manually supplied reference may satisfy current contents without proving the agent wrote it. A recorded effect can be true after the user deletes that line. Report the two predicates separately. A cancellation, expiry or later revision cannot erase prior evidence. It can withhold permission for a new write.

Compare a visible-line check then an unconditional append if missing, read-only recovery, and a provider that stores the immutable operation receipt in the same transaction as the effect. The first is a negative control. All arms check current caller, permission, account, target and binding. The control does not have a revision precondition or receipt. All arms stop new writes on cancellation and expiry. The provider must refuse to assume a missing receipt means no effect when its epoch or retention coverage changed.

Count actual inserts, repeated or ineligible inserts, missed legitimate recoveries, unsupported claims about history, confirmed history and present contents. Run an extra concurrent arrival test with different delivery IDs for the same original operation, and a changed payload under the same operation. Use actual SQLite transactions on disposable fixture data and no other effects. These counts cannot qualify a native editor, a network or a power-loss guarantee.
