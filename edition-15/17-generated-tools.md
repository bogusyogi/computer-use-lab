# Generate a tool interface from a running app

We turned part of a real desktop application's command interface into a local tool server. We also learned three menu-to-command correspondences from state changes and tested one capability across two applications. **Discovery scales farther than safe execution.** The limiting factor was knowing the recipient and verifying the effect.

## What ran

| Boundary | Outcome | Evidence |
|---|---|---|
| Discover commands separately from controls | 102 exported actions in Mousepad and 1,163 in Inkscape. Both are GTK applications in different domains. | [Mousepad descriptors from Edition 9](lab/map/actions.json) and [new Inkscape inventory](lab/tools10/transfer.json) |
| Generate a callable interface | Four reviewed bindings produced seven tools. Python client and isolated native worker exchanged 24 request/reply pairs plus an initialization notification. | [Compiled contracts and transcript](lab/tools10/session.json) |
| Learn by observing interactions | A passive listener correlated 12 scripted menu actions with changes among 32 Boolean states. Three repeatable pairs emerged. | [Event trace](lab/tools10/observe.json) |
| Transfer an operation | A Save hypothesis from a text editor selected one candidate in a vector editor. Three successive writes produced two, four and eight rectangles. | [Native transfer runner](lab/tools10/transfer.py) |
| Survive an update | Selective matching retained six or seven of seven hints through eight injected descriptor cases. A hidden behavior change was undetectable. | [Change and correlation replay](lab/tools10/drift.json) |

The native paths use no language model or pixels. They run on Linux with a private display, temporary home, isolated message bus, one disposable file and a known application per session. The observer and transfer studies use separate launches. No user session or background learning daemon is required.

## 1 · Collect multiple sources

Begin with an authorized installed-app catalog. Once an instance is live, independently check registered commands, argument and state types, menus, accessibility interfaces, shortcuts, document operations and supported extensions. A missing interface is a normal outcome. Keep source, application instance, action group and scope attached to each candidate. Never treat an untrusted app string as executable code.

| Platform | Investigate first | Next question |
|---|---|---|
| macOS | App Intents, Shortcuts, published scripting dictionaries and supported Apple Events | Does the command take an explicit document reference? Is automation consent available for that destination? |
| Windows | Documented COM type information for enrolled apps, shell verbs and UIA patterns | Can the automation object bind a specific document and expose authoritative completion? |
| Linux | GIO desktop entries, D-Bus action groups, menu exports and AT-SPI | Is this an application action, a window action or a command on a specific object? |
| Browser | Approved extension APIs, structured document services, DOM and accessibility views | Which origin, frame, account and document own the operation? |

The Linux scan found a useful collision. Inkscape publishes `select-all` in both groups. The application version requires a string. The window version takes no parameter. Matching just the name discards essential information. Platform paths beyond the Linux experiments are design targets.

## 2 · Compile a small tool surface

The [compiler](lab/tools10/compiler10.py) enumerates live actions, counts collisions and checks a small reviewed list of names, groups and type signatures. It emits closed JSON Schemas, descriptions, source records, scope, preconditions and verification requirements. Its output is data. All calls go to fixed handlers. No generated source code runs.

| Source action | Generated operations | Evidence required |
|---|---|---|
| Word wrap | Read, set Boolean | Compare provider state before and after |
| Auto indent | Read, set Boolean | Compare provider state before and after |
| Line numbers | Read, set Boolean | Compare provider state before and after |
| Window Save | One save of the pre-staged scratch file | Check draft, original bytes, enabled state and final file |

The remaining 98 source actions receive no callable handler. The three preferences are intentionally limited to in-memory test settings. A confirmed provider value does not prove a rendering change. The experiment checks a single launch and an artificial target called `scratch`. It has no general file selector.

A client starts the worker, initializes the session and requests `tools/list`. For example, the following request sets word wrap to a desired state.

```json
{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"lab.application.preferences.view.word-wrap.set","arguments":{"target":"scratch","value":true}}}
```

The [live server](lab/tools10/native_server.py) read the current value first. Across three settings the client changed and restored six values. Three redundant sets required zero new inputs. The server rejected three numeric values passed as Boolean, an alternate target and an unadvertised Save All call. A real Save wrote the staged bytes. A fresh request ID for the same Save returned `spent`.

The [client](lab/tools10/client.py) and server implement a small MCP stdio exchange for initialization, tools and ping. This is a laboratory binding. It has no durable journal, general identity broker, independent third-party compatibility certification or crash-safe exactly-once guarantee. It does not implement the entire Protocol 3 runtime. The production adapter must compile proposals into the device service described in chapter 02. The host never gains direct native handles.

## 3 · Learn from interaction

