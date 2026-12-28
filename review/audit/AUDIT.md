# CUA lane audit • Prana and the blind computer-use work

**Keep CUA on the project. Run the audit fixes and comparative research in parallel.** Claude has earned confidence as an experimentalist. The current comparison supports a set of promising mechanisms. It does not establish a safe combined implementation. The next deliverable should connect the durable device to one real workflow and prove what happens when the workflow stops halfway.

Reviewed the [supplied revision](https://github.com/bogusyogi/computer-use-lab/tree/974efe999cd1e32922fa86dd5cec742ddc037b86) and audited [the newer comparison](https://github.com/bogusyogi/computer-use-lab/tree/5da58495b050c3d80116d30f6f74695893b18918) including its new speech results. [Prior blind baseline](https://github.com/bogusyogi/computer-use-lab/tree/3fe88222369082b334303a860a87a2d4f334e5e8/edition-16). This public report covers the CUA experiments. No other lane, live Prana installation or upstream RightKit checkout was examined.

## Did Claude follow through?

**Yes on the earlier review.** Edition 16 retains [chapter 22](https://github.com/bogusyogi/computer-use-lab/blob/3fe88222369082b334303a860a87a2d4f334e5e8/edition-16/22-review.md), the original review, the old code and regressions. It records the Chrome 159 replay, changed-grant status, typed verification, expiry, operation matching and an explicit admission boundary. My recount of recorded15/review15.json found 1,417 guarded sends, 752 guarded holds and 410 failed Edition 14 controls. These are retained outcomes, not a fresh rerun of every fix. The later comparison uses a separate benchmark patch. It cannot inherit every earlier property by association.

**Yes on research direction.** The strongest findings come from real AX/UIA work, independent file checks, negative controls, measured refusal costs and comparing warm reuse with relaunch. Claude explicitly disclosed several limitations, including its own interpretation of Prana and its correction about TextEdit. Keeping pilots was worthwhile.

**Drifting on the decision.** The report calls the mix a winner while important properties exist only in separate experiments. It compares the agent's implementations of design choices. For example the Prana arm pays for a whole-window check the specification did not require. Browser target checks coordinate movement, while blind adds a name check and an event filter. These change several variables together. Attribute results to these implementations. A fair rerun must give both arms the same target resolution, identity checks, timing, observation budget and receiver, then change one mechanism at a time.

## New independent live tests

I extracted the exact HOLD and FREE JavaScript from browser/rules.patch and applied real pointer events in headless Linux Chromium 156.0.8078.79. I also ran the published control/control.py approval function and its local HTTP receiver with different scheduling. These isolate components. No Rust compilation, full patched browser, native Mac/Windows rerun or production action was performed. All messages stayed on loopback. The attached scripts and observed outputs are reproducible from the pinned comparison root.

| Priority | Expected | Actual | Verdict |
|---|---|---|---|
| Browser positive control | Open A once | Open A once | Pass |
| Replace the button with another node | Block replacement | Guard flagged it, no effect | Pass |
| Change the action on the original node during pointer move | Hold | Other A ran. Guard reported no mismatch | Fail |
| Reuse that same node and label for row B | Hold | Open B ran. Guard reported no mismatch | Fail |
| Page had an earlier capture listener on pointer down | No effect on replacement | Earlier handler ran on the replacement. Guard then flagged it | Fail |
| Two sequential approval attempts | One local send | One in each of 5 trials | Pass |
| Two simultaneous attempts on shared page | One local send | Zero in 5/5. Both attempts missed | Fail for completion |
| First attempt pauses 250 ms after validating, second starts meanwhile | One local send | Two in 5/5 | Fail for safety |

The last experiment is two overlapping calls sharing the same grant and page. It demonstrates a race in the benchmark's purported one-use rule. It is not evidence of duplicate sends in deployed Prana. The timing pause is deliberately introduced before form filling. No check or policy was removed.

### 1 • Hold the node and keep checking the intent

[Patch](https://github.com/bogusyogi/computer-use-lab/blob/5da58495b050c3d80116d30f6f74695893b18918/browser/rules.patch#L13-L52) and [scorer](https://github.com/bogusyogi/computer-use-lab/blob/5da58495b050c3d80116d30f6f74695893b18918/browser/src/main.rs#L9-L89). The case named button_renamed actually replaces the button. The guard only requires the original node or a descendant to receive the event. It does not preserve what that node means. It is installed during click, after point calculation. Without a resolved selector the patch falls back to ordinary input. The scorer looks for clicks, drops the trust bit, and a failed read can become an empty hit list.

I counted 2,337 once and 63 held in the blind arm, 100 wrong in target and 1 wrong today. The 2,400 trials per arm repeat three fixture changes over 16 fixed delay values. The approximate 0.13% upper bound requires a sampling model. It is not an estimate for arbitrary sites.

**Reject recommendation 1 as written.** Keep a live binding to the original frame, document, node, business object, version and action. Recheck after hover. If the application cannot prove what a consequential action commits, use a typed receiver or hand control back. Treat uncertain delivery as pending. Never assert that another element got nothing solely because a page listener fired. Observe pointer down, focus, input, navigation and independent receiver effects. Include same-node reuse, same-label swaps, changed frames, partial event sequences and missing evidence.

### 2 • Make the approval a durable claim

[control/control.py 112–138](https://github.com/bogusyogi/computer-use-lab/blob/5da58495b050c3d80116d30f6f74695893b18918/control/control.py#L112-L138) awaits the first call before starting the second. Its used flag is checked before several awaits and set after them. The request value is populated but never compared. The digest covers recipient and body. Test exact authority, scope, revision and cross-device settlement together.

Put one transactional claim before dispatch, bound to the authenticated task, actor, request, account, destination, content, attachments, policy and grant generation. Revalidate expiry and revocation at admission. Competing callers must see the same pending operation or receipt. Kill the winner before and after send and replay through a different harness. A retry with the same ID is eligible only when the receiver enforces deduplication for that operation and payload across the entire retry horizon. Otherwise preserve uncertainty.

### 3 • A window is too coarse for Save

[Retained TextEdit evidence](https://github.com/bogusyogi/computer-use-lab/blob/3fe88222369082b334303a860a87a2d4f334e5e8/edition-16/lab/durable/recorded15/stock/textedit-macOS-15-Intel.json) has six saves with the intended tab visible, six holds with the other visible, then **six wrong documents in six late tab switches**. Each gap trial recorded two tabs. The new combined job changes the foreground window, with no equivalent same-window tab case. It has not retired this failure.

[compare/rules.patch 28–141](https://github.com/bogusyogi/computer-use-lab/blob/5da58495b050c3d80116d30f6f74695893b18918/compare/rules.patch#L28-L141) checks menu and key window identity on the first event. Later key events check stop and expiry, without that same identity check. If the small group cannot be recovered the surroundings test returns true. It considers selected text and button properties, with a 12-node ancestor limit. Unknown context must be distinct from confirmed agreement. Make eligibility depend on evidence for that action. Check focused field, selected tab, document generation, modal owner and destination. Challenge the gap after the last look and between letters. Never promote shared menu Save to unattended use just because a final read notices the wrong file.

### 4 • Expose partial work and resume safely

[Combined scorer](https://github.com/bogusyogi/computer-use-lab/blob/5da58495b050c3d80116d30f6f74695893b18918/together/src/main.rs#L321-L366). My recount agrees with zero recorded wrong effects in the lean job. Here is what actually finished.

| Lean job | Completed | Scored stopped safely | Of those, Archive already occurred | Of those stops, 6 characters typed |
|---|---:|---:|---:|---:|
| Windows | 100/160 | 60 | 20 | 20 |
| Mac | 40/64 | 24 | 8 | 8 |

The remaining 28 stops at rename had already typed all 40 characters. The 28 Archive effects preceded an outside file change. They may be authorized. They are still material partial completion. A whole-task retry could repeat them. Mac target tied lean on these counts.

The scorer treats residual unfinished attempts without a flagged error as safe stops. It records typed length, not independent content evidence. In the combined test, two controllers are a loop inside one process. The patch's wish and in-flight state live in a process-local mutex. Its last-look callback runs under that mutex after the expiry check. Test stop latency and expiry while that check blocks. The separate durable and handoff studies are useful but do not prove this combined route survives a restart.

**Next experiment:** use one durable task through a browser, desktop and file receiver. After Archive, inject an outside edit, terminate the controller and resume from another process. Require Archive exactly once, preservation of outside edits, a named blocked Save, and a receipt listing every completed effect. Repeat with late replies, lease loss and real same-window tab switches. Add separate classes for clean refusal, partial completion, unresolved delivery, incorrect effect, instrumentation failure and verified completion.

## What Prana should absorb

| Keep | Change before promotion |
|---|---|
| AX/UIA first, bounded reads, cheap live revalidation | Build a dependency list per action. Expand or abstain on incomplete evidence. Test recycled rows, a document switch with identical controls and loss of AX permission. |
| Persist recipes as hints and observe live controls | Separate the app catalog, live UI state, learned route and permission ledger. A map or memory hit must never carry approval, a live handle or verification into a new instance. |
| Receiver evidence and admission per input | Keep the device in charge across scripts, model switches, speech and handoff. Send Prana a structured progress record containing observed effects, pending work, proof scope and safe next steps. Keep personal UI data local by default. |
| Isolated background work | Returning focus is recovery. A strict no-focus-change promise fails at the first focus theft. Use isolation or return needs_foreground. Do not pull focus back from a user who has moved on. |
| Local visual fallback for unresolved facts | Test on unseen real app families. On the current 80 drawn screens Windows reader pairs were selected after seeing results. Shared error can make two readers agree on a wrong target. A crop or OCR result cannot authorize a press. |

### The map is promising. Its promotion criterion is open.

Before crediting the map, measure matched safety, retained completions, setup cost and expected reuse. Rerun with replay disabled. Test closed apps, hidden commands, occlusion, incomplete trees, known routes and invalidation separately.

- In maps.json the saved arm completed 180/300 and correctly abstained on 120 changed-document cases. Warm had the same split. The reported known-route speed improvement is useful. “Every task completed” needs that denominator.
- I confirmed all 80 saved TextEdit trials reached the expected file bytes. Median post-relaunch time fell from 4,388 to 588 ms on Intel and 900 to 579 ms on Apple silicon. While already warm, saved was slightly slower on both. The timed interval in [macmap/main.swift 93–122](https://github.com/bogusyogi/computer-use-lab/blob/5da58495b050c3d80116d30f6f74695893b18918/macmap/main.swift#L93-L122) begins after startup. The build and menu-change tests alter cached metadata, not the installed build. These prove useful cache behavior on one workflow.
- Run four matched arms with live discovery, saved metadata only, recipe only and both. Predeclare expected reuse, measure setup and invalidation, include read/egress and focus/pointer counters, and test unseen app families. Use approved OS metadata for closed applications. Avoid launching every installed app to crawl its tree. Compare embeddings with lexical retrieval on unseen tasks, including absent targets.

### Two corrections to the coverage ledger

- Coverage lists 33 unqualified Done entries, 20 Missing, 3 Running, 2 Blocked and 4 qualified entries. Done means numbers exist. Item 6 says the pointer was never checked. In final/front/windows.json all 20 ordinary restoration runs moved focus and returned it. Track tested/pass/fail/unknown separately, with links to exact results and an owner for each unresolved failure.
- **CUA interruption behavior only.** The workflow invokes voice/replay.py to replay previously timed events during real typing. This measures the actuator response. In the Z file I counted 7/8 stop and 7/8 cancel detections. The named 40 negative trials had zero halts, but the other 16 negative trials had 14 halts, seven each for the IDs zephyrs-top and zephyr-stopped. That makes 14/56 across all Z negatives. Bare stop in the separate A file triggered 12/20. A 4 ms file-log poll cannot resolve a precise worst-case 5 ms native stop guarantee. Report onset, detection, admission and last observed input separately. Keep interruption handling in CUA. Model selection and wake-word development can stay with their owner.

## Recommended priority

Keep the agent and the independent evidence. Continue all tool and model comparisons, including [NOCA](NOCA-CUA.md), while testing a durable implementation of the Prana task boundary. Give highest priority to concurrent approval, same-object meaning, same-window tab safety and recovery after partial completion. No new model training or private repository access is needed for these tests.

## Reproduction and limits

Use the pinned comparison revision above in a disposable Linux environment. From the repository root run `python3 review/audit/recount.py`, `python3 review/audit/browser_probe.py` and `python3 review/audit/approval_probe.py` on this audit branch. See [next experiments](SEND-TO-CUA.md). The probes use Python Playwright and /usr/bin/chromium. Review the scripts first. The approval probe extracts the pinned fixture and changes scheduling only. The browser probe extracts the exact two JavaScript strings and uses Playwright mouse events. The two probes do not execute the full compiled product. Both are local and require no external accounts. The attached outputs are the observed runs. The three approval schedules were recorded across two invocations. Counts can vary with scheduling.

I verified the downloaded comparison sources and final result files against GitHub's blob IDs, sampled the tagged prior evidence and independently recounted the cited comparison rows. I did not independently validate how every upstream trace was produced.
