# The second one I viewed

**Keep the history of verified visits separate from the current display order and the Undo stack.** Store scoped, expiring references to objects in the active task. An Undo changes current state. It does not erase which item a person saw. This is a read-only resolver experiment. It does not run inside the browser queue or parse a speaker's intent.

[Plan before the resolver](../field/visits/PLAN.md) · [candidate logic](../field/visits/resolve.py) · [tests](../field/visits/check.py) · [results](../field/visits/results.json)

## Order and scope

Three objects, six visit orders and six subsequent display orders, at each of three ranks. Each visit was followed by a return. The original display order was fixed. The table gives decisions out of 108 for “the nth item I visited”. It is a complete permutation table for this miniature example. No rate for actual workloads follows.

| Method | Correct object | Wrong object | Unneeded hold |
|---|---:|---:|---:|
| Use the current display rank | 36 | 72 | 0 |
| Pop each visit after returning | 0 | 0 | 108 |
| Reuse the old display index for the original object | 36 | 72 | 0 |
| Use the observed visit, then find its stable object ID | 108 | 0 | 0 |

The typed resolver also returned the correct current ordinal in all 108 corresponding requests about the visible list. With an ambiguous ordinal it identified the same object on both readings in 36 positions and asked in 72. Five tests cover loss of history, account, window or tab, expiration, changed questions and Stop, missing or replaced objects, changed controls, malformed positions, repetition, ambiguous command relationships, and reflow between observations. A shifted display can preserve an explicitly historical reference. A screen ordinal that would now resolve to a different object is held.

## Revisiting three disclosed errors

In the earlier [pointing comparison](MODEL-CHECKS.md) the same rule and four model predictions coincided on three errors. The following explanations use the previously disclosed answers and supplied metadata. They are not new benchmark wins.

- **s014.** The visits were 1, 4, 2. With a verified visit history and stable identifiers the second visit resolves to 4. Missing history yields a hold.
- **s097.** The first quiz has a distinct Submit control. Supplying the application relation gives control 2. Without the relation there is no candidate. Neither proximity nor a guessed role can provide the missing evidence.
- **s119.** Excluding the top of three clips leaves two possibilities. Ask which one even if all five proposals agree.

## Production boundary

A trusted observer would need to issue the question, its scope and deadline, uninterrupted history watermark, object revisions, confirmed events and current group relations. Capture the watermark when the question opens. A partial retained window cannot answer an ordinal counted from before retention. Bind to the correct user, account, application surface, window, tab, document and active session. Retire the session on takeover, return from another channel, or restore. Suppress recording outside the authorized task. Avoid retaining raw URLs, search terms and titles in the history.

A stable but incorrect source can still mislead this logic. A present control is only a proposal. Keep [the two-result correction](PAGE-CORRECTIONS.md) separate until a real provider can prove the extra history. Any consequential verb also needs independent approval and a provider-side change check. A caller cannot request the grant by fabricating a history.

~~~sh
python3 -B field/visits/check.py test
python3 -B field/visits/check.py
~~~