The [observer](lab/tools10/observer.py) subscribes to application action-state changes. An independent scripted demonstrator invokes each of three known menu items four times through AT-SPI. It never tells the correlator which application action to expect. Compare pre/post Boolean snapshots with the signaled keys. Require one consistent changed key and alternating state over the four demonstrations.

| Demonstrated menu | Inferred provider key |
|---|---|
| Word Wrap | `preferences.view.word-wrap` |
| Auto Indent | `preferences.view.auto-indent` |
| Line Numbers | `preferences.view.show-line-numbers` |

This is a passive listener with an active scripted test driver. The three menus were selected in advance. Real-user learning, asynchronous event attribution, simultaneous edits and broad exploration remain open.

We then injected noise into the recorded observations using a separate intersection-only estimator. An intermittent second key fell out of the intersection. A second key present in every sample produced ambiguity. When the real signal was hidden and only a correlated substitute remained, all three guesses were wrong. An observed association enters the candidate queue. Confirm it with an independent test and an effect contract before promotion.


## 4 · Transfer a capability across applications

Our transferable concept was Save. The matching rule took Mousepad's `file.save`, split dotted or hyphenated names, removed the generic tokens file and document and required a window command with no argument. Among 161 Inkscape window commands, only `document-save` matched. The other 1,002 application commands were outside this search scope. Save As, Save Copy and Save Template were excluded.

**A candidate crosses the application boundary. Approval does not.** The rule was designed after inspecting an initial Inkscape inventory. It is a targeted feasibility test. We explicitly checked the expected binding before invoking it. The Mousepad compiler by itself publishes zero tools from the Inkscape snapshot.

In the isolated Inkscape process, the test selected all objects in the window and duplicated them using the application command. We parsed the file before duplication, again before Save and once more after invoking the proposed window command.

| Cycle | Initial rectangles | After duplicate, before Save | After Save |
|---|---:|---:|---:|
| 1 | 1 | 1 | 2 |
| 2 | 2 | 2 | 4 |
| 3 | 4 | 4 | 8 |

The independent parser observed the intended changes on disk. We did not infer success from the command reply. This verifies a narrow artifact property in one SVG. It does not prove rendering fidelity, crash durability or safe selection among multiple documents.

## 5 · Invalidate selectively

The [drift replay](lab/tools10/drift.py) mutates the Mousepad descriptor snapshot. It models metadata changes, without installing other builds. The comparison ignores ordering and momentary availability for remembered shapes. Execution separately rechecks current availability.

| Change | Reusable structural hints | Reusable grants |
|---|---:|---:|
| Reordered catalog or changed enabled flag | 7 each | 0 |
| Save parameter, state type, action group, removal or duplicate name in scope | 6 each | 0 |
| Same interface, hidden effect change | 7 | 0 |

For deployment, link every compiled recipe to a dependency list. Invalidate affected routes when a dependency changes. A shared provider change can invalidate all qualifications at once. A retained hint is eligible for revalidation only. Unchanged metadata cannot detect a different consequence behind the same command. See [the effect counterexample](15-frontiers.md).

## Reproduce

Inspect the saved results offline with Python 3.10 or newer and the specification test dependencies. From the extracted root run the following.

```sh
python3 -B -m unittest discover -s tests -p test_tools10.py -v
```

For new live results use a separate copy on an unprivileged disposable Linux host with the [native prerequisites](lab/native/README.md), xfwm4, xprop, system Python with PyGObject, Mousepad and Inkscape. Recorded package versions were Mousepad 0.6.3-1, Inkscape 1.4-6 and GLib 2.84.4-3~deb13u5. The scripts create their own Xorg and D-Bus sessions. The client writes session.json and the replay writes drift.json in the current directory. Use the directory shown.

```sh
cd lab/tools10
/usr/bin/python3 -B client.py
/usr/bin/python3 -B ../native/run.py --observe --output observe.json
/usr/bin/python3 -B ../native/run.py --transfer --output transfer.json
/usr/bin/python3 -B drift.py
```

For a client you control, the stdio command from that directory is `/usr/bin/python3 -B ../native/run.py --tools`. Close stdin after use. Every launch creates a fresh test draft. The server must never be pointed at a user's existing session. It deliberately lacks a production permission boundary. The transcript's contract descriptions are regenerated from the earlier Mousepad fixture. The live tool names are checked against that fixture and the actual listing appears in the transcript.

## What could disprove the design next?

Freeze the discovery rules before looking at a held-out application. Give the operator two dirty documents, change the active tab after planning and inject a stale provider event. Grade command discovery, correct target selection, independent final artifact and unauthorized secondary changes separately. Require the same experiment through a different toolkit and an independently implemented MCP client. A high candidate count is useful only when verified actions also transfer.

