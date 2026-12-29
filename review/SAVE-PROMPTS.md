# Did the save finish, or is the editor still asking?

**A successful dispatch does not prove the intended file changed.** Preserve unresolved work, bind its verification method before dispatch, and never press a dialog default on the user's behalf. Row 52 remains open for a real overwrite dialog. The current changes are to the lab worker and offline evidence contract.

## Historical evidence

[Recount](../field/prompts/archived.json) of the two recorded file contents on 464 earlier save trials. Filter by case, since those archives also contain other operations. Each Windows arm has 80 saves and each Intel Mac arm has 16. The arm names below belong to the earlier experiment.

| System and arm | Intended save | Outside edit overwritten | Other file saved | Neither recorded |
|---|---:|---:|---:|---:|
| Windows, today or target, each | 40 | 40 | 0 | 0 |
| Windows, best, blind or lean, each | 40 | 0 | 0 | 40 |
| Intel Mac, today | 0 | 0 | 8 | 8 |
| Intel Mac, blind, lean or target, each | 0 | 0 | 0 | 16 |

Across all arms 104 action responses began with “Done” without the requested save. That includes the 80 overwrites, the eight wrong-document saves and 16 unchanged outcomes. It describes what the driver acknowledged, without assuming that any final user-facing message claimed success. The [earlier harness](../compare/src/main.rs) reads the two files after 2.5 seconds and terminates the editors. It has no observation of pending prompts at exit. The 176 unchanged outcomes cannot be reclassified as successful refusals or unresolved dialogs from these records.

In a separate five-record Qt comparison, the generic modal and callback each left both files and live note unmodified with respect to the reference. The late callback left one disk reference and zero in the open editor. These fixtures show why the draft matters. A generic modal is insufficient evidence about real overwrite sheets.

## New worker checks

[Plan and failures](../field/prompts/PLAN.md) at bcc3d4c. The [original worker](../field/prompts/before.json) accepted null, false, zero and an empty object as success with no note. A timeout escaped. An unstructured error was recorded as definitely unsuccessful even if a note had been inserted. These are injected responses, not a claim that all native adapters return them.

[After](../field/prompts/after.json), a legacy positive must be the exact documented empty string. Missing or invalid proof becomes unknown. A provider can explicitly refuse before writing, report a partial result or signal a pending prompt. An ordinary resume can establish a later verified effect without a second write. The worker no longer narrates the raw error as an instruction.

**Loss of the prompt notification matters.** At 27c55e2 the first patch required [typed review evidence](../journey/save_evidence.py) only after hearing about a prompt. In [three interruptions](../field/prompts/lost-before.json) the response never arrived. All three recovered on file presence alone, even with the prompt still open or the original provider gone. This included one truly resolved case but its evidence was insufficient.

The [worker](../journey/service.py) now records the required provider contract in the same transaction as save admission. A prompt-capable adapter must check the bound document and reference, a fresh read ID, cleared prompt, exactly one disk and live reference and retained draft. Stale, mismatched, untyped or incomplete observations hold. Recovery never requests an overwrite, dismissal, merge or second append. Missing contracts from older pending jobs and changed readers hold until the original evidence is available. A previously proven effect remains a historical event. The status route distinguishes a pending job from a currently observed worker.

[21 scripted prompt schedules](../field/prompts/results.json) with two resumes each finished with three verified, 17 stopped and one cancelled. Each issued one add in total. The three verified cases had immediate or delayed positive review, including one lost notification. The 17 stopped cases include one explicit refusal. The two previously unsupported completions on lost notices now remain unknown. A further [contract check](../field/prompts/test_profiles.py) exercised missing, changed and unchanged providers.

These checks used the SQLite worker and mocked jobs, provider replies, model boundary and scheduler. The experiment assumes truthful reports and stable provider identity. A profile name does not authenticate a provider. The new prompt-aware signal and inspection path have no native producer yet. Legacy empty-string success still relies on the adapter verifying its own contract. This run did not launch an editor, exercise live speech, compile native code, run Gate or open a browser.

## Reproduction

~~~sh
python3 -B field/prompts/archived.py
python3 -B field/prompts/legacy.py
python3 -B field/prompts/prompts.py
python3 -B field/prompts/check.py
python3 -B field/prompts/test_profiles.py
python3 -B field/status/test_status.py
~~~

The prior 36 handoffs, ten cancellation schedules, two replacements, 13 interruptions and 36 answer projections retained their recorded results. The status, reconciliation, recovery, request receipt and isolated claim checks passed. On a disposable native host independently log sheet identity, owning window and tab, file conflict before and after, visible draft, user response and actual effect. Include a no-response interval through restart and ensure the sheet and user edits survive. Do not infer those outcomes from elapsed time.
