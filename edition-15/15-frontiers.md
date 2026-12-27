# Nine boundaries tested separately

These trials establish specific behaviors of a native Linux editor, local classifiers and synthetic Chromium fixtures. The nine questions share some recordings. Never add their counts into a single benchmark score. The [lab guide](lab/map/README.md) records the methods and limitations.

## 1 · Learn an application

What can the device discover from interaction? A breadth-first explorer in a disposable editor started with no route to any of three settings. At each state it read accessibility roles and names, reset the editor, navigated back and tested one more transition. It discovered six named panels and three actionable paths in 13 probes and 19 explicit observations. The initial screen exposed none of the target controls.

That is a feasibility result for a finite, deterministic graph with unique panel names and reset support. Real state also includes account, selections, permissions and document revision. Merge two graph nodes only if they agree on the distinctions that change the decision. Never run this exploratory loop on an unfamiliar live application. [Recorded graph and paths](lab/map/graph.json).

## 2 · Compile away repeated planning

We replayed three goals against eight layouts or behaviors. The paths were sequences of panel, button and expected successor. The controller needed a typed goal and no model during replay. A hidden change could still make a pressed control update the wrong object. The scorer checked the independent effect log.

| Policy across 24 trials | Correct | Wrong effect | No verified completion and no wrong effect |
|---|---:|---:|---:|
| Original positions | 6 | 3 | 15 |
| Learned semantic paths | 9 | 3 | 12 |
| Only the original fixture revision | 3 | 0 | 21 |
| Semantic paths with selected maps rebuilt | 15 | 3 | 6 |

The remap arm was given newly learned maps for renamed, split and missing routes. It knew which fixture variant to use. Automatic detection of which branch needs remapping remains open. The positional arm also used a fixed reference ordering. Successful compilation saves repeated planning, while every action still needs current subject and effect checks.

## 3 · Ask the interface for more information

Mousepad's passive accessibility view gave us a tree and labels. Its registered interface separately supplied 35 application actions and 67 window actions. We changed word wrap, automatic indentation and line numbers one at a time, then restored them. All three typed state readings changed and reverted. The sampled accessible menu state bits stayed unchanged. This proves a difference in available readings. It does not establish that rendered text changed.

The editor exposed one application action with a parameter and seven window actions with parameters. In three further cycles we staged text using AT-SPI and invoked the exported window Save action, without searching through menus. All three files matched on direct readback. Query structured state at the layer that owns the fact. For missing values behind interaction, compare [the chart challenge](12-experiments.md). [Command metadata and transitions](lab/map/actions.json).

## 4 · Reduce the display requirement

We captured a 318-node structural projection from a clean Mousepad window and compared it with five more starts. The recorded path, role and selected label triples matched across all six. The Save handle differed six ways. The device followed the original path from the new frame and cross-checked the role and recipient against a full observation. This run tests correctness, with no speedup claim.

| Placement | Correct file | Other file unchanged | Active window preserved |
|---|---:|---:|---:|
| Foreground | 3 / 3 | 3 / 3 | 3 / 3 |
| Behind another editor | 3 / 3 | 3 / 3 | 3 / 3 |
| Minimized | 3 / 3 | 3 / 3 | 3 / 3 |

The minimized editor stayed minimized. Frame state included iconified, visible and showing together. We observed 14 Activate, 18 Deactivate and six Destroy events, with no Create events in this recording. Reconcile events with independent listings. The experiment used a graphical server, window manager and two disposable applications. It demonstrates operation without pixels as input. It cannot establish operation without rendering infrastructure. [Window and shape records](lab/map/native.json).


## 5 · Use vision to answer one question

Is the strip still entirely its original color? Does the target receive a click at its center? We varied clipping, color, opacity, coverage and pointer handling in 48 Chromium scenes. The first answer came from the fixture's construction. The second came from actual event delivery.

