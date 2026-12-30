# A successful write can precede a failed verification

[Queue](QUEUE.md) · [Study conditions](../field/editor/POST.md) · [Worker](../journey/service.py) · [Independent checks](../field/editor/post_score.py)

A successful append used to close the job immediately. The worker already had a read-only verification path when it recovered from a crash. That difference mattered. At the worker's after_save pause a controller edited the document, closed a tab, introduced a prompt or acquired a cooperating file lock. The earlier worker called every case complete, including eight editor cases and four file cases without enough current evidence.

The worker now records whether a reader is available at admission. After the acknowledgment it uses the existing recovery path if the provider supports draft inspection or file confirmation. A failed check keeps Archive satisfied and the note unresolved. A resume may read again. It cannot spend the note allowance again. Providers with only the legacy acknowledgment still have the old limitation. A previously committed proof remains a historical fact. There is no claim of continuous ownership or atomicity across processes.

## What a closed file proves

[Before](../field/reportflow/post_before.jsonl) · [After](../field/reportflow/post_after.jsonl)

The original worker completed all six. The new worker completed the stable file and a later unrelated append. It held when the original line was removed, when it appeared twice, when a different inode contained identical bytes, or when an exclusive lock blocked the reader. All six had one note release. The controller wrote the extra copy in the duplicate test. A busy file may already contain the intended text. The reader requires a shared lock, a matching identity and one exact reference. It cannot prove which writer supplied that reference by content alone.

## Reproduce

Run inside the lab on Linux with the existing Playwright and sandboxed Chromium, Qt offscreen and a short working path for the editor socket. Use no desktop provider overrides. The [baseline](https://github.com/bogusyogi/computer-use-lab/tree/ac71963f0caf894c6e4b398b17e2c976ca12eebe) includes the same intervention points. Both sets use synthetic data, one sample per schedule, and separate observers for the editor, peer and file. Overlap and live user timing remain unmeasured.

```sh
python3 -B field/editor/post_reply.py > fresh-editor.jsonl
python3 -B field/reportflow/post_file.py > fresh-file.jsonl
python3 -S -B field/editor/post_score.py fresh-editor.jsonl fresh-file.jsonl
```

## Two readers and a delayed result

[Two jobs](../field/panels/post_status.jsonl) each delivered one note while an exclusive lock prevented verification. Two Node clients began a read with the note reserved and unconfirmed. Only one got a change notification. In one job the independent lock holder released the file before recovery. The other kept it locked.

After release, both clients checking a fresh host observation rejected the stale response. The notification-only reader that missed the notice still displayed the old hold. The unguarded readers also displayed it. Fresh reads agreed on completion. One reserved allowance became one consumed allowance. The retained-lock control remained reserved and unconfirmed. Neither allowed another append. This measures two clients using the same local host, with simulated notices over pipes. It cannot qualify two independently authenticated devices.

```sh
python3 -B field/panels/post_status.py > fresh-status.jsonl
python3 -S -B field/panels/check_post.py fresh-status.jsonl
```

The run needs Node with permission support and Python jsonschema. The receipt check uses only the standard library.

## Initial success and two read-only resumes

[Qt baseline](../field/editor/post_before.jsonl) · [Qt after](../field/editor/post_after.jsonl) · [Baseline score](../field/editor/post_before.json) · [Revised score](../field/editor/post_after.json)

| Provider | Jobs per arm | Supported completions before / after | Unsupported completions before / after | Correct holds after |
|---|---:|---:|---:|---:|
| Qt draft and file | 12 | 4 / 4 | 8 / 0 | 8 |
| Linux closed file | 6 | 2 / 2 | 4 / 0 | 4 |

In Qt, the two stable and two reordered drafts completed. The eight remaining jobs held for both starting positions after a disk change, plug-in edit, tab removal or newly visible overwrite question. The editor counted 28 inspections. Each completion took one inspection. Each hold took one plus two resume checks. The original caller never asked for a second append. The observer checked exact file and live contents against the external changes and verified the peer tab, sibling file and clipboard. A modal can still move focus. The worker does not dismiss it.

The suite initially passed 38 of 40 programs. Two stored outputs differed only in the number of evidence reads on the verified and durable-proof controls. Each now requires one read before proof. Comparing every other field and rerunning the two comparisons passed. The separate recovery test now asserts both the initial extra read and zero further reads after durable proof. Its changed assertion passed, as did the saved prompt checks. These outcomes do not measure a native editor or a noncooperating external application.

## Generic file confirmation on Linux

[Before](../field/reportflow/portable_before.jsonl) · [After](../field/reportflow/portable_after.jsonl) · [Baseline source](https://github.com/bogusyogi/computer-use-lab/tree/b61f87c41b4fd880ae02ff78017e8bb9dde1b7ac)

The generic adapter previously accepted seven unsupported outcomes. A malformed multiline reference also changed the file before failing. The revised adapter verified five supported cases, refused four invalid or stale inputs without writing and withheld confirmation after four later changes, including replacement with identical bytes. All 13 matched the expected decision.

This exercise selected Document directly on Linux. The normal Linux route uses a separate lock. Identity and expected bytes live in the current instance. A fresh instance lacks that proof. External edits can still race the write. Mac and Windows filesystem behavior and live drafts remain unmeasured by this test.

Run from the repository root on Linux.

```sh
python3 -B field/reportflow/portable_file.py >fresh-portable.jsonl
python3 -S -B field/reportflow/check_portable.py fresh-portable.jsonl
```
