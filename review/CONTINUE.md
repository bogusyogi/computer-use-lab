> This is the first continuation checkpoint. [Current status and evidence](STATUS.md) supersede the open list below.

# CUA continuation from ee88617

Read this alongside [the earlier status](STATUS-ee88617.md). This is a lab branch. The Mac handoff was unavailable in this Linux checkout. Scope comes from the public log and the supplied task list. The two other branch tips checked were a69f9b3 and cbf735d. No changes to them.

## What changed

**Linux results** — Script and typed voice each matched 17/17 expected outcomes, including the crash after Save. Each produced 8 completions, 6 stops, 2 cancellations and 1 pending confirmation. File faults plus control matched 5/5. Typed stream matched 15/15. Dispatch and recovery checks passed 4/4.

* **5c, partial.** The service already had both protections inline. [dispatch.py](../journey/dispatch.py) makes them reusable in the Python lab. The service consumes authorization and records a possible dispatch in one transaction. The digest now includes the site. Old unused approvals require fresh authorization. Twelve concurrent SQLite connections produced one successful claim. Tests also cover rollback, expiry, withdrawal, changed fields and stale owners.
* **Browser.** A page route accepts one empty POST to the chosen fixture endpoint with the first-press marker. It refuses a different destination, a body and a second POST. The forwarding call disables retries and redirects. After a lost reply the receiver must be checked. Scope is one controlled report page. This does not constrain other tabs, workers, permitted GET requests or arbitrary sites. Do not generalize to authenticated forms or uploads. The two weak controls remain test-only.
* **Recovery.** Four of 16 script cases timed out in the first Linux pass. An exited worker awaiting collection still passed the process-existence check. The Linux check now recognizes that state. The regression uses a real exited child before its parent collects it. A new optional case kills the worker after the reference reaches disk and before the service records success. Recovery must find one archive and one reference.
* **Rollback experiment.** Shut Chromium down, copy its persistent profile, change local storage, issue the approved POST, lose the reply, restore the copy and reopen it. Require the original storage value before attempting the same intent. The receiver stays outside the copy. With SQLite inside the rollback boundary the receiver recorded **two** archives. With SQLite outside it recorded **one**. This tests duplicate suppression across a cold profile restore. It does not test NOCA, VM memory, clock rollback, in-flight requests on wake or a host disk failure.
* **Linux files.** A cooperating writer's exclusive lock was ignored. A replacement symlink sent the note to the other document. Both failures were observed through actual file contents. The closed-file adapter now records device and inode at job start, opens without following the final link, locks before reading, and checks identity and contents again after writing. The four fault cases require a proven archive, stopped job, and untouched files. Advisory locks cannot exclude uncooperative writers. Inode reuse and renames during a write remain possible. A save reported as unconfirmed needs inspection. Old Linux jobs with content hashes instead of identities fail closed at save. No equivalent change on Mac or Windows.
* **Mac, untested.** Map construction no longer clicks to discover controls. A fixture-specific declaration permits More only for Export as PDF. It checks for a single window and one matching button in the traversal. The opt-in Script Editor diagnostic checks foreground ownership and the focused document before each timed press. The original background arm remains separate. The deliberately unchecked trust control and process termination in this harness make it suitable only for a disposable test desktop.

## Reproduce on unprivileged Linux

Use the existing journey dependencies, Chromium and Python. The recorded environment used Python 3.12.14, Chromium 156.0.8078.79 and Playwright 1.62.0. Run from repository root in a disposable environment. The existing harness launches Chromium without its sandbox against local fixtures.

```sh
export CU_CHROMIUM=/usr/bin/chromium ARMS=service
python3 -B journey/test_dispatch.py
CUA_FILE_FAULTS=1 python3 -B journey/journey.py files.json script 1
CUA_SAVE_CRASH=1 python3 -B journey/journey.py script.json script 1
CUA_SAVE_CRASH=1 python3 -B journey/journey.py voice.json voice 1
python3 -B journey/stream.py stream.json 1
```

[Selected observations](continuation-results.json) exclude raw text and process logs. Each case ran once per reported arm. A correct stop counts as the expected outcome, never as completed work. The plain warm-up is excluded. The stream run preceded the closed-file changes. Its only clarification was the expected ambiguous choice among three items. These typed events do not measure speech recognition or real-world interruption rates.

## Open work and design decisions

1. **Blocked here, production 5c.** This checkout contains lab clients and patches, not the RightKit library sources or Gate. Port the invariants into both owning libraries and exercise actual consumers with the lab shim disabled. Require a lost-reply control that can duplicate, concurrent and revoked approvals, redirects, authenticated requests, upload bodies and streamed replies. Preserve receiver reconciliation. A durable claim alone cannot guarantee delivery.
2. **Blocked here, NOCA.** No NOCA runtime, Multipass or KVM device. Repeat the two restore arms with a disposable target and an external receiver. Fence old workers before wake. Revalidate host time, target identity, account, grants, current view and unresolved sends. Include a snapshot between claim and delivery. With missing evidence stop as unknown, even if the restored page appears ready.
3. **Not run, native Mac.** Compile the changed harness on a disposable Mac and repeat fixture/export on both builds. Require exactly one PDF effect and zero other effects, including during discovery. Compare scripteditor/replace and scripteditor/empty with Finder in front against MAP_SCRIPT_FOREGROUND=1 in separate output files. Check actual document contents, unsaved edits and foreground changes. A foreground success cannot count as a background success. Continue with a second real desktop application and the Windows regression suite.
4. **Blocked here, real speech.** No microphone or authorized Voice input. Keep the stop phrase unchanged. Exercise corrections, overlap, ambient speech and stop during an in-flight action with receiver evidence. Distinguish stopping speech from cancelling work.
5. **Open, models and design.** No trained artifacts or local inference runtime were provided. Retain the locked scorer and historical baselines, report disputed labels separately, and quantify uncertainty by independent case family. Compare rules, planner and helper through the same service. Keep the [coverage register](Coverage.md) open, especially real apps, focus changes, power loss, cold start and user interruptions. No hosted spending or CI initiated.

Working design recommendation: let any caller propose typed requirements. Keep authorization, budgets and the effect ledger outside rollback. Prefer live AX/UIA or DOM evidence. Cache verified paths as hints and recheck the target before execution. Request a bounded visual region when semantic evidence is missing. Show completed effects and unresolved work separately. The open experiments are needed before declaring a final design.
