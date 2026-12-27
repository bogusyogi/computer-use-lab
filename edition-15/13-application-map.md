# A local application map

Build an index of **what an application can do**, then resolve **what it can do here, now, to this object**. The best discovery in our editor was the command interface. It advertised 102 commands alongside 318 accessibility nodes. Three settings changed there without any corresponding change in the sampled menu state bits. Which source is best depends on the fact.

## Four different lifetimes

| Layer | Store | Refresh | Never infer |
|---|---|---|---|
| Installation | User profile, app identity, installation instance, build, language, declared handlers and launchable entry points | On enrollment, runtime startup, package changes and low-rate reconciliation | Presence of a usable window |
| Capability | Published verbs, parameter and state types, provider, scope, verified meaning and availability rules | On provider connection, build changes and capability events | Permission from a verb, or equivalence of two similarly named verbs |
| Learned route | Semantic landmarks, relative path hints, guards, observed transitions, failure examples and test history | During permitted use, re-observe on drift and expire per dependency | Permanent object identity or universal coverage |
| Live session | Process birth, window generation, modal owner, focus, selected object and revision, current enabled state and provider handles | In memory, event driven with a bounded fresh read before action | A reusable handle after termination or a transferable approval |

An app installed twice, two profiles, two origins inside the same browser and two documents inside the same window need different scopes. Keep one canonical operation with several possible locators when there is independent evidence of equivalence. Preserve collisions until that evidence exists. In our sample, **Save** named both a menu item and a toolbar button.

## Startup, launch and scheduled work

1. **First enrollment.** Ask the operator to select profiles and app scope. Offer metadata-only discovery across the allowed installation catalog. Exclude sensitive applications at source. Record where each result came from, including gaps. No broad window title or document text collection.
2. **Runtime startup.** Subscribe to lifecycle events, then collect a baseline and reconcile queued changes. Diff metadata against the last complete scan. Missing rows in a partial scan are unknown. Only tombstone an app on confirmed removal. A changed identity discards prior live bindings immediately.
3. **Application launch.** Bind the new process instance to an approved install. Wait for provider readiness without stealing focus. Inventory top-level windows, supported commands and high-level groups first. Defer children until needed. A slow or incomplete provider gets a bounded worker and a retry budget. A first launch wizard is a separate state.
4. **As the user works.** Update only affected branches on window, focus, selection, bounds, structure or action-state signals. Keep events small. Coalesce bursts by instance and generation. A missing sequence, observer restart or transition without a matching window forces a scoped resample. Many native sources have no reliable sequence numbers, so also reconcile on wake and before use.
5. **Idle schedule.** Reconcile the metadata catalog and expired descriptors. Start with a daily idle metadata diff and no scheduled application launches. This interval is a starting choice to measure. Opening menus, realizing virtualized rows, launching a closed app and switching tabs are separate actions. Explore freely only in a specifically authorized, isolated test environment.
6. **Exit and removal.** Expire all live state at exit. On revocation purge the affected shapes, aliases, vectors, queued work and derived caches. Keep any legally necessary, minimized accounting for outstanding effects separate. Avoid replaying an old action when a similarly named program appears.

A complete installation inventory is often impossible. Portable apps, remote windows, plugins and browser applications may appear only at runtime. Treat the map as a list of observations with explicit coverage. It is never an exhaustive list of everything the user could do.

## Compile one request

For a structured request to save an approved document, the controller already has a typed object and destination. No language model is needed to interpret them.

```text
Bound requirement
    → filter by owner, profile, capability, object and revision
    → resolve matching live window and modal chain
    → choose a qualified command or rebind a learned UI route
    → check actual recipient, constraints, effect allowance and consent
    → reserve once and issue one input
    → verify the intended artifact and account for collateral effects
    → record a receipt, invalidate changed facts and answer
```

In the isolated editor we discovered an application group and a window group. A clean document exposed a disabled `file.save`. A text edit enabled it. We invoked the window action once, observed it become disabled and compared actual file contents. Disabling alone would have been insufficient. All three cycles passed. A different editor may route Save to the current tab. Require the subject checks from chapter 06 before using that route.

If an exact route is inapplicable, return a reason. A missing permission calls for a grant request. Two plausible documents call for clarification. A stale locator calls for re-observation. An unknown effect calls for a stronger route or handoff. A timeout after a possible send calls for reconciliation.

## Where embeddings help

**The index is useful even when no embedding model is installed.** Keep exact command IDs and locally approved aliases first, then token, prefix and character matches. Restrict candidates to eligible apps, surfaces and object types before ranking. For optional semantic search, embed short approved capability descriptions, including scope and effect. Never embed arbitrary window titles, private document values, hidden input content or user activity streams.

Store vector model version and content provenance beside the entry. Purge vectors with their source. Rebuild on a model change. Treat vectors as sensitive derived data. If a local model is used to embed each free-form query, that path has inference cost. A fixed, typed recipe needs no such step.

| Mousepad retrieval, 24 paraphrases | First choice correct | Correct within first three |
|---|---:|---:|
| Exact label | 0 | 0 |
| Token and trigram | 5 | 6 |
| Mean of 100-dimensional GloVe word vectors | 1 | 5 |
| Equal text and vector weights | 4 | 6 |
| Text with curated aliases | 17 | 21 |
| Text and vectors with the same aliases | 16 | 22 |

All methods got 12 literal requests right. The ranked methods supplied candidates for **all 12 hold cases**, including negation and unsupported requests. A ranker that must return a result cannot certify intent. The aliases and prompts were hand-authored together, which favors the expanded dictionary. No claim about general sentence encoders follows. Evaluate those on unseen apps, languages and rejected requests before paying their cost.

## Executable parts

The [SQLite example](lab/map/catalog.py) persists reviewed control and command structure and keeps live state in memory. It exercises incomplete event streams, revision changes, restart and removal against the recorded data. It is an offline demonstration. It has no scheduler, permission store, secure erasure, real event subscription or input driver. Separate native runners exercise actual application and window reads. The [reproduction guide](lab/map/README.md) shows how to run each independently.

For a deployment, place the index behind the device service. Enforce caller-specific projection on every query, protect local storage using the platform profile and keep content out of logs. A full-text index can leak deleted entries through its journal or backups. Use profile-scoped retention and deletion controls. Do not make the embedding store an additional source of authority.

