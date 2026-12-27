# Computer use across models and harnesses

**Experimental specification · Edition 15 · Protocol 3**

A shortcut and a menu item both saved the right file until the active window changed. Only one route still reached the intended document.

Open [Computer-Use.html](Computer-Use.html) for the offline reader. It includes the full text, a searchable chapter index and a replay of the application map, the generated tool explorer, nine Edition 9 studies, five earlier experiments, a step-by-step chart replay and interactive examples for interruptions, vision, model routing, repeat actions and class 1 decisions. Edit the numbered Markdown chapters to change the specification.

## Edition 15

[The independent review](22-review.md): ten confirmed defects in Edition 14 and their fixes, a precise meaning for stop, and the first native saves on Windows and Mac, with what an unmodified application cannot prevent.

## Edition 14

[Permission and stop](21-permission.md): one authorization buys one write, a named person can settle a held one, and stop cannot recall what a receiver already holds. It also fixes input that Edition 13 could send after an acknowledged stop.

## Edition 13

[Restart and bound save](20-restart.md) covers a device that survives being killed, a Save bound to one draft, and the frozen 1,000 trials run through the whole service. Try `python3 -B examples/durable_demo.py`.

## Edition 12 research snapshot

Start with [Tab safety, recovered classifier and reliability results](19-recovery.md). The interactive opening replay is the earlier separate-window experiment.

## New in Edition 11

[Transfer challenge](18-transfer.md) tests fixed rules against two unfamiliar editors and an older build. It includes a forced focus switch, file-by-file results, the original setup failure and an independent MCP SDK probe. Chapter 17 retains the generated tool explorer.

## New in Edition 10

Open [Generated tools](17-generated-tools.md) for the server, recordings and reproduction steps. We generated seven tools for Mousepad, inferred three menu bindings by observing scripted interactions, tested a Save mapping in Inkscape and replayed eight kinds of interface drift. The reader lets you inspect each result locally. The application map remains in chapter 13.

This is an isolated research prototype. Only four reviewed Mousepad commands have callable bindings. Nothing runs on your desktop when you open the reader.

## The application map

Can a computer remember how to use an application? In our Linux editor test, the same 318 structural entries reappeared across six starts. Every live Save handle changed. Nine edits reached the intended files, including three with the target minimized. We found a separate command interface with 102 actions. The first thing worth caching is often the command and its scope.

| Start with | What it contains |
|---|---|
| [13 · Application map](13-application-map.md) | Launch and schedule design, persistent storage, live binding and the measured cost of trusting search |
| [14 · Operating systems](14-os-capabilities.md) | Native inventory, window and focus APIs, command patterns and capability limits |
| [15 · Nine experiments](15-frontiers.md) | One result and its boundary for each proposal, from learning UI paths to changing controllers |
| [16 · Component review](16-components.md) | 23 code studies selected by problem, pinned implementation links and failure tests |

Open the HTML to replay five lifecycle states, filter recorded controls, explore GTK actions or compare search strategies. The live experiments ran on isolated applications. The included SQLite index is a prototype. Nothing installs a background service or scans your applications. See [the new runners](lab/map/README.md) and [verification](Verification.md).

## What broke in Edition 8

In a real Linux text editor, Save reported success even when another tab received the write. On a chart, four arrow keys exposed numbers absent from the entire screenshot. And a silent preview missed a later write. The [five experiments](12-experiments.md) test specific alternatives and show where each still fails.

| Design change | Observation behind it |
|---|---|
| Bind the document through execution | Forced tab switches misdirected 6 of 6 Saves. Separate windows sent 6 of 6 to the intended file in the same app. |
| Try authorized navigation before requesting pixels | The chart exposed 10 of 10 truthful values. Ten mislabeled values fooled the same reader. |
| Require one coherent frame for a spatial conclusion | Combining strips from changing frames reversed the answer in 8 of 8 trials. |
| Control the effects of the real action | A scoped dictionary snapshot recovered four tasks. Four others still failed when storage was blocked. |
| Keep uncertain operations reserved | Effect reservations prevented doubles in 500 controlled browser trials. A delayed change could remain invisible after restart. |

This is a design pack with working test rigs. Read chapter 12 first for the measured changes. Check the stored records with `python3 -B tools/lab_report.py`. The `lab/` folders contain the runners and observations. The six public calls and all Protocol 3 wire examples stay compatible. See [D33–D37](10-decisions.md) and [T57–T66](08-build.md) for the new requirements.

## What changed in Edition 7

A dropped syllable can turn “do not send” into “do send.” An old frame can still show an overlay after the capture settings change. A key may have gone down just as the operator took over. Each case needs a different recovery action. This edition puts the checks at the point where the device can still prevent harm.

| When this happens | Start here |
|---|---|
| Audio drops or an outside worker adds an unexpected tool | [Speech withdrawal and harness boundaries](01-architecture.md) |
| A gesture stops halfway through or a frame arrives late | [Indexed gesture evidence](02-contract.md) and [frame freshness](03-perception.md) |
| A native driver must identify focus, protect an overlay or release a key | [Platform checks](06-platforms.md) and [takeover rules](05-safety.md) |
| A planner needs a shorter context or a correction arrives mid-generation | [Long sessions](04-models.md) |
| You want the evidence behind these changes | [SkydiveLight source review](09-projects.md), [decisions D26–D32](10-decisions.md) and [tests T45–T56](08-build.md) |

**Compatibility.** The six-call Protocol 3 core stays unchanged. The [local driver schema](examples/DriverDetail.schema.json) records partial delivery without extending public messages. No additional permission, GPU, always-on screen feed or native shell access is required.

