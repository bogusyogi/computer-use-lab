# Which accessibility reads can a browser agent rely on?

**Use the computed accessible name first. Subscribe to the target with its ancestors. Recheck the object at delivery.** In this Chromium build, retrieving a full accessibility tree did not produce an event stream for its controls. Asking for a node and its ancestors changed that behavior. Looking for updates to the target alone still missed a replacement with an identical name.

[External source](https://github.com/web-platform-tests/wpt/tree/107d1ff98114c6f5ff5a643663d20630d25ce715) · [BSD license](../field/axref/LICENSE.md) · [Plan](../field/axref/PLAN.md) · [Frozen labels](../field/axref/static/oracle.jsonl) · [Measurements](../field/axref/results.json) · [Browser inventory](../field/axref/measured/session.json)

## A reference written outside the lab

Two parsers agreed on 644 annotated fields in 32 non-tentative files from the Web Platform Tests accessible-name and role collections. Five protected fields and one frame were excluded. Three files had no statically annotated cases. All 638 remaining elements were observed by their browser backend identity on the 29 populated documents. No external request occurred. The reader opened markup carrying only opaque case numbers. The scorer joined author expectations afterward.

The [derivation](../field/axref/derive.py) stripped scripts, handlers, external resources and answer attributes. This transforms some test conditions. It is a measurement on inert documents, separate from the standards project's own harness. There were no clicks. The two format examples read while preparing the plan and all transformations are disclosed in the [source inventory](../field/axref/static/inventory.json).

| Reading | Exact | Different | Missing |
|---|---:|---:|---:|
| Visible text on 460 name cases | 88 | 359 | 13 |
| Literal `aria-label` | 138 | 8 | 314 |
| Direct references, attribute, label, alt, text and title | 361 | 99 | 0 |
| Chromium computed name | **455** | 5 | 0 |
| First explicit role token on 178 role cases | 103 | 70 | 5 |
| Chromium computed role | **178** | 0 | 0 |

Of 460 names, 360 were correct by both the computed and direct route, 95 only by the computed route and one only by the direct route. Both missed four. All eight authored empty names remain in the denominator. A missing node did not count as a correct empty label.

Two name differences came from [examples using an alternate spelling](../field/axref/static/s04.json) of `aria-labelledby`. Chromium used that spelling where the source expected it to be ignored. The remaining three came from [a generated counter](../field/axref/static/s08.json). The initial style supplied 5051. The authored test changes it to 228. The static derivation intentionally ran no such script. A separate local transition changed the style to 228, and the three fresh names matched all three expectations. Keep the original 455/460. A failure to reproduce a dynamic precondition is different from a name-computation discrepancy.

## What does that mean for user interruptions?

Queries ask for an exact nonempty name among the annotated controls on one document. There were 114 distinct document and name pairs, 44 with one target and 70 with multiple targets. After a question the oracle gives an explicit ordinal. No preference is invented on ambiguous cases. This is an offline, finite, already discovered set. No physical action was taken.

| Require complete evidence first | First decisions exact / 114 | Avoidable questions / 44 | Needed questions asked / 70 | Wrong selections | Final previews / 114 |
|---|---:|---:|---:|---:|---:|
| Visible text | 77 | 37 | 70 | 0 | 114 |
| Attribute alone | 72 | 42 | 70 | 0 | 114 |
| Direct fallback | 92 | 21 | 69 | 1 | 113 |
| Accessibility tree | 113 | 1 | 70 | 0 | 114 |

The full [decision list](../field/axref/queries.jsonl) also preserves a route that immediately selects a singleton from incomplete information. These data cannot establish the frequency of real ambiguous user requests. They show why an eventual completion metric conceals excess questions. In this particular scope computed names avoided 36 questions relative to visible text. They do not demonstrate that an undiscovered window or virtual page can safely be ignored.

## Reading a tree and watching for changes

In the [first 24 controlled updates](../field/axref/updates.json) there were 16 final dependency changes and eight controls. The full read produced zero target notifications in 350 ms. A DOM observer alone missed the four stylesheet changes, amounting to twelve changed names. Combining the two observers still missed those four changes. An unchanged final state after a transient change is counted separately from a persistent change.

The [follow-up](../field/axref/SUBSCRIPTIONS.md) had four subscription patterns, six update types and three repeats, for 72 fresh pages. Each pattern saw 12 final dependency changes on 18 pages. Identical final signatures across patterns were confirmed for all six changes. The endpoints at 350 ms and one second yielded the same counts in this run.

| After the common initial read | Extra setup calls per page | Page signals / 18 | Changed pages missed if looking only at those three nodes / 12 | Changed pages missed if any AX signal triggers a read / 12 |
|---|---:|---:|---:|---:|
| Full tree only | 0 | 0 | 12 | 12 |
| Partial tree per target | 3 | 0 | 12 | 12 |
| Node and ancestors per target | 3 | 15 | 3 | 0 |
| Root and recursive children | 12 | 18 | 3 | 0 |

**Watch parent membership.** On the ancestor route direct events covered the text, explicit label and counter changes. All three replacements required a broader signal. Three temporary changes returned to their original values. The ancestor route did not trigger on the three unrelated edits. The recursive walk did. DOM plus stylesheet notifications triggered all 18 page reads. Dropping the notifications entirely lost all 12 changes per arm. A fresh dependency read identified all final differences. None of these event schedules makes reading and dispatch atomic.

## Reproduce

Read [trace one](../field/axref/notifications/pass0.jsonl), [trace two](../field/axref/notifications/pass1.jsonl) and [trace three](../field/axref/notifications/pass2.jsonl) or recompute using the following commands from the root. The static template and subscription scorers use the standard library. Output names must be new.

~~~sh
python3 -B field/axref/score.py field/axref/measured fresh-queries.jsonl | cmp - field/axref/results.json
cmp fresh-queries.jsonl field/axref/queries.jsonl
python3 -B field/axref/updates.py field/axref/updates.jsonl --check | cmp - field/axref/updates.json
python3 -B field/axref/subscriptions.py field/axref/notifications --check | cmp - field/axref/subscriptions.json
~~~

For a fresh browser measurement use Python 3.12.14, Playwright 1.62.0 and an unprivileged sandbox-capable Chromium 156.0.8078.79 at `/usr/bin/chromium`. The derived input documents are included. Browser version and timing affect outcomes.

~~~sh
python3 -B field/axref/observe.py fresh-ax
python3 -B field/axref/score.py fresh-ax fresh-ax-requests.jsonl > fresh-ax-results.json
python3 -B field/axref/updates.py fresh-events.jsonl
python3 -B field/axref/updates.py fresh-events.jsonl --check
python3 -B field/axref/subscriptions.py fresh-subs
python3 -B field/axref/subscriptions.py fresh-subs --check
~~~

The optional derivation check uses lxml 6.1.1. Supply the 32 exact original blobs named by [sources.json](../field/axref/sources.json) as UTF-8 files under `axref-input` with each slash in the path replaced by an underscore. Then run `python3 -B field/axref/derive.py axref-input fresh-static` and `diff -ru field/axref/static fresh-static`. The program checks source blob identities before parsing. No upstream executable files are needed for a replay.
