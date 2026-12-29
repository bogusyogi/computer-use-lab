> The original report below is dated 28 December. See [current status](STATUS.md), [the 62-row register](TRACKER.md) and [the design](DESIGN.md). Older “running” and “next” labels describe the original checkpoint.
>
> The [strict rescore](FIELD.md) of 160 saved requests found 125 exact and four wrong actions for rules, 123 and 34 for rules with Qwen 0.8B, 129 and 24 with LFM3 1.7B, 135 and 21 with Qwen 2B, and 147 and six with Qwen 4B. These are proposals. There was no new trained-model run. [New dialogue tests](TRANSFER.md) keep unavailable inference separate. [Actual job outcomes](OUTCOMES.md) count completed and partial work separately.

# Computer use: every item asked for, and whether it has been benchmarked

28 December 2026. Sources: the ZIP (chapters 02, 06, 10, 14, 18, browser audit 07, Skydive v1.5), your first message (Edition 12) and GPT's review.
**Done** = final numbers exist. It does not mean it passed. **Running** = started, no result yet. **Missing** = not started. **Blocked** = needs something only the owner can give.

**Standing rule from you, 28 December:** fix every audit finding and, at the same time, keep pursuing every remaining tool, driver, model, system feature, paper and unusual design. Nothing is narrowed without your approval. An avenue closes only at a proven wall, listed below with its evidence.

| # | Item | State | Note |
|---|---|---|---|
| | **Acting on the desktop** | | |
| 1 | Re-check the target right before acting | Done | Windows and Mac |
| 2 | Late approval, Stop, one request once, dead buttons | Done | Windows and Mac |
| 3 | Names disagree, file changed by another program | Done | Windows; on Mac no version overwrote |
| 4 | Whole job with all winners | Done | Windows 0 wrong of 160, Mac 0 wrong of 64 |
| 5 | Two similar windows, one covered | Done | Save tests |
| 6 | No focus or pointer change, even for a moment | Done | Kept on Mac, and on Windows with one setting off. Pointer never checked |
| 7 | Person starts using the mouse or keyboard mid-action | Done | Works, but off by default. Input was simulated |
| 8 | Permission taken away mid-task | Missing | |
| 9 | Cut-off or incomplete window reading | Done | The caller must treat one match as unproven |
| | **App map (Skydive v1.5)** | | |
| 10 | A/B/C on a test app | Done | Saved map won |
| 11 | A/B/C on a real Mac app | Done | TextEdit, 320 trials on Intel and Apple chips. The saved map wins after a restart |
| 12 | 10 to 15 everyday apps: can targets be found? | Done | 12 apps read, 27 of 36 targets found exactly once |
| 13 | Relaunch, new version, moved command | Done | Part of 11, no mistakes |
| 14 | Finding a closed app that can do the job | Done | From system information alone: Windows 50 of 70 named rightly, 20 wrong; Mac 30 of 70, 40 refused. [Map.md](Map.md) |
| 15 | Electron apps: default against the accessibility switch | Done | Mac: nothing readable without the switch, 10 of 10 with it. Windows: both work. [Map.md](Map.md) |
| 16 | Map on, replay off | Done | Map, recipe, both and neither. No general map; remember the way to slow commands. [Map.md](Map.md) |
| 17 | Idle cost: processor, memory, stored size | Done | One application per system: no measurable load, under 1 MB. [Map.md](Map.md) |
| 18 | Other drivers on the same faults | Done on Windows | Cua Driver 0.87.0 and agent-desktop 1.4.1. On Mac, Cua Driver needs a person to grant access |
| 19 | Small Mac with 8 GB | Partly possible | GitHub's free Apple Macs have 7 GB, but are virtual |
| | **Browser** | | |
| 20 | Exact button while the page changes | Done, one gap | The same button changing its meaning gets through. Repair being tested |
| 21 | Person takes over: input stops, agent cannot look | Done | ZIP won, 0 failures |
| 22 | Waiting time runs out, wrong account, old "Done", old picture | Done | ZIP won, 0 failures |
| 23 | Browser on Windows | Done in the whole job | Not in the random-moment test |
| | **Approvals** | | |
| 24 | Edited content, new recipient, expiry, other chat, two devices, taken back | Done, one gap | Two callers at the same moment can both send. Repair being tested |
| 25 | Saved logins: wrong site, cancel leaves nothing, secret never in logs | Done | ZIP needed two more rules |
| | **Recovery** | | |
| 26 | Lost answer, late arrival, process killed before or after | Done | Same-label resend was best |
| 27 | Sudden power loss | Missing | Can be approximated only |
| | **Two controllers, vision, voice** | | |
| 28 | Handing one task between two controllers | Done | Before the ZIP was opened |
| 29 | Layout against picture check | Done | Colour was known in advance |
| 30 | Real text reading or a vision model on unknown screens | Done | Six readers, 80 screens. Apple's was best. Drawn screens, not real apps |
| 31 | Command rules on typed sentences | Done | 20 new sentences |
| 32 | Spoken stop while the computer types | Done | "Zephyr stop" halts it in under a second, including saying it |
| 33 | LFM3-Audio | Running | Pilot too small to judge; sentences next |
| 34 | LFM3-Omni and other full-duplex models | Missing | |
| | **Needs the owner** | | |
| 35 | iPhone, real accounts, signed release | Blocked | Real sign-in and devices |
| 36 | TextEdit scripting on the owner's Mac | Blocked | macOS asks for permission |

