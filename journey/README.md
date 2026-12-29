# One service, any caller

[Current draft evidence](../review/DRAFTS.md) and [ordering for read-only clients](../review/READER.md) supplement the historical service results. The latest native and browser changes have only offline coverage.

A trusted lab client authorized to post JSON to `http://127.0.0.1:PORT` can use it. Mutating calls carry `call` and a unique `request`. Replaying an identical request returns the original answer. Reusing the ID for changed content is refused. Use status to read newer effects. This is a lab interface. See [the latest evidence](../review/STATUS.md).

| Call | With | Does |
|---|---|---|
| `begin` | `goal`: `site`, `report`, `document` | Starts a job and returns its id |
| `choose` | `job`, `which`: a number, or `"other"` | Picks an item. Every pick is a new generation, and voids any earlier yes |
| `allow` | `job`, `generation`, `item`, `seconds` | The yes, for that item, document and generation. Once, and for a limited time |
| `take_back` | `job` | Withdraws a yes that has not been used. If Archive already went out, it says so |
| `cancel` | `job` | Ends the job, and returns what had already happened |
| `view` | `job` | Read [goal, allowance counts and next state](../review/REPORT-VIEW.md) without free-text fields |
| `status` | `job` | What is known, and how. Changes nothing |
| `hush` | `job` | Stops the voice only |
| `do` | `steps` | Queue lab page moves. If the last is a click the caller receives a selection reference |
| `other` | `selection` | Queue Back and the sole alternative only for the current [two-result receipt](../review/PAGE-CORRECTIONS.md) |
| `doing` | No job required | Read queue state. An earlier Back can complete while a later click is held |
| `halt` | No job required | Stops speech and waiting commands, expires the listening turn and advances the shared Stop counter. Running work may finish |
| `resume` | `job` | Carries on after a crash, from any client. Never sends an uncertain step again |

- Use `with_view: true` on a report mutation for a receipt and the next view together. Replays return the original snapshot. A fresh `view` answers what happened later.
- On the strong path the approval deadline applies to the first note write too. An expired, unattempted note with intact prior evidence can be authorized through [host-only review](../review/NOTE-APPROVAL.md). The direct browser and weak fixtures remain controls.
- `final: false` marks an unfinished turn. Only `hush` and the existing `halt` interrupt accept one.
- `generation` on any call ties it to the question it answers. An old one is refused.
- Voice callers include a `basis` on choose and allow to compare the full observed choice, question state and generation in the service transaction. It is a concurrency condition. Approval and worker ownership are checked separately. The legacy script interface can omit it.
- The [optional voice channels](../review/CHANNELS.md) can bind one final to the onset, owner, job, monotonic deadline and current report question or existing pair of browser results. Both selection and status carry `stop_epoch`. An untagged stream can still deliver an old explicit selection.
- A successful choice includes the job ID. A replacement voice caller can inherit that choice for correction only. The receiving caller must ask a new question before accepting an affirmative. A job ID alone cannot transfer the correction context. See [handoff checks](../review/HANDOFF.md).
- An admission can be `sent` before the adapter actually starts. `unknown` preserves uncertainty, including a missing confirmation after interruption. Other outcomes include `proven`, `not sent`, `not done`, `prompt` and `partial`. After an interrupted note, only the [read-only check](../review/NOTE-RECOVERY.md) can close the pending step. A provider without that check holds. Prompt-aware providers require the original [review evidence](../review/SAVE-PROMPTS.md), including after an interrupted reply.

`adapters.py` states what a place to act in must offer. An adapter reads, acts and checks. It decides nothing and holds no yes.

The normal archive path uses a [cooperating receipt](../review/ARCHIVE-EVIDENCE.md). The weak and browser-direct controls deliberately omit it. Pinned lab approval, receipt attribution and user-visible state are distinct checks. Old positive steps without matching proof cannot initiate a new note.

## With the document open in an application
`CUA_DESK=1`, `desk.py`. The person's unsaved text is saved along with the added line, because it is the same document.
- **Notepad:** the line goes into the one process that has this path open, by messages. If another program changed the file since the job began, nothing is written.
- **TextEdit:** it is asked to save its own text, by a coordinated read of the path. Then the line is added by a coordinated write. The window and the file must agree before and after, or the job says why it stopped.
- Typed text was saved on request 12 of 12, with either document in front (`results/final/textedit-why`). Text that another program had just put in through Accessibility was not, 4 of 4, until something else happened in TextEdit. Then the job stops and says so.

## What this does not show yet
- Desktop: one application per system, Notepad and TextEdit, with the script caller. Voice and planners ran on Linux only.
- The service sends a request that changes something itself, once, because the browser may repeat one whose reply is lost. Sign-ins, uploads and streamed replies were not tried this way.
- Callers so far (`callers.py`): a script, a voice client on typed phrases, and small local models. No sound, and no hosted planner.
- One key for all callers, in a file only this user can read (`RECORD.key`, sent as `Authorization: Bearer`). Web pages and other users are refused. Any program of the **same** user can read the key, and callers are not told apart.
- A site whose program changes with nothing visible still gets the press.
- The service sees two seconds after a press. A later effect stays `unknown` until someone calls `resume`.