## First contact with a new application

The first time the device sees a chart editor, it can often scroll a list or change a private setting using ordinary controls. It can also spot a possible send without knowing enough to deliver it. The device must distinguish missing evidence from missing consent before interrupting the user.

| Question | Start here |
|---|---|
| When will the device act, investigate, ask or hand over? | [First-contact rules and decision examples](05-safety.md) |
| Can a new app work without a maintained integration? | [The cold-start benchmark](tests/Cold-start.md) compares cold, learned and qualified operation. |
| Which details survive retries and handoffs? | [The device contract](02-contract.md) binds the object, destination and payload and exposes authorized, reserved and consumed counts. |
| How many calls does a normal step take? | [Example replies](examples/Replies.json) show a receipt and fresh view in one `act` result. |
| Which reliability checks must real drivers pass? | [The 1,000-run exit test](tests/Reliability.md) and [66 acceptance cases](08-build.md). [Reported background results](07-evidence.md) explain why placement matters. |

**Defaults.** Standard operation accepts conventional low-risk behavior in an authorized ordinary application. Strict perception keeps screen capture off. These settings are independent. Choose Strict operation for stronger evidence or verified Isolated operation for disposable exploration.

**For clients older than Edition 6.** Protocol 3 requires updated clients. An older client cannot safely infer the new binding, decision or view fields. Preserve existing grants and outstanding effects during migration. Never silently relax an earlier Strict policy.

## What to build

One service on the target device exposes six core calls. An existing agent can use it directly. A voice client can delegate a whole task. A local model can resolve a private control while a hosted model plans from filtered facts. No model is required to press a known control and check its state.

**The central rule.** Find the target, perform the action and prove the result separately. An accessible control can change a chart setting. The exported artifact might be the only place to check whether the legend is clipped. Permission to look at that artifact grants no permission to transmit it.

| Chapter | Decision it supports |
|---|---|
| [01 · Architecture](01-architecture.md) | Where to put the controller, model broker, voice adapter and device service |
| [02 · Device contract](02-contract.md) | Six operations, typed requests and replies, effect limits, recovery and handoff |
| [03 · Perception](03-perception.md) | When AX, UIA, browser structure, a typed command, OCR or timed frames are sufficient |
| [04 · Models](04-models.md) | How to pair an API planner with a small local helper and qualify both with the actual client |
| [05 · Safety](05-safety.md) | Which effects are allowed, when people approve, and how to protect credentials and derived data |
| [06 · Platforms](06-platforms.md) | Driver behavior on macOS, Windows, Linux, browser, mobile and remote systems |
| [07 · Evidence](07-evidence.md) | Matched experiments, coverage limits, nine browser fixtures and measurement methods |
| [08 · Build and test](08-build.md) | Eight stages, a first cross-platform journey and 66 acceptance cases |
| [09 · Project ledger](09-projects.md) | What to adopt from 26 public projects, exact revision links, reported licenses and cautions |
| [10 · Decisions](10-decisions.md) | How competing recommendations were settled and which choices need deployment evidence |
| [11 · Source index](11-sources.md) | The inherited reference list, separate from checked studies |
| [12 · Experiment results](12-experiments.md) | Controlled interventions, failed alternatives, raw observations, reproduction and open challenges |

## What is established

The primary review covers 46 papers. The broader inherited index contains 366 URLs, including alternate versions and non-paper references. Nine controlled browser fixtures illustrate the boundary between structure and pixels. Seven requested no screenshots. Two requested three clips in total. This deliberately chosen mix cannot estimate real-world coverage.

**Status.** This is a proposed specification with executable examples. The production device runtime, all-model compatibility, production AX/UIA completion rates, device latency and end-to-end recovery require implementation and testing. Start with the journey in chapter 08. Keep capture off for its first pass.

## Bindings and reproduction

The [core schema](examples/Core.schema.json) and matching [requests](examples/Requests.json) and [replies](examples/Replies.json) illustrate the six-call profile. [Uncertain delivery](examples/Uncertain.json) shows the alternative outcome when a reply cannot be established. These fixtures are independent examples. The optional `inspect` exchange in chapter 03 bridges the receipt and final check. A later status can carry an earlier receipt with a newer goal.

[Device records](examples/DeviceRecords.json) illustrate four separate local definitions. The [decision examples](examples/Decisions.json) show non-dispatch outcomes. Run `python3 -B -m unittest discover -s tests -v` for offline policy, protocol and scorer tests. A successful first-contact action appears in [ColdAction.json](examples/ColdAction.json). [Recovery.json](examples/Recovery.json) shows partial results and current balances after a lost reply. The [benchmark guide](tests/Benchmarks.md) explains how to score an independently graded workload and reproduce the synthetic example.

The Markdown chapters are the editorial source. From the extracted folder run `python3 -B tools/render.py` to regenerate the standalone reader, JSON Schema and examples. Use Python 3.10 or newer with PyYAML, jsonschema 4.18 or newer and Pandoc 3 on the path. Leave assertions enabled. The build parses the chapter examples, checks cross-message dependencies and exercises invalid messages. Styles and interactive controls live in `tools/`. Open the HTML directly, without installing anything, to read the delivered edition.

The additional scoring tools use only the Python standard library. To reproduce the synthetic cold-start comparison, run `python3 -B tests/cold_start.py tests/cold-start-fixture.json`. To print the reliability schedule, run `python3 -B tests/reliability.py --schedule`. Neither command controls an application.

The separate [browser probe](evidence/Probe.py) is optional. See chapter 08 for its dependencies, observed results and limits.
