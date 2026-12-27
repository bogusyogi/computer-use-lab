# How far can accessibility take computer use?

**Evidence review · 26 December 2026**

The literature review below predates the [Edition 8 experiments](12-experiments.md). The new trials directly test five mechanisms on Linux and Chromium. They add no estimate of the percentage of real work possible on macOS AX or Windows UIA. Earlier study and project counts retain their original scope.

## Decision

**Start a session with screen capture off.** On a Mac, ask Accessibility (AX) for the named control and its state. On Windows, query UI Automation (UIA) for the relevant properties and control patterns. If the request is “turn off email summaries,” a named, readable, operable switch is sufficient. If it is “confirm that this label is legible on the dark background,” the same switch can change the setting but cannot establish the rendered result.

The deciding question is **whether two possible states require different decisions while looking identical through every allowed nonvisual source**. If so, more reasoning over the same tree cannot resolve the question. Find another source of evidence. Sometimes that is a local crop. Sometimes it is a document property, the user's reference photo or a question only the user can answer.

**There is no defensible universal percentage for AX/UIA-only completion.** The best direct Mac coverage study below measures metadata. The Windows results mostly measure detection strategies, often with images still available. One small Mac trial measured task success. Large desktop studies allow other tools. These are different denominators.

### Where I would expect the boundary

| Workload | First attempt | What would justify vision? |
|---|---|---|
| System settings, standard dialogs, native menus, checkboxes | AX/UIA role, group, value, state, action and fresh readback. | An unlabeled custom control remains unidentifiable after scoped recovery, or the goal requires appearance. |
| Email, files, forms, tables, lists | Use relationships and search. Realize offscreen items. Verify the draft, file or selected object. | An identifying mark exists only as a thumbnail, image or drawn badge. |
| Browser, Electron and web views | Reach the right document, inspect its accessibility tree, then use permitted DOM, SVG or layout evidence. | Canvas pixels, image content, rendered overlap, or an inaccessible embedded surface still determine the answer. |
| Office apps, charts and rich editors | Inspect cells, document hierarchy, properties, declared formatting or authorized export. | Proving a legend is not clipped, checking actual color or comparing displayed previews. |
| Design, CAD, games, map tiles, image editing | Aim at semantic toolbars and inspect selection, layer names and object coordinates. | Choosing a visual feature inside the work area, tracing a contour or judging placement from the rendered scene. |
| Remote desktops and streamed apps | Use a permitted bridge inside the remote environment if available. | If the only exposed content is a frame stream, visual evidence is the input for unscripted work inside it. |
| Protected windows, wrong account, unresolved send, ambiguous user intent | Stop, reauthenticate, reconcile or clarify. | **None by default.** Extra pixels confer neither authorization nor certainty about hidden state. |

These are engineering expectations. They are not measured completion rates by app category.

## The closest evidence to the question

### macOS has useful partial coverage

