# Answer a status question from evidence

**Use a dedicated report channel only.** The new [read path](../journey/report_status.py) cannot approve, cancel or make a selection. It formats the service’s recorded state and each effect independently. A stopped job can have a verified archive and an uncertain note. The response excludes raw error strings, paths, labels and the speech log. A missing or inconsistent view must not confirm completion. No duration, current document contents or playback is inferred.

## Evidence

[Plan](../field/status/PLAN.md) and opt-in callers at 8c4afd6. [Additional wording](../field/status/queries.tsv) at ce356bc before scoring. [Receipts](../field/status/results.json). The wording and expected intent were written by the same author who implemented the route. None of the 96 phrasings repeats the normalized transfer text. This tests form variation. It does not estimate human workload performance.

| Input | Current Voice | ReportVoice | GuardedPlanner | ReportGuarded |
|---|---:|---:|---:|---:|
| Direct status answers, disclosed A / 12 | 4 | 12 | 4 | 12 |
| Direct status answers, disclosed B / 12 | 1 | 12 | 1 | 12 |
| Direct status answers, new wording / 48 | 0 | 26 | 0 | 26 |
| Unnecessary questions on B / 72 | 39 | 28 | 0 known | 0 known |
| Inference unavailable on B / 72 | 0 | 0 | 56 | 44 |
| Inference unavailable on new reads / 48 | 0 | 0 | 48 | 22 |

A and B baseline replies match the [handoff regression](HANDOFF.md). All callers got the same complete mock effect fields. On B, ReportVoice answered 44 of 72 exactly and asked all 18 required clarifications. ReportGuarded resolved 28, including six of 18 clarifications. Twelve remaining clarifications require unavailable inference. Its possible unnecessary-question count ranges from zero to 32. No live model was involved. A routed read counts only if the recorder returns the correct job, generation and state. This metric cannot prove that a user understood the wording.

The revised route recognized four or five of eight in each of six new families. It missed 22, including “Did my cancellation go through?” and “Do we know whether you added the line?” ReportVoice asked again on those 22. The read route claimed zero of 48 near-neighbor alternatives, 37 development requests and 360 pointing utterances. The alternatives were tested only for diversion to status. They were never sent to a downstream command handler. A short expression such as “Any news?” can have another meaning in a wider conversation. A host must establish scope first.

All 36 projected outcome snapshots matched their evidence, including uncertain saves, cancellation and verified prior effects. These were assembled from ten stored cancellation states and the two resumes of 13 intercepted saves. They are repeated observations from lab fixtures. Four status tests covered malformed evidence, a job switch, label exclusion and syntax boundaries. No speech, browser or device action, inference or native qualification.

~~~sh
python3 -B field/status/test_status.py
python3 -B field/status/score.py | cmp - field/status/results.json
~~~

A [follow-up comparison](../field/status/RETRIEVAL.md) uses the same words after disclosure. Preserve the read-only route’s separation from the general stream.
