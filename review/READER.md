# Which answer can a second client show?

**Give a status read its own lifetime.** A worker can archive a report, admit a note and verify the save without changing the conversation generation. A status reply that was accurate for the first step can arrive last. An old acknowledgement also contains a valid snapshot. Display it in request history. Only a fresh read belongs on a panel labelled current.

[Plan before the comparison](../field/reader/PLAN.md) at 10465a7 · [prior validation](../field/reader/before.json) at 86bbfad · [host validation](../field/reader/after.json) · [comparison](../field/reader/results.json) · [reader](../journey/report_reader.mjs)

## A Python host and a JavaScript reader

Python checked the 47 saved [report-view/1 snapshots](REPORT-VIEW.md) and sent the traces down a local pipe. A separate Node 24.22.3 process executed the proposed client, two progressively stronger controls and a last-arrival baseline. All callers had the same typed evidence. All displayed the 21 isolated reads, 63 fresh reads after a change of binding and all 98 newer replies correctly. Each row below counts an undesirable event. Lower is better.

| Incorrect displays | Last arrival | Job, generation and Stop | Also require a read | Also bind to the latest request |
|---|---:|---:|---:|---:|
| Historical approval after terminal state, of 4 | 4 | 2 | 0 | 0 |
| Other mutation used as current read, of 22 | 22 | 22 | 0 | 0 |
| Old reply arrives first, of 49 | 49 | 28 | 28 | 0 |
| Old reply arrives last, of 49 | 49 | 28 | 28 | 0 |
| Wrong final summary, both delivery orders, of 98 | 48 | 27 | 27 | 0 |
| Switch away and back, of 21 | 21 | 21 | 21 | 0 |
| Switch job, Stop or detach, of 63 | 63 | 0 | 0 | 0 |
| Duplicate read delivery, of 21 | 21 | 21 | 21 | 0 |

There are 49 pairs from four traces and two delivery orders. One pair has visually identical summaries. Counting only the last visible summary misses those obsolete replies and every brief incorrect display. In the two cancellation traces a fresh generation already filters out the old approval. In the other two traces both replies identify the same generation. The experiment gives each control the newer generation before the replies arrive. Its obligation to remain silent starts when the second read is issued.

**Client rule.** The trusted host validates, binds a job, minimum generation and current Stop count, then captures the return callback for that specific read. Starting another read invalidates the previous callback. Reconnect, owner transfer, a change of surface, a known mutation or Stop must invalidate it even on a return to the same job. Clear the old panel or label it as history while waiting. A response cannot select its own callback. A failed read consumes its handle and the user sees that the state needs checking. A cancelled job with a verified late note stays cancelled. A raw done phase with missing proof is presented as unconfirmed. No display rule can authorize an effect.

## Type boundary

The earlier shape and consistency checks admitted 17 of 29 additional [contradictions](../field/reader/inconsistent.py). The updated schema rejects 18. The semantic check catches the other 11, including inconsistent effect identities. Numeric counters must be exact in both languages. The original 47 fixtures remain valid and the original 37 invalid cases are still rejected. For the 29 host refusals the test sent an empty response. The receiver independently refused six more inputs including a different job and an older generation. Each of these 35 failures permitted the next valid read.

This is a local stream of saved service outputs with controlled delivery order. It tests JavaScript object binding, serialization, host checks and display decisions. It does not establish live model behavior, full MCP integration, authenticated transport or a live subscription. A lost update never reported to the client and a backend returning old data to a new request remain possible. For an authoritative live panel the service also needs an ordered observation revision or direct read on every refresh, independent of conversation generation. In a continuously changing feed, coalesce refreshes so superseding requests cannot starve the display.

Run in the repository root with Python, jsonschema and Node 24. The executable JS example is a downstream display only. Always use the Python checks, or an equivalent validation layer, before accepting untrusted wire data.

~~~sh
python3 -B field/reader/inconsistent.py
python3 -B field/reader/traffic.py | node --permission --allow-fs-read=./journey/report_reader.mjs --allow-fs-read=./field/reader/receive.mjs field/reader/receive.mjs
~~~