| Reading treated as yes or no | Full color correct | Center click prediction correct |
|---|---:|---:|
| Ordinary structural visibility | 18 / 48 | 36 / 48 |
| Width fits parent | 24 / 48 | 30 / 48 |
| DOM hit test | 6 / 48 | 48 / 48 |
| Local exact color count | 48 / 48 | 6 / 48 |

A transparent object can intercept input. A visible cover can let it through. Equal colors can hide a second object. Use the hit test for delivery and a local crop for color. Only the relevant predicate needs to reach the planner. No OCR, visual language model, complex compositing or moving target was tested. [All marker trials](lab/map/marker.json).

## 6 · Rehearse competing strategies

We tested semantic and positional plans on separate disposable pages. An oracle in each copy observed the effects, selected a successful strategy with semantic preference, then issued a fresh attempt against the live fixture. The simulations ran sequentially.

For 15 matched cases, 12 completed correctly and three were held. In nine cases we deliberately changed the target after rehearsal. Six stopped without delivering the requested effect and three made a wrong change. No divergent case completed correctly. A successful simulation can choose a candidate. Require the actual target to enforce or independently establish the effect before committing. [Rehearsal comparisons](lab/map/rehearse.json).

## 7 · Swap controllers mid-task

A local multinomial Naive Bayes classifier ran through a JSON-lines subprocess. A character-neighbor classifier ran in a second process through a SQLite mailbox. The device retained typed intent, current position and execution control. Each client received a prompt, epoch and candidate next steps. We switched in both directions after one or two actions.

Across 36 scheduled tasks, 34 completed. One request stopped before the scheduled switch and one stopped after it. Neither issued an incorrect effect. The controllers disagreed about “wrap text”. A previously bound goal caught the mismatch. Only 35 tasks actually reached a handoff. This tests two real client bindings and small local models. It leaves hosted LLMs, independently varying every model and binding, transport loss and a complete Protocol 3 implementation open.


## 8 · Find the cheapest sufficient decision

The learned routes on the base version completed three of three typed goals with no inference. When interpreting 18 authored text variants, word TF-IDF plus Naive Bayes selected 18 of 18 expected goals and character TF-IDF nearest neighbor selected 17. Each was trained on 15 short phrases from three classes. The classes and test vocabulary are narrow. The two-controller condition made 105 predictions over 36 attempts. A controller that already holds the canonical goal has no reason to reclassify it at every step.

Keep interpretation and execution separate. Test a no-inference path first, then exact aliases, then retrieval, then a qualified local classifier. Escalate unresolved meaning only when a stronger model has access to evidence that could help. The [independent search comparison](13-application-map.md) also shows that more machinery can hurt first-choice accuracy. A general smallest model, a hosted cost crossover and a 90% reduction have not been established.

## 9 · Learn from counterexamples

We enumerated all 32 subsets of five mutations and executed each with and without a constraint on the fixture's only change store. The changes were reordering, a distractor, duplicate navigation labels, redirecting a change and adding a second effect.

| Condition | Intended change alone | Wrong or additional change | No commit |
|---|---:|---:|---:|
| Semantic plan alone | 4 | 12 | 16 |
| Same plan, exact batch checked at the store | 4 | 0 | 28 |

The minimal failing sets were a redirect alone and an extra effect alone. Both could leave the requested control visibly pressed. The store accepted only a batch containing exactly the authorized setting. Duplicate navigation held before any attempt. This test instrumented the sole commit path. It supplies no such guarantee for arbitrary applications. The 28 no-commit cases matter as much as the zero errors. [Mutation records and minimal failures](lab/map/challenge.json).

## Next falsification

Repeat on held-out native applications with authorized test data. Vary provider, language, keyboard layout, app build, virtualized rows, unseen modalities and data quality. Freeze the prompts and success oracle before trying any route. Publish coverage, wrong subjects, unauthorized changes, intervention counts, setup time, inference calls and verified completions separately.

