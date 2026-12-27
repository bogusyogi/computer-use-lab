# Which document receives Save?

**Bind the document, revision, destination and allowed transformations before dispatch.** The action name and the active window cannot establish which draft will be written. These findings update the earlier chapters for this Linux research build.

## Switch from A to B after acquiring Save on A

Both tabs have unsaved changes. The comparison also reversed the order. Each row combines three payloads and two directions with unchanged drafts.

| Retained control | What happened after switching |
|---|---|
| Mousepad menu and toolbar | Each saved the currently selected document 6/6 |
| Kate menu | Saved the document selected at acquisition 6/6 |
| Kate toolbar | Original object unavailable, neither file changed 6/6 |
| FeatherPad and Pluma menus | Each saved the currently selected document 6/6 |

A Kate menu item acquired on B can still save B while the selected tab, window title and focused text say A. Reacquiring the item reversed the outcome. In the [first Kate run](lab/extended/recipients.json) two setup checks lost a window. The [full repeat](lab/extended/recipients-repeat.json) tolerates vanished windows during enumeration. Compare [Mousepad](lab/extended/mouse.json) and the [two new editors](lab/extended/holdouts.json). Both new editors tested only the unchanged-reference prediction. Never treat a handle change as authorization.

## Execution rule

1. Store the control path as a hint. Reacquire in the correct process, window, document lifetime and selected context. A name or path cannot distinguish close and reopen.
2. Require the receiver to enforce the expected subject and revision through commit, or establish exclusive ownership for the entire operation. Hold if the draft, serialization, destination identity or write hooks are uncertain. Ask for clarification only if the user can resolve the missing fact. Hand over when the application cannot enforce the boundary.
3. [Geany](lab/subject/geany.json) saved the inactive document by ID. A before-save hook still changed the payload in 3/3 guarded trials. [Neovim](lab/subject/buffer.json) could refuse registered write hooks. Suppressing hooks changes the operation and requires explicit permission. Neither experiment establishes atomic protection against arbitrary external writers.
4. An expressly authorized immutable copy can use create-if-absent publication. [Mousepad tests](lab/subject/tabs.json) verified 12 copies, three collision holds and three revision holds. Copying leaves the original draft dirty. Keep the two intents distinct.
5. Keep the effect reserved after any uncertain delivery. Reconcile with the target before allowing another route.

## Recovered CPU model

The original run saved [predictions and metrics](lab/extended/rankings.json). A local deterministic refit with the same catalog inventory reproduced all 1,892 question records. The ZIP includes the reconstructed classifier in lab/extended/classifier.npz. It contains 35 classes, 6,237 features, TF-IDF terms and weights. No Colab training or remote checkpoint was involved.

Run from the extracted root with NumPy and scikit-learn installed.

~~~sh
python3 -B lab/extended/predict.py Speichern Guardar
~~~

This ranks menu labels. It has no action interface. English menu positions supplied proxy labels across five editors. One Arabic launch retained English labels. Japanese and Polish were withheld from cross-app training. On 1,166 positive cases, app and toolkit catalogs matched 1,073 positions. Combining the two dictionaries found 1,110. Adding the classifier reached 1,115 but increased proposals on 726 absent cases from 18 to 91. Keep the model advisory. [Live Save checks](lab/extended/wordcheck.json) verified 39/45 and held six. A [targeted follow-up](lab/extended/wordcheck-key.json) resolved the six by reading accelerator metadata. No shortcut was sent to save.

## Delivery and recovery

The earlier open reliability result is superseded for this specific pair only. [Frozen manifest](lab/paired/recorded/manifest.json) and [results](lab/paired/recorded/results.json) cover 500 Chromium and 500 GTK counter trials. Every trial had one observed input and one intended effect across five injected fault types. Both controlled fixtures expose a drain barrier. Independent review and qualification of other drivers remain open.

The [two-app journeys](lab/extended/journey.json) used Chromium accessibility text and Mousepad Save As. Nine exports verified, nine changed preconditions stopped input, and three late collisions stayed reserved at overwrite alerts. A separate [browser picker](lab/extended/export-pilot.json) was denied. The two-app path was tested independently.

The [narrow Protocol 3 device](lab/device/device.py) exercised all six calls on one cooperative chart. Python, CLI, Node and the official Python MCP client produced matching normalized exchanges. [Recordings](lab/device/runs.json) include transfer, stale targets, concurrent requests and stop before and after admission. The device assumes one private operator. It does not implement durable service restart or general authentication.

## Verification and scope

~~~sh
python3 -B lab/paired/audit.py lab/paired/recorded
python3 -B -m unittest discover -s tests
~~~

Native experiments used disposable Debian 13 sessions. Source and recordings are included. Live reruns need external applications and system packages. Keep the lab isolated. No macOS or Windows execution was performed. Earlier chapters and verification entries describe their respective editions.