Not mine: the Membrane, Chat, Circle and Utilities packs belong to the other chats.

## Your first message: the Edition 12 package

I left these out of my first list. Items already covered above are not repeated.

| # | Item | State | Note |
|---|---|---|---|
| | **1. Safe restart** | | |
| 37 | Kill at every stage, then recover without doing it twice | Done | 216 kills and the frozen 1,000 trials, Linux |
| 38 | Allow a finished action again, settle a held one, several writes per task | Done | Edition 14, chapter 21 |
| 39 | Stop while the driver waits, and after a restart | Done | 1,600 runs. A program that already has the request may still act |
| 40 | Full disk, and other storage faults | Done | Part real, part imitated. A disk that lies about saving still causes duplicates |
| 41 | Separate system logins for each user | Missing | The lab uses tokens in a file |
| | **2. Saving inside the right app** | | |
| 42 | One safe save route | Done | Neovim, 258 of 258 |
| 43 | More apps and editors | Done | Second editor on Linux, Notepad, TextEdit |
| 44 | Clipboard, plug-in callbacks, dialog that blocks the save | Missing | |
| 45 | Lock the file against other programs | Missing | Only noticed, not prevented |
| 46 | Kate: old menu against toolbar | Missing | |
| | **3. Real Mac and Windows drivers** | | |
| 47 | Two-draft test on Mac and Windows, no screen capture | Done | Notepad and TextEdit |
| 48 | Chart export on Mac and Windows | Missing | |
| 49 | The 1,000 trials on Mac and Windows | Missing | Done on Linux only |
| 50 | Rows that are reused while scrolling | Done | Windows |
| 51 | Lost events from the app | Done on test apps | Not on real Mac or Windows apps |
| 52 | Overwrite prompts left unresolved | Missing | |
| | **4. Working without a model** | | |
| 53 | Follow app installs, updates and removals | Done | Made-up apps, Linux |
| 54 | Track process, window, document and focus separately | Missing | |
| 55 | First meeting with a new app, three-arm protocol | Missing | |
| 56 | The nine open questions, each on real apps it hasn't seen | Missing | |
| 57 | Shortcut repair on new languages | Done | 25 languages, one app |
| | **5. Models and harnesses** | | |
| 58 | Same planner alone and with helpers | Missing | |
| 59 | Hosted, local and mixed models through their real clients | Missing | Hosted models need your OK to spend |
| 60 | Speech: negation, half-heard text, stop, handover | Running | With Voice |
| 61 | Small chooser and pointer models | Running | LFM3-VL and Omni first |
| 62 | Interruption score: needless questions per finished task | Missing | Scorer exists, never run on real runs |

## Your research: what I used and what I didn't

The ZIP names about 80 projects and models, and Edition 12 dozens more. I read many Edition 12 projects as sources but ran none of them. These are the ones that matter for computer use.