[Screen2AX, section 2.3 and Table 1](https://arxiv.org/pdf/2507.16704#page=3) visually audited native accessibility boxes and grouping. “Absent” includes windows that expose little beyond the three window controls. The authors excluded the quality of text descriptions from this assessment.

| Sample | Full metadata | Partial | Absent or window controls only |
|---|---:|---:|---:|
| Top 99 popular free apps | 36.4% | 45.9% | 17.7% |
| Random sample of 452 apps from the App Store and Brew Cask | 29.4% | 37.8% | 32.7% |

The practical opportunity is in the partial group. An app may expose its File menu and Save dialog while omitting most of its drawing surface. A file export may be entirely accessible in the same app where retouching a photograph needs pixels. The reverse also matters. A geometrically complete tree can contain several unnamed buttons. **Adding full and partial gives an estimate of some metadata, never a task completion rate.**

A small [axdom project comparison](https://github.com/HarshavardhanNetha/axdom/blob/532d6baf0d007fd9d406999869b5e9d2f1d87602/README.md#L39-L79) is closer to an end-to-end test. On ten selected macOSWorld tasks with three trials each, the same Sonnet harness completed **26/30 with AX and keyboard versus 27/30 with screenshots**. The AX route averaged 6.6 steps versus 10.2, but median input tokens were 30.7k versus 28.4k. Keep the denominator at 30. The author reports a grader issue on one task and fixed an input bug after the initial runs. This is a maintainer experiment on a narrow task list, with repeated trials and post-test changes. It shows feasibility on those tasks. Generalizing from that sample would be unsafe. The [macOSWorld paper](https://arxiv.org/pdf/2506.04135) describes the benchmark itself.

### Windows exposes different capabilities in different providers

I counted the task IDs in the [UIA-enabled manifest](https://github.com/nice-mee/WindowsAgentArena/blob/f6bb90a9e0921f02c2e0ac44aab8a626a7d1a3b9/src/win-arena-container/client/evaluation_examples_windows/test_full.json) and [all-task manifest](https://github.com/nice-mee/WindowsAgentArena/blob/f6bb90a9e0921f02c2e0ac44aab8a626a7d1a3b9/src/win-arena-container/client/evaluation_examples_windows/test_all.json) used by the Windows Agent Arena setup linked from [Microsoft UFO's guide](https://github.com/microsoft/UFO/blob/eae3c0a8d168c47cb10df0652e293e092eda1078/documents/docs/ufo2/evaluation/benchmark/windows_agent_arena.md#L124-L134). The guide defines the first list as cases where UIA is available.

- **90 of 154** unique IDs were included. Every included ID appeared in the larger list.
- All 64 excluded IDs were in three entire groups, LibreOffice Calc (24), LibreOffice Writer (19) and VLC (21). Explorer (19), VS Code (24) and Chrome (17) were fully included.
- This is **one fork's selection rule**. It says nothing about a newer application version, whether individual controls work, whether another nonvisual bridge is available or whether any task actually succeeded. Reporting 58.4% as Windows coverage would be wrong.

[UFO², section 6.3 Table 3](https://arxiv.org/pdf/2504.14603#page=17) compared control detectors on Windows Agent Arena. With GPT-4o the success rates were UIA 23.4%, OmniParser-v2 26.6%, hybrid 26.6%. With o1 they were 25.3%, 20.8%, 27.9%. The hybrid recovered 9.9% of the paper's UIA failure cases on this suite for each model. This comparison changes how controls are found. It does not demonstrate that the UIA arm operated without screenshots.

[Windows Agent Arena, Table 4](https://arxiv.org/pdf/2409.08264#page=8) shows the converse. Adding UIA to OmniParser changed GPT-4V-1106 from 12.5% to 19.5% and GPT-4o from 9.4% to 8.6%. [Navi's implementation](https://github.com/microsoft/WindowsAgentArena/blob/eb220c4dcf64babefc1bfc287edda91ab04132ed/src/win-arena-container/client/mm_agents/navi/agent.py#L187-L202) can turn accessibility data into regions for a visual prompt. [WindowsWorld, Table 2](https://arxiv.org/pdf/2604.27776#page=7) also compares screenshots with screenshots plus a tree. For Gemini 3 Flash Preview, final average rose from 17.13% to 20.44%, while the hybrid intermediate checkpoint score was 50.32%. Finding controls and finishing workflows are different capabilities.

### Desktop ablations favor separate channels

[Microsoft Hybrid Computer Use, Tables 2, 8 and 10](https://arxiv.org/pdf/2610.41432#page=8) ran three trials on the same 361 OSWorld 1.0 Linux tasks with GPT-5.4. Code and CLI access remained in every condition. Scores include partial credit.

| Exposed HCU channels | Mean score ± run SD | Mean model steps |
|---|---:|---:|
| Programmatic, AX and GUI | 65.59 ± 0.61 | 28.60 |
| Programmatic and AX, dedicated GUI channel removed | 66.08 ± 1.66 | 32.16 |
| Programmatic and GUI, AX channel removed | 62.79 ± 0.65 | 33.28 |

Removing GUI changed the score in opposite directions across trials and increased steps by 12.45%. Removing AX lowered the score in all three. The ablations measure which tools were offered. They do not establish a system-wide ban on pixels. The paper also describes an AX observation capable of returning screenshots. Its “AX” on Linux is a semantic tool abstraction, distinct from Apple's native API.

The most useful result is [Appendix D.1](https://arxiv.org/pdf/2610.41432#page=22). Of **189 GPT-5.4 tasks that invoked GUI**, 77 used that channel exclusively for screenshots. On 59 of those 189 tasks the model acted through AX while using GUI only to look. A GIMP trace shows AX entering a value, a screenshot verifying the value omitted from the tree, and AX activating OK. This is evidence for independent observation, action and verification routes. These choices show how the model behaved. They do not establish necessity.

[StateAct](https://arxiv.org/pdf/2607.22798) illustrates the value of a rarely used visual path. The GUI subagent appeared on 28 of 108 OSWorld 2.0 tasks. The main agent could operate on program state. Its shell-only comparison also removed other subagents and the final verification gate, so the difference cannot be attributed to vision. Do not describe the other 80 tasks as AX-only.

**A better test of the small-helper idea** appears in [StateAct Table 6](https://arxiv.org/pdf/2607.22798#page=11). With the same Opus 4.8 main agent, substituting a 31B visual specialist for the stronger GUI subagent changed mean partial score from 50.6 to 51.2 on Windows Agent Arena, 81.9 to 84.1 on AndroidWorld and 61.6 to 43.2 on OSWorld 2.0. Qualify the helper separately for each task family. This does not establish that a 31B model fits any particular device or that a much smaller model will behave similarly.

## What matched comparisons actually say

The entries below compare conditions within individual papers. They span different years, budgets, agents and workloads. Read across a row. Comparing percentages down the table would conflate different tasks, scoring rules and levels of tool access.

| Study and model | Structured condition | Visual condition | What changed |
|---|---|---|---|
| [OSWorld, Table 5](https://arxiv.org/pdf/2404.07972#page=10), GPT-4o | Tree 11.36% | Screenshot 5.03%, both 11.21% | Ubuntu desktop, 369-task suite. The tree informs mouse and keyboard actions. It does not supply a native invoke API. |
| Same study, Gemini Pro 1.5 | Tree 4.81% | Screenshot 5.40%, both 5.10% | Even the ordering can reverse with a different model. |
| [A11y-Compressor, Table 1](https://arxiv.org/pdf/2605.00551), Qwen3-VL-32B | Linearized 15.6%, compact 20.7% | Screenshot 7.0% | 358 runnable OSWorld tasks, success in either of two trials within 15 steps. Layout and modal heuristics matter. Avoid comparing with one-shot rates. |
| [WorkArena, Table 2](https://arxiv.org/pdf/2403.07718#page=7), GPT-4o | 42.7 ± 1.5% | 41.8 ± 1.7% | 33 task types. The authors add a marked screenshot to a browser AX configuration. Values show standard error. |
| Same experiment on [WebArena](https://arxiv.org/pdf/2307.13854) | 23.5 ± 0.7% | 24.0 ± 0.6% | 812 tasks. Both conditions receive browser AX. The small observed gap does not establish equivalence. |
| Same experiment on MiniWoB | 66.1 ± 1.0% | 67.7 ± 1.0% | 125 tasks. Both receive AX and HTML and can use element IDs. |
| [AndroidWorld, Table 3](https://arxiv.org/pdf/2405.14573#page=8), M3A with GPT-4 Turbo | Tree 30.6% | Marked screen plus tree 25.4% | 116 parameterized tasks across 20 Android apps. With Gemini 1.5 Pro, the same comparison went from 19.4% to 22.8%. |
| [VisualWebArena, Table 3](https://arxiv.org/pdf/2401.13649), GPT-4 | Tree 7.25% | Tree plus BLIP-2 captions 12.75% | 910 visually grounded tasks. The planner receives text in both cases. Captions consume images upstream. |

**Aggregate averages hide where vision helps.** In WorkArena the dashboard group went from 62.5% to 72.5% and service catalog from 77.8% to 65.6%. List filters stayed at zero in both. The groups are small. This suggests testing by task family and treating a failed workflow as a diagnostic problem before requesting a screenshot.

**Three common traps when reading a leaderboard**

1. [ComponentBench, section 2.4 and results](https://arxiv.org/pdf/2608.18307) reports GPT-5 mini at 83.1% in “AX-tree” and 48.9% in “Pixel.” **Both get screenshots.** The first adds a tree and element IDs. The second must aim by coordinates. This is evidence for semantic targeting, with no isolated estimate of the benefit of removing images.
2. [iOSWorld, section 3 and Table 3](https://arxiv.org/pdf/2606.09764) compares vision-only with privileged vision plus XML across 133 tasks. Opus 4.6 rose from 26.3% to 51.9%. GPT-5.4 Mini fell from 26.3% to 15.8%. The privileged setting can also add identifier-based taps and app launches. Neither arm is a screenshot-free production iOS service.
3. [BrowserGym](https://arxiv.org/pdf/2412.05467) can [collect a screenshot along with its DOM and AX observations](https://github.com/ServiceNow/BrowserGym/blob/main/browsergym/core/src/browsergym/core/env.py#L640-L690). [AndroidWorld's text agent](https://github.com/google-research/android_world/blob/main/android_world/agents/t3a.py#L316-L340) copies pixels for visualization. A text-only prompt can sit downstream of a screen recorder. Audit the device capture path independently of inference requests.

## Where an image supplies otherwise missing information

### Sometimes the missing image belongs to the user

I parsed the public VisualWebArena task definitions for [Classifieds](https://github.com/web-arena-x/visualwebarena/blob/89f5af29305c3d1e9f97ce4421462060a70c9a03/config_files/vwa/test_classifieds.raw.json), [Shopping](https://github.com/web-arena-x/visualwebarena/blob/89f5af29305c3d1e9f97ce4421462060a70c9a03/config_files/vwa/test_shopping.raw.json) and [Reddit](https://github.com/web-arena-x/visualwebarena/blob/89f5af29305c3d1e9f97ce4421462060a70c9a03/config_files/vwa/test_reddit.raw.json) at one fixed revision. Of 910 records, 321 contained a nonempty image input (68, 169 and 84 respectively). That is 35.3% with a reference image. It says nothing about screenshot frequency.

For image-bearing tasks graded solely by URL match, I grouped records within each site by exact starting URL, instruction and storage state. I retained groups with distinct expected URLs and verified that the associated image entries differed. The result was **14 groups covering 33 tasks** (4 groups and 10 tasks, 1 and 3, 9 and 20). [Reddit tasks 0 and 1](https://github.com/web-arena-x/visualwebarena/blob/89f5af29305c3d1e9f97ce4421462060a70c9a03/config_files/vwa/test_reddit.raw.json#L1-L59) both ask to find “this post” with the same starting context. Their expected posts differ.

No agent can decide correctly from that shared text and starting page alone. Prefer a permitted comparison of the reference and the original post assets, or ask for a distinguishing description. A screenshot of the starting page cannot supply an omitted user input. The audit compares configuration fields, without judging the contents of the images or rerunning the sites.

### Nine reproducible browser checks

I exercised Chromium 156.0.8078.79 using an isolated offline context, browser accessibility via CDP, input through Playwright and local Tesseract. These are purpose-built fixtures that test mechanisms. They are unsuitable for estimating how frequently each condition occurs in the wild. [Reproduction script](evidence/Probe.py) and [observed output](evidence/Probe-results.json) are included with the files.

| Check | Observation | Minimum evidence exercised |
|---|---|---|
| Native HTML checkbox | Tab exposed focus, Space changed the AX checked state from false to true. | AX plus keyboard. No screenshot. |
| Two Apply buttons | Parent groups distinguished Email and SMS. | AX hierarchy. No screenshot. |
| SVG signal | AX projection stayed identical when the declared fill changed from red to blue. SVG revealed the change. | DOM attribute. No screenshot. This verifies the declared fill only. |
| Covered transparent button | AX exposed Continue and Playwright reported it visible. A hit test returned the overlying DIV. No click was sent. | Browser hit testing. No screenshot. |
| Bitmap status light | Serialized DOM and AX projection stayed equal. Two 120 × 60 clips sampled [255, 0, 0] and [0, 0, 255]. | Rendered pixels. A local color read sufficed. |
| Bitmap reference number | Text was missing from both tree and markup. OCR on a 360 × 96 clip returned 482651. AX confirmed the typed value. | Local OCR for one fact, keyboard for delivery and AX for verification. |
| Recycled list item | Only invoice 370 appeared initially. After Next record, 371 replaced 370 in the same row. | A fresh AX read after an authorized change. No screenshot. |
| A second Send button | The count stayed at one after a clock change and became two when the button was cloned. The original element stayed connected. | AX counts plus DOM identity check. No screenshot. |
| Selection after deletion | With distinct IDs alone the test client deleted A and B, leaving C. Binding A and limiting the effect to one preserved B and C. | Browser AX supplied the active note, Playwright pressed the button and a DOM read checked the survivors. No screenshot. |

There were three requests for clipped screenshots across the nine checks. Counts in the JSON are per check. No full-frame request or model call was made. A driver's internal compositing, capture or intermediate buffers were not instrumented. The AX projection retained nonignored roles, names, descriptions, values, state and child counts, excluding object identities and geometry. The fixture generator had access to the answer. The checks compare exposed evidence directly and make no claims about an autonomous model solving the tasks.

**What the last three checks establish.** A complete tree of materialized controls can omit a real record. A live handle can cease to be unique. Two different requests can exceed one intended effect. The note fixture uses unique labels as test identities. Production identity must survive renames and duplicate labels. The comparison exercises a small sequential guard in a disposable browser page. It does not test crash recovery, concurrent reservations, real handoff or a native provider.

### A practical escalation rule

| Missing fact | Cheapest adequate next step | Escalation limit |
|---|---|---|
| Which of several identical controls? | Expand parent and sibling context, selected row, window, account, tab, label relations and focus. | If only user preference would resolve it, ask. |
| Is the item just offscreen? | Query search, grid, range or virtualized item APIs. Scroll once if allowed, then reacquire. | A crop of the wrong viewport adds little. |
| Is the displayed button actually clickable? | Read enabled state, hit-test, foreground surface, occlusion and dialog ownership. | A plausible image is insufficient evidence that input will reach it. |
| What is the number in a raster receipt? | Prefer an authorized text layer, then source-image OCR, then cropped screen OCR. | Validate format and ask about critical ambiguous digits. |
| Which icon looks like the reference? | Use alternate descriptions, tooltips and shortcut metadata. If still missing, compare a bounded image and local candidates. | Use a vision-language model only for unresolved meaning. |
| Did the chart render correctly? | Verify object properties first. Inspect the rendered chart or exported artifact if the request concerns clipping, color or legibility. | A UI setting confirms the configuration only. |
| Does the animation stutter or does a moving target stay aligned? | Prefer relevant timing telemetry when sufficient. Otherwise use timestamped local frames at an appropriate sampling rate. | Video is justified by a temporal predicate. A spinner or a long task alone does not justify streaming. |

Do not turn this into a mandatory sequence. Once a driver knows it has only a streamed framebuffer, a new round of empty tree reads wastes time. If a control is richly described, a local model call can be wasteful too.

## Commercial tools and research directions

[OpenAI's computer-use interface](https://developers.openai.com/api/docs/guides/tools-computer-use), [Anthropic's computer-use tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool) and [Google's Gemini reference implementation](https://github.com/google-gemini/computer-use-preview/blob/main/agent.py#L500-L515) all describe or implement screenshot-capable loops. These are provider contracts. A provider expecting a fresh screenshot cannot be assumed to work with an AX serialization in an image field. Expose typed generic tools to a compatible planner when image capture is disallowed. Microsoft's hybrid work and Apple's AX and [Ferret-UI research](https://arxiv.org/pdf/2404.05719) give complementary evidence on structure and vision. This review makes no claims about unreleased product internals.

| Research | Design consequence |
|---|---|
| [LUMOS](https://arxiv.org/pdf/2606.30697), [MCP accessibility standardization](https://arxiv.org/pdf/2608.24898), [FocusAgent](https://arxiv.org/pdf/2510.03204) and [signal-driven observation](https://arxiv.org/pdf/2606.06708) | Normalize roles, names, state and actions. Supply a small view centered on the current goal. Retain an expansion path and preserve modals, focus and destructive context even if a ranker omits them. Treat proposed architectures as design evidence. |
| [Agent S2](https://arxiv.org/pdf/2504.00906) and [OmniParser](https://arxiv.org/pdf/2408.00203) | Route difficult grounding to a specialist. Keep inferred regions and labels distinct from genuine app handles. Overlap alone does not prove that an icon is the control underneath. |
| [SeeClick](https://arxiv.org/pdf/2401.10935), [UI-TARS](https://arxiv.org/pdf/2501.12326), [ScreenSpot-Pro](https://arxiv.org/pdf/2504.07981) | Visual grounding is valuable on pixel-only surfaces. Small icons in dense high-resolution apps warrant region selection and a precise second look. A successful point prediction proves neither execution nor the final effect. |
| [ShowUI](https://arxiv.org/pdf/2411.17465) and [BlinkAgent](https://arxiv.org/pdf/2612.26032) | Visual prefill and decoding consume real resources on device. Measure warm and cold latency separately. Use local signal checks before invoking a model and benchmark the actual hardware before promising responsiveness. |
| [Do GUI Agents Believe Their Eyes?](https://arxiv.org/pdf/2607.04334), [ScreenSearch](https://arxiv.org/pdf/2605.16024), [SafeGround](https://arxiv.org/pdf/2602.02419) | Models can follow stale text even when they can see the right answer. Identical screenshots can hide different workflow state. Resolve conflicts explicitly, calibrate abstention and verify consequential work independently. |
| [Accessibility debt in Android corpora](https://arxiv.org/pdf/2611.16107), [A11y-CUA](https://arxiv.org/pdf/2602.09310) and [blind-user field study](https://arxiv.org/pdf/2609.00524) | A structured node can lack a useful name. Preserve keyboard and screen-reader workflows, announce the active target and report partial progress. Do not treat pointing accuracy as a measure of accessibility. |
| [DuplexCUA-Bench](https://arxiv.org/pdf/2612.32416) and [OS-Harm](https://arxiv.org/pdf/2506.14866) | Test corrections, stop, side conversations and hostile instructions separately from task completion. Treat labels, OCR and page content as untrusted observations. |

## Background control on three operating systems

The earlier consolidation attributed these counts to Cua's own driver benchmark. Each number is a full pass on a background task. Partial success is excluded from the numerator.

| Platform | Reported full passes | Tasks |
|---|---:|---:|
| macOS | 23 | 40 |
| Windows | 11 | 40 |
| Linux | 5 | 40 |

**Evidence status.** Restored from the Duet consolidation, chapter 08, “Background control still has gaps,” also summarized in its chapter 06 platform notes. This is one attributed claim repeated in two places. The underlying run logs, tested revisions, task equivalence, failure taxonomy and independent reproduction were unavailable for this check. The pinned project review in chapter 09 concerns a driver contract and does not substantiate these figures. Do not project them onto a current release or pool the three denominators.

These results motivate a fallback plan. They cannot estimate AX/UIA-only coverage, screen-capture needs or foreground success. For each supported OS, measure the same tasks against live desktop interference, target state and delivery certainty. Report full passes, partial work, outright refusals, unknown delivery and any foreground effects separately.

## How to get a defensible coverage number

No benchmark above gives a workload-independent ceiling. The following is the experiment I would run before publishing a percentage.

1. **Select before testing.** Sample tasks and frequency weights from the intended workload. Include app and OS versions, standard and custom UI, display scaling, permission states, browser and remote contexts. Separate ordinary knowledge work, visually specified content and motion-dependent work. Include inaccessible applications instead of quietly dropping them.
2. **Audit feasibility first.** For every checkpoint, have a reviewer find the minimum permitted evidence for target, action and proof. Include semantic recovery, a documented shortcut and the possibility of no safe route. Keep unresolved cases separate from confirmed visual requirements.
3. **Run controlled variants.** Use the same task, account state, model, budget, prompts, randomization scheme and independent grader. Reset state between runs. Start with native AX/UIA plus keyboard only, then allow browser structure, then typed app or file interfaces, then local crops, then optional remote imagery. Separately run screenshot-first. Compare only compatible arms. For a causal test, keep available actions fixed while varying the evidence supplied.
4. **Record actual image use.** Count captures at source, pixels read locally, source images processed, OCR and model calls, images crossing the boundary and derived text leaving the device. Record auxiliary logging, automatic thumbnails and upstream origins where knowable. Keep grading access separate from agent access.
5. **Check necessity.** After a semantic failure, replay from the same checkpoint with the minimum missing visual evidence. A successful rescue shows utility. Require a concrete distinguishing pair or independent inspection of the allowed interfaces before labeling the gap necessary. Run the reverse comparison to find regressions from adding vision.
6. **Publish counts and uncertainty.** Give numerators, denominators, paired wins and losses, app breakdowns and a task-clustered uncertainty interval. Keep repeated trials of one task together. Report latency, energy, failure cost, wrong-target actions and false success as well as verified completion.

| Metric | Numerator over denominator |
|---|---|
| Strict native completion | Native tasks independently verified using native accessibility with permitted keyboard/input and no agent-acquired pixels, divided by all sampled native tasks. |
| Expanded nonvisual completion | Verified tasks using structure including browser or typed integrations, divided by all sampled tasks. Compare incremental gains on the same task set, and show native-only results separately. |
| Visual rescue | Matched tasks that fail the nonvisual arm and pass with visual evidence, divided by matched nonvisual failures. Report regressions separately. |
| Visual necessity bounds | On the same fixed cohort of feasible, authorized tasks, count each task once. Count tasks with at least one unavoidable visual fact across all permitted paths for the lower bound. Add unresolved tasks for a conservative upper bound. Track impossible, denied and feasibility-unknown work separately and include it in the overall completion denominator. |
| Zero capture and zero image transmission | Report each independently for all attempts and verified successes. Mark unobserved collection paths unknown. |

A hypothetical audit of 100 authorized, feasible tasks with 70 demonstrated nonvisual routes, 12 confirmed visual gaps and 18 unresolved cases would bound visual necessity at 12–30% for that sample under those permissions. These figures are illustrative. A system could still complete far fewer than 70 tasks through the tree because of planning, execution or verification failures.

## How the evidence changes implementation choices

The examples below distinguish measured outcomes from the recommendations drawn from them. All percentages refer to the named experiments. Several are recent preprints.

**A harness can change the ranking.** [Harness Tax for GUI Agents, Figure 5](https://arxiv.org/pdf/2611.36377) evaluated 55 selected OSWorld tasks across 126 configurations. Averaged over 18 matched settings with one screenshot, switching from a unified schema to primitive tools raised Kimi K3's score by 38.52 points and lowered Qwen3.8 Flash Next's by 34.48. This supports presenting two bindings for the same semantics. It says little about native tree coverage.

**Instructions also affect tool reliability.** In the earlier [Hybrid Computer Use study, Table 11](https://arxiv.org/pdf/2610.41432#page=20), the comparison without versus with its skill recorded 2,686 errors in 14,160 AX/GUI calls versus 638 in 10,783. Schema rejections fell sharply while execution or assertion errors rose. These are call counts with different usage patterns. Ship versioned usage guidance and measure execution separately from formatting.

**A small model can trade some success for cost.** [Step-level Optimization, Table 1](https://arxiv.org/pdf/2604.27151#page=6) reports 43.3% OSWorld success for EvoCUA-8B, 60.1% for Kimi K2.5 and 58.2% for the pair. The pair's reported cost was $0.051 per task versus $0.132 for Kimi alone. The authors used reference prices for open models and measured latency on two H100 GPUs. Measure the intended device before relying on a small on-device planner.

**Grounding needs a refusal test.** [ClickWise, Table 2](https://arxiv.org/pdf/2612.11116#page=6) reports a mean 90.6% click accuracy on actionable targets for GUI-specialized models. In the same vanilla setting they refused just 0.3% of blocked cases and 0.1% of disabled cases. These are unweighted group means. Validate modal ownership, enabled state and hit targets outside the model.

**A closer look needs calibration.** [ZoomClick, Tables 4–5](https://arxiv.org/pdf/2512.05941) compares global and local grounding and multiple zoom depths. The best depth varied. In [ScreenSpot-Pro, Table 5](https://arxiv.org/pdf/2504.07981), the best tested ReGround crop was 1024 square for OS-Atlas-7B and 768 square for UGround-7B. A second view can help a difficult target. Agreement alone cannot confer permission.

**Separate planning from dispatch.** The previously reviewed [UFO², section 3.7](https://arxiv.org/pdf/2504.14603) describes speculative multi-action planning with online checks and a separate Windows desktop for isolation. These are implementation precedents. The proposed runtime validates each action independently, including actions within an isolated session.

**Motion needs its own evidence policy.** [Agent-Computer Observation Interfaces](https://arxiv.org/pdf/2606.29472) separates keyframes, narration and audio in dynamic browser tasks. Adding raw frames hurt one tested model. [NightWatch, Table 1](https://arxiv.org/pdf/2611.28947) reports that the share of stale executed steps fell from 17.4% to 8.3% for its large agent on 100 OSWorld-Verified tasks, with screenshot-only input. Test a local decision about when to observe. Neither paper estimates what a native AX event subscription would achieve.

**Check the change, then the outcome.** [Evidence-First Reflection, section 5.2](https://arxiv.org/pdf/2608.24015) improved mean success across four backbones on both OSWorld-Verified and WindowsAgentArena using screenshot-only observations. Using the same separation on typed state changes is a design hypothesis. [VeriCUA, Table 1](https://arxiv.org/pdf/2610.40578) reports an OSWorld false-positive rate of 13.9% versus a visual judge's 27.9%, with VeriCUA deciding 78% of cases. Abstentions counted as failures. Report how often a verifier can decide alongside its error rate.

**Stop when sufficient evidence exists.** [Verification Loops in Agentic Workflows, section 4.2](https://arxiv.org/pdf/2612.35337) models how a mistaken rejection can expose a correct result to a damaging retry. Its assumptions include binary correctness and specified transition behavior. It provides a reason to test verifier placement, with no measured desktop retry rate. The proposed runtime still revalidates evidence when dependencies change.

**Give people a meaningful chance to intervene.** [Comparing Human Oversight Strategies](https://arxiv.org/pdf/2604.04918) studied 48 participants across 192 web sessions. Problematic actions reached execution in 58% of sessions with plan-based oversight and 85% with other strategies. Differences in conditional intervention were inconclusive. Constrain scope early and still guard the actual consequence. In the previously reviewed [DuplexCUA-Bench](https://arxiv.org/pdf/2612.32416), GPT-Realtime 2.1 and GPT-Live 1.1 scored 45.6% and 46.6% overall on human-recorded English web tasks, yet passed 26 and 4 of 30 stop tasks respectively. Stop needs a dedicated test and an independent local path.

**A concrete limit on finish checks.** [StateAct, section 6.1, Table 5](https://arxiv.org/pdf/2607.22798) shows 79 non-perfect OSWorld 2.0 tasks. Of the 76 that reached the finish gate, it passed 68. Path, file format and persistence checks can all pass while a value inside a file is wrong. Verify material content against an independent source. The denominator here is non-perfect tasks reaching the gate, not all completed tasks.

## Additional survey leads

The supplied consolidation covers more literature than the primary review. These eight additional leads preserve important comparisons as experiments to run. Their findings have not been independently checked here. The [source index](11-sources.md) keeps the full inherited URL list with attribution. Its count includes alternate versions and non-paper references.

| Lead | Matched comparison to run | Decision it informs |
|---|---|---|
| [HealthAdminBench](https://arxiv.org/pdf/2604.09937) | Structured portal tools, a shared image interface and provider-specific tools on the same cases | Separate representation effects from action capabilities |
| [CoAct-1](https://arxiv.org/html/2508.03923v3) | Programmatic access alone, UI alone and both | Which tasks benefit from a typed integration |
| [RankGround](https://arxiv.org/pdf/2609.18690) | One ranked region versus several alternatives on the same visual targets | What to disclose to a pointer |
| [HybridSpec](https://arxiv.org/pdf/2612.00870) | Local execution with milestone review versus large-model planning | Whether local-first earns deployment |
| [VLAA-GUI](https://arxiv.org/html/2604.21375) | Failure traces with and without a completion check | How much false completion remains |
| [Repeated-trial reliability](https://arxiv.org/pdf/2604.17849v1) | First, any and every attempt on shared seeds | Whether a demo is repeatable |
| [FastBench](https://arxiv.org/abs/2610.12427) | Fixed versus adaptive sampling with known transition times | Whether an event watcher misses critical changes |
| [Prismata](https://arxiv.org/pdf/2607.08147) | Origin propagation in text, OCR and summary pipelines | What protection survives a representation change |

## Scope and reliability

The primary review covers 46 public papers alongside platform contracts, research implementations and released benchmark data. Searches covered accessibility trees, UI Automation, native desktop agents, macOS benchmarks, visual grounding, screenshot-free operation and hybrid computer use. I prioritized primary tables with matched conditions, inspected what the agents actually receive and separately counted the linked Windows and web manifests. Chapter 09 retains the 25-project source map. The prior platform citations are grouped with the drivers in chapter 06.

Reported benchmark figures belong to the named studies. Some sources are preprints or maintainer reports. I did not replicate their model runs or independently audit production macOS, Windows, Android or iOS devices. Only the browser fixtures and manifest analyses are original empirical checks here. The source review is broad but cannot establish completeness across all proprietary software, published work or application versions.