| Research | Used so far? | What happens now |
|---|---|---|
| Skydive v1.5: the map, A/B/C rules, faults | Yes | Test app and one real Mac app done |
| Chapter 02: control, approvals, logins | Yes | Control and approvals done |
| HeardRight's spotter and instant commands | **No, until you pointed it out** | Being joined to the desktop job |
| Cua Driver | Yes, late | Windows done, Mac needs a permission |
| agent-desktop 1.4.1 | Yes, late | Windows and Mac done |
| Peekaboo | Yes | 10 tries per case on a Mac, [Rivals.md](Rivals.md) |
| Pi Computer Use, OpenDive | **No** | Same faults |
| Terminator, Windows-MCP | Yes | 20 tries per case, [Rivals.md](Rivals.md) |
| Playwright MCP, Browser Use 1.x | Yes | 20 tries per case, [Rivals.md](Rivals.md). Finding a moved button again was taken over from Playwright |
| Screenpipe: reading limits, slowing down for heavy apps | **No** | Use its ideas in the idle-cost test, not its code (licence) |
| NOCA: checks in stages, recovery rules | Windows service done | 165 tries. Good at not repeating, does not notice a changed meaning. Machine restore next |
| MacWork, GUIrilla, OpenSky, Freefall: saved maps and replay | Read only | Compare in the map-without-replay test |
| Guide Mode: show the person where to click | **No** | Add when the agent is unsure and stops |
| Apple's built-in text reader ("native local OCR first") | Yes, late | Best of six readers. You were right |
| LFM, OCRia, Kinglet, Swooplet, Dexter | LFM only | LFM3-VL and Omni done for finding buttons; the others if weights and licence allow |
| MiniLM, EmbeddingGemma 2 | **No** | Only if plain word matching fails |
| Voice models: LiquidLilly, Haru, Sophon, AmphionLive, RightNow Duplex | **No** | With Voice, after the cascade |

## Walls hit so far

| Avenue | Wall | Evidence | What would open it |
|---|---|---|---|
| Cua Driver on Mac | Permission | It answers "permissions_pending" for Accessibility or Screen Recording, 140 of 140 calls | A person granting it on a Mac |
| TextEdit through scripting | Permission | macOS asked a person to allow Automation in Edition 15; being tried again on GitHub | A person granting it |
| LFM3-Audio at live speed | Hardware | 38 to 59 s for 6 s of sound on GitHub's 7 GB virtual Mac | A real Apple computer or a paid graphics card |
| Blocking the focus change on Windows | Opened | The lock did nothing, 4 of 4. A UI Automation setting solved it, 80 of 80 | Done |
| A button whose program changes with nothing visible | Technical | Got through both guards, 20 of 20 | Proof from the app or site itself |
| iPhone, real accounts, signed release | Your sign-in and devices | Not tried | You |

## Audit findings

| Finding | State |
|---|---|
| Two callers use one yes at the same moment | Reproduced. Repaired in a test and in the journey, not in the library: ten cases, 10 of 10 each, separate processes, two of them with a real kill |
| The held button changes its meaning | Reproduced. Repaired for everything the page shows: 20 of 20 on each of eight changes. Now inside the browser library: 220 of 220 bad presses held back. Good ones: 40 of 40, and 2,400 of 2,400 timing tries. It could say "held" after an effect began; repaired, right in all 21 cases in the library, and used in the full job on Windows |
| Wrong tab in TextEdit | Repaired on an Intel Mac: 60 of 60 right with either file-based way, 10 of 10 wrong with a window check when the tab changes late. Same on an Apple M6 with macOS 27: 40 of 40 right, window check 10 of 10 wrong. The full job does not use it yet |
| Checks between keys, and a slow last look | Open |
| Full job that survives a crash after Archive | Repaired on Windows: 195 jobs, never archived twice; 165 finished, 15 stopped before Archive and 15 after it, and said where. Without a record 120 of 195 archived twice or more. The browser step is not in it |
| Partial work shown in the tables | Corrected |
| Map tested with replay off, closed apps, unseen apps | Done, [Map.md](Map.md). Three Mac tasks failed for every arm and are open |
| Pointer never checked | Open |
