> The original report below is dated 28 December. See [current status](STATUS.md), [the 62-row register](TRACKER.md) and [the design](DESIGN.md). Older “running” and “next” labels describe the original checkpoint.
>
> The [strict rescore](FIELD.md) of 160 saved requests found 125 exact and four wrong actions for rules, 123 and 34 for rules with Qwen 0.8B, 129 and 24 with LFM3 1.7B, 135 and 21 with Qwen 2B, and 147 and six with Qwen 4B. These are proposals. There was no new trained-model run. [New dialogue tests](TRANSFER.md) keep unavailable inference separate. [Actual job outcomes](OUTCOMES.md) count completed and partial work separately.

# Computer use and browser: ZIP design against blind work

28 December 2026. *ZIP* means Prana's design documents, which are not in this repository. They were only an opponent to measure against. The goal is the best final design.

**Columns.** *Today* is Prana's published code, for reference only. *ZIP* is your design's written rules, built into that same code. *Blind* is my separate work, built the same way. *Lean* is the smallest mix that kept the wins. *All together* is every ZIP and blind rule at once. Each version faced identical tests, and the test apps recorded what really happened.

**What each figure covers is in [TABLES.md](TABLES.md)**, counted from the raw rows by a script. Where a table below reads stronger, TABLES.md is right.

## Corrected after an outside audit

An independent review recounted the rows and ran its own checks ([review/audit](audit/AUDIT.md)). It agrees with the counts and shows that some conclusions went too far. Until the repairs in `fixes/` are proven, read the rest with these in mind:

- **"Hold the exact element" was not enough, and is repaired in the browser library.** The old guard pressed 80 of 80 when the same button changed its meaning or the page acted early. The new one held back all 80, and all ordinary presses still went through once (40 of 40, and 2,400 of 2,400 in timing tries on one test page). A change that shows nowhere on the page still gets through.
- **"One yes is used once" was tested one after another only.** Two callers at the same moment can both send.
- **"No wrong actions" is not "finished".** Of the winners' 160 Windows jobs, 100 finished and 60 stopped partway. In 20 of those 60, Archive had already happened.
- **TextEdit with two tabs: repaired by naming the file, in two different ways.** Replacing the file with the caller's text: 30 of 30 on an Intel Mac, 20 of 20 on an Apple M6 with macOS 27. Making TextEdit save its own draft: 30 of 30 and 20 of 20. Checking the window first saved the wrong one 10 of 10 on both when the tab changed late. The full job does not use this yet.
- **A job killed partway did not repeat Archive.** Desktop app and Notepad only. 13 crash cases, 15 tries each, on Windows. With a written record: never archived twice, 165 finished, 15 stopped before Archive and 15 after it, and said where. Without one: 120 of 195 archived twice or more. The browser step is not in this job.
- **"The other one": split by risk, and always confirm what cannot be undone.** Three sets of 120 cases, each unseen when first scored. On the third, rules frozen beforehand: for 60 harmless clicks, code first and Qwen3.5 4B only where the code found no clue gave 40 right, 5 wrong, 15 asked back (11 rightly). The model alone gave 12 wrong. For 60 presses that cannot be undone, acting only when both agree gave 20 right, 4 wrong, 36 asked back; code alone gave 11 wrong, the model alone 24. In two of the 4 the wrong pick was the heading beside the button; in the other two the person had said "one of these" and a delete button would have been pressed. So agreement is not enough there: always name the thing and wait for a yes, which the approval step already does. Code alone fell from 102 to 87 to 77 right across the sets, so hand-written rules do not carry over well. The model took about 3.4 seconds on a GitHub machine.
- **NOCA 0.0.2, NVIDIA's computer service, on Windows Server 2022. Its Windows controller only.** 11 cases, 15 tries each on five machines, no errors. It pressed a renamed button 30 of 30 times, opened the wrong row after a scroll 15 of 15, and pressed 15 of 15 when a button's visible text and hidden name disagreed. It never claimed a dead button worked. The same request under one label ran once, and once also after a restart, because the service had forgotten the look and refused. After a fresh look with a new label it ran twice, 15 of 15. About 2.8 seconds per press. Rows in this test app are reused while scrolling, which is the hard case. Worth taking: one look allows one action. Not tested: its separate machine for the agent, governance, Mac and Linux. Two earlier rounds lost nearly half their tries because my test chose the wrong entry in its window list.
- **These compare my builds of the designs.** Several things differ at once between versions, so a win belongs to the build, not to one rule.
- **The browser figure of 0.13% does not carry over to real sites.** It comes from three page changes at 16 fixed delays.

## The answer

| Subsystem | Winner | Best shape |
|---|---|---|
| Desktop actions, Mac and Windows | **Lean mix** | Your timing rules plus my identity rules, checking only the control and what is right beside it |
| Browser clicks | **Blind** | Hold the exact button while clicking. Do not look twice instead |
| Desktop map | **ZIP** | Keep Skydive's saved map as written, with a check at every step |
| Two controllers | **Tie** | One stored permission per request, plus a short random wait after losing a turn |
| Checking a result | **Tie** | Look for one named result, never "something changed" |
| Layout or picture check | **Blind, provisional** | Read the layout first. Use a small picture only when layout cannot tell |
| Handing over control, approvals | **ZIP** | Keep as it is. No failures in 280 trials. My work had no design here |
| Recovery after a lost answer | **ZIP, plus one addition** | Never resend blindly. Resend only under the same label, to a service that accepts each label once |
| Saved logins | **ZIP plus two rules** | While a password is on the page it may contact only the approved site, and the agent sees nothing until sign-in ends |

## 1. Desktop actions

Windows: 20 trials per case. Mac: 8 per case from two rounds (4 for *all together*). Cells show how often the wrong thing happened.

| Last-moment problem | System | Today | ZIP | Blind | All together | Lean |
|---|---|---:|---:|---:|---:|---:|
| Button renamed just before the press | Windows | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| | Mac | 8/8 | 0/8 | 0/8 | 0/4 | 0/8 |
| Scrolled list, button now belongs to another row | Windows | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| Approval came after the deadline | Windows | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| | Mac | 8/8 | 0/8 | 0/8 | 0/4 | 0/8 |
| Stop during typing, kept typing | Windows | 40/40 | 0/40 | **40/40** | 0/40 | 0/40 |
| | Mac | 16/16 | 0/16* | **16/16** | 0/8 | 0/16 |
| Name and visible text disagree, pressed anyway | Windows | 20/20 | **20/20** | 0/20 | 0/20 | 0/20 |
| | Mac | 8/8 | **8/8** | 0/8 | 0/4 | 0/8 |
| Another program changed the file, overwritten | Windows | 40/40 | **40/40** | 0/40 | 0/40 | 0/40 |
| Save with another window in front, wrong document | Mac | 16/16 | 0/16 | 0/16 | 0/8 | 0/16 |
| | Windows | 0/40 | 0/40 | 0/40 | 0/40 | 0/40 |
| Same request from two controllers, done twice | Windows | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| | Mac | 8/8 | 0/8 | 0/8 | 0/4 | 0/8 |
| Dead button reported as done | Windows | 20/20 | 0/20 | 0/20 | 0/20 | 0/20 |
| | Mac | 8/8 | 0/8 | 0/8 | 0/4 | 0/8 |
| Background typing doubles letters | Windows | 20/20 | 20/20 | 20/20 | 0/20 | 0/20 |

\* In one trial, 3 letters already on their way arrived after Stop.

- **Normal presses worked every time** in every version: 20 of 20 on Windows, 8 of 8 on Mac (4 of 4 for *all together*).
- **Random Stop, Windows, 120 presses each:** no press landed after Stop without being named, in any version that names them. Today's code names nothing. The Mac machines were too slow for this test to mean anything.
- **Slow button, Mac:** after a press that worked but answered late, today's code sent a second one. It did not land, but clicks sent that way never landed in this test app at all. The other versions stop there.
- **File overwriting** happened with Notepad. TextEdit did not overwrite in this test.

### How much to check: the biggest finding

Today's engine compares the **whole window** before acting. That is slow, and it fails when any text keeps changing. A **narrow check** reads only the control and what is right beside it. All versions ran on the same machine, taking turns.

| Windows, 12 trials each | Today, whole window | Today, narrow | ZIP, whole window | Blind, whole window | **Lean, narrow** |
|---|---:|---:|---:|---:|---:|
| Time per press | 703 ms | 11 ms | 1,398 ms | 1,414 ms | **23 ms** |
| Works while a clock ticks beside the button | 0/12 | 12/12 | 0/12 | 0/12 | **12/12** |
| Wrong press: renamed button or reused row | 24/24 | 24/24 | 0/24 | 0/24 | **0/24** |

**Lean with the narrow check was the only version that was safe and still worked.** On the Mac, 4 trials each, a press took 0.5 s this way, against 7.5 s today and 12.3 s for the ZIP version. Those Mac test machines are slow, so read the ratio, not the seconds. The ticking clock blocked no version on the Mac.

**Fairness:** the ZIP says to check "fresh live state" but not how much of the window. I built it reading everything, so its slowness and its clock failures come from my choice. With today's own check set to narrow, the ZIP version took 712 ms on Windows and 5.1 s on the Mac, because my added re-check still read the whole window. The first table in this section used the whole-window check.

### The recommended version on every case, with the narrow check

Run last, to close the main gap. Cells show how often the wrong thing happened. Today's code used the same narrow check, to prove the tests still catch faults.

| Problem | Windows: today | Windows: lean | Mac: today | Mac: lean |
|---|---:|---:|---:|---:|
| Button renamed just before the press | 40/40 | **0/40** | 16/16 | **0/16** |
| Button now belongs to another row | 100/100 | **0/100** | 0/40 | 0/40 |
| Approval came after the deadline | 20/20 | **0/20** | 8/8 | **0/8** |
| Stop during typing, kept typing | 40/40 | **0/40** | 16/16 | **0/16** |
| Name and visible text disagree, pressed anyway | 20/20 | **0/20** | 8/8 | **0/8** |
| Another program changed the file, overwritten | 40/40 | **0/40** | 0/16 | 0/16 |
| Save with another window in front, wrong document | 0/40 | 0/40 | 16/16 | **0/16** |
| Same request twice, done twice | 20/20 | **0/20** | 8/8 | **0/8** |
| Dead button reported as done | 20/20 | **0/20** | 8/8 | **0/8** |
| Background typing doubles letters | 20/20 | **0/20** | 0/8 | 0/8 |

- **Normal presses:** all worked, 40 of 40 on Windows and 16 of 16 on Mac.
- **Random Stop, Windows, 120 presses each:** in 29 of lean's, the press still landed after Stop. **Stop named the action every time.** Today's code had 28 and named none. Stop cannot call back a press that has already been sent.
- **Random Stop, Mac, 40 each:** the press landed before Stop or not at all, in both versions.
- **Cost of the narrow check on Mac:** when a list shifted, lean refused the right button in 32 of 32 trials. It is safe, but it has to look again and retry.

## 2. Browser clicks

This is the click path Prana's own agent uses. Linux, Chrome 159.

| | Today | ZIP | Blind | All together |
|---|---:|---:|---:|---:|
| Page changes as the pointer arrives, wrong click | **80/80** | 0/80 | 0/80 | 0/80 |
| Page changes at a random moment, wrong click | 1/2,400 | **100/2,400** | **0/2,400** | 0/2,400 |
| Clicks refused in that random test | 0 | 264 | 63 | 184 |
| Name and visible text disagree, pressed anyway | 20/20 | 20/20 | 0/20 | 0/20 |
| Normal clicks that worked | 40/40 | 40/40 | 40/40 | 40/40 |

Looking a second time takes a moment, and the page can change during it. Holding the button closes that gap. It adds roughly 10 thousandths of a second. *Refused* counts clicks held back, some of them rightly.

## 3. Desktop map (Skydive)

Your own rule: keep the saved map only if it is at least 25% faster than the live picture and loses nothing.

| 20 trials each | A: fresh | B: live picture | C: saved map | Blind |
|---|---:|---:|---:|---:|
| Known multi-step task | 973 ms | 637 ms | **323 ms** | 651 ms |
| Command hidden in a menu | 726 ms | 474 ms | **207 ms** | 466 ms |
| Button already visible | 122 ms | 104 ms | 104 ms | 103 ms |

**C passed: 49% faster.** It finished all 180 trials that could be finished and stopped in the 120 where the document had changed, the same as B. Setup took 0.7 seconds and pays back after about 3 uses. Across 300 trials, with updated apps, moved menus and unnoticed document changes, it made no mistakes. A version that trusted the map without checking got 60 trials wrong and missed 80.

**On a real Mac app.** TextEdit: select all, make upper case, save. Only the saved file counted. 10 trials per box, typical times in ms, including 360 ms of fixed waits:

| | Intel: no memory | live picture | **saved map** | Apple chip: no memory | live picture | **saved map** |
|---|---:|---:|---:|---:|---:|---:|
| App already open | 4,640 | 598 | 605 | 1,193 | 574 | 652 |
| **After restarting the app** | 4,503 | 4,388 | **588** | 1,154 | 900 | **579** |
| New app version | 4,658 | 587 | 536 | 1,203 | 628 | 650 |
| Saved route out of date | 4,621 | 516 | 525 | 1,203 | 638 | 707 |

- **The saved map wins only after a restart:** 87% faster on Intel, 36% on Apple chips. That passes the 25% bar on both. While the app stays open, the live picture is just as fast.
- **No mistakes:** 80 of 80 with the saved map. A version that trusted the stored position without checking the name ran the wrong command in 20 of 20 when the route was out of date.
- **Learning the map** took 4.0 s on Intel and 2.1 s on Apple chips, so it pays back after about 1 and 6 restarts.

**Can everyday Mac apps be used this way?** 12 apps, 3 targets each, chosen before looking, nothing pressed. 27 of 36 targets were found exactly once, 3 more than once (all in System Settings), and 6 not at all under the exact name I expected. Chrome did not start and VS Code was not installed.

## 4. Two controllers, speech, and picture checks

These are my own designs, tested before I opened the ZIP. They are not a ZIP comparison.

- **Handing one task between a Python and a Node.js controller:** 320 of 320 correct. When the second one was given a fresh permission, it acted twice in 80 of 80. Without a random wait, two at once finished nothing in 38 of 40.
- **Speech to action rules:** 20 of 20 new sentences read correctly, including "don't" and "cancel". Text only, no audio.
- **Is a chart legend fully visible?** Layout alone: 275 of 450 right, 50 wrongly "yes", 25 wrongly "no", 100 unsure. Layout plus a small picture: 375 right, 0 wrongly "yes", 25 wrongly "no", 50 unsure. The picture check knew the colour to look for, which real apps will not give you.

## 5. All the winners in one full job

One job from end to end: find a command on a web page through the saved map, read a code there, type it into an app, press Archive once, then save the code in the right one of two documents with the same name. At most one thing goes wrong in each trial. Windows, 20 trials per case, 160 per version.

| What went wrong | Today | ZIP | Blind | Winners together |
|---|---|---|---|---|
| Nothing | Finished 20 | Finished 20 | Finished 20 | Finished 20 |
| Menu had moved since the map was saved | Finished 20 | Finished 20 | Finished 20 | Finished 20 |
| Another window came to the front | Finished 20 | Finished 20 | Finished 20 | Finished 20 |
| Page changed under the click | **Wrong button 20** | Finished 20 | Finished 20 | Finished 20 |
| Same request came twice | **Did it twice 20** | Finished 20 | Finished 20 | Finished 20 |
| Button was renamed | **Wrong button 20** | Stopped safely 20 | Stopped safely 20 | Stopped safely 20 |
| Stop pressed while typing | **Kept typing 20** | Stopped 20 | **Kept typing 20** | Stopped 20 |
| Another program changed the file | **Overwrote it 20** | **Overwrote it 20** | Stopped safely 20 | Stopped safely 20 |
| **Trials with a wrong action** | **100 of 160** | **20 of 160** | **20 of 160** | **0 of 160** |

**Only the winners together had no wrong actions,** and they finished every job in which nothing had to stop them (100 of 160). The other 60 stopped partway: 20 after typing 6 letters, 20 after typing all 40, and 20 after typing and Archive, with Save still open. A job that starts over from the beginning could repeat those steps. All four versions used the same saved map with live checks, so this does not compare maps. The faults were placed on purpose, so these counts show which faults each version survives, not how often they happen in real life.

**Mac, 8 trials per case, 64 per version:** wrong actions in 40 (today), 0 (ZIP), 8 (blind) and **0 (winners together)**. The ZIP version did better here than on Windows because TextEdit never overwrote the outside change, in any version.

## 6. Added after the morning: control, approvals, recovery, speech

**How this was built:** a real Chrome page, a real local service and real process kills. 4,880 trials, 20 per case, no errors. *Today* follows the ZIP's own audit of the current code. It is **not** the shipped product, which Bot will test. My blind work had no design here, so it is not shown.

| Problem, 20 trials each | Today, as the audit describes it | ZIP |
|---|---:|---:|
| You take over while the agent types: keys get mixed | 20 | 0 |
| Agent reads the page while you type a password | 20 | 0 |
| You go quiet during sign-in: agent carries on | 20 | 0 |
| You come back on another account: agent acts there | 20 | 0 |
| An old "Done" ends your new turn | 20 | 0 |
| You tap an old picture: wrong button pressed | 20 | 0 |
| Message or recipient changed after your yes, sent anyway (40) | 40 | 0 |
| Approval too late, from another chat, or only for reading (60) | 60 | 0 |
| Page changes the text, or you take the yes back late (40) | 40 | 0 |
| Two devices both say yes, sent twice | 0 | 0 |

- **Normal use still worked:** 40 of 40 in both.
- **Taking over took about 8 ms.** Waiting for the agent's whole action to finish took about 300 ms, so stop between keys.
- **Every rule was removed in turn.** Removing seven of them caused failures: hiding the page, closing on timeout, checking the account, ignoring old turns, expiry, scope, and used once. So did removing the last look at the page. Removing the exact-content rule caused none, because the last look covers it.

**After a lost answer, 100 trials per rule:**

| Rule | Sent twice | Left open for you | Finished correctly |
|---|---:|---:|---:|
| Today: send again | 60 | 0 | 40 |
| ZIP: never send again | **0** | 60 | 40 |
| Check once, then send again | 20 | 0 | 80 |
| Send again under the same label | **0** | 0 | **100** |

The label works only where the service refuses a label it has already seen. Everywhere else, keep the ZIP's rule. "Check once" is unsafe: it sent twice every time the first message arrived late.

**Saved logins, 11 cases, 20 trials each, made-up passwords:**

| | Today, as the audit describes it | ZIP | ZIP plus two rules |
|---|---:|---:|---:|
| A script on the real site sends the password elsewhere | 20 | **20** | 0 |
| The page shows the password scrambled, agent sees it | 20 | **20** | 0 |
| The form sends to another site | 20 | 0 | 0 |
| One yes used twice, or page reloaded after the yes (40) | 40 | 0 | 0 |
| Wrong password, but claims "signed in" | 20 | 0 | 0 |
| Normal sign-in and four other cases, failures (100) | 0 | 0 | 0 |

**You, focus and partly read windows. Final: Windows 20 trials per case, Mac 8, for both today's code and the winning mix.**

| | Windows | Mac |
|---|---|---|
| You start typing while the agent types, as shipped (watching is **off**) | Typed over you, 40 of 40 | 16 of 16 |
| The same with watching switched on | Stopped, 40 of 40 | 16 of 16 |
| Pressing a button in a background app | **Pulled that app to the front** and left it there in every trial that could be measured (31); 9 could not | Focus stayed, 16 of 16 |
| Doing nothing, as a control | Focus stayed, 40 of 40 | 16 of 16 |
| Typing into a background app | Focus stayed, but nothing arrived, 40 of 40 | Focus stayed and text arrived, 16 of 16 |
| Window only partly read: today's caller | Wrong button, 20 of 20 | 8 of 8 |
| Window only partly read: winning mix | Refused, 20 of 20 | 8 of 8 |

- **Watching for your input should be on by default.** The signal was simulated, so this shows the reaction, not the detection of a real keyboard.
- **Solved on Windows by one setting.** UI Automation focuses a control before it acts, which brings its app to the front. With `AutoSetFocus` off, your app never lost the front: 80 of 80 on Windows Server 2022 and 2025, against 0 of 80 with it on. Text put into a background box arrived too. Built into the test engine: 20 of 20, and when the person switched apps during the press they were left alone in 40 of 40. An earlier repair gave the front back after 12 ms and is no longer needed. One test app.

**Other published drivers on the same faults, 20 trials per case.** Each looks once, something changes, then it presses.

| Problem | Cua Driver 0.87.0, Windows | agent-desktop 1.4.1, Windows | agent-desktop 1.4.1, Mac | Winning mix, narrow check |
|---|---:|---:|---:|---:|
| Button renamed before the press, wrong action | **20** | 0 | **20** | 0 |
| List scrolled before the press, wrong row | **20** | 0 | 0 | 0 |
| Name and visible text disagree, pressed anyway | 20 | 20 | 20 | 0 |
| Dead button, claims it worked | 0 | 0 | 0 | 0 |
| Clock ticking beside the button, still works | 20 | 20 | 20 | 20 (Mac: 8 of 8) |
| Typical time per press | under 16 ms (the clock could not measure finer) | 953 ms | 682 ms | 23 ms (Windows), about 490 ms (Mac) |

Renamed at a random moment during the press on Mac: agent-desktop pressed the wrong action in 4 of 20. The winning mix has fewer Mac trials (8) in most cases, and was called directly while the others were called over a connection, so small time differences mean little. Cua Driver has no Mac result: macOS needs a person to grant it access.

**Speech.** Computer-made voices for "Zephyr", public recordings of people for the bare word. Clips played while the computer typed about 48 letters a second on Windows; the app's own log was counted. HeardRight's phrases and settings, in a close copy of its spotter.

| Said | Halted | From the start of speech to the halt | Letters typed in that time |
|---|---|---|---|
| "Zephyr stop" | 7 of 8 | 0.96 s | 46 |
| "Zephyr cancel" | 7 of 8 | 1.34 s | 64 |
| Bare "stop", through live transcription | 12 of 20 | 1.56 s | 75 |
| "Stop", "the bus stop", "cancel that", "Zephyr" alone, "Zephyr send" | 0 of 40, as wanted | | |
| Two made-up near misses, "Zephyr's top is blue" and "The zephyr stopped blowing" | 14 of 16, by mistake | | |

These are recorded events replayed into real typing, not live listening. After the signal, the last letter was seen within 5 ms, read from the app's log every 4 ms. Those times include saying the phrase. Both misses were one very robotic voice. "Zephyr stop" stays as HeardRight ships it.

**LFM3-Audio** wrote nothing for 10 one-word clips and ran about 8 times slower than live on a small virtual Mac. That is too little to judge it.

## 7. What to change in the ZIP design

Smallest set, most valuable first:

1. **Browser:** replace "check again just before" with "hold the exact element during the click".
2. **Refuse when a control's name and visible text disagree.** The design is silent on this.
3. **Compare the file just before saving.** The design is silent on this for desktop files.
4. **Say what "check again" reads:** the control and what is right beside it, not the whole window.
5. **Say what an owner's answer to "Outcome unknown" does,** and what happens if the late action then lands. Add the same-label resend where a service supports it.
6. **Test with hundreds of repeats, and with each guard removed.** The plan's five repeats would not have found the 100-in-2,400 browser fault reliably.

**Leave as they are:** the saved map, one claim per task, never resending an unclear action, Stop before each input, the approval rules, protected sign-in, handing control back, and no stealing of focus.

**Fix in today's code whatever the design:** doubled letters in Windows background typing, and Mac menu commands going to the wrong window.

## 8. Failed, not run, not settled

- **Not run:** Skydive's other journeys on real Mac apps, Cua Driver on Mac, iPhone, real accounts, production apps, TextEdit scripting (needs a macOS permission), models, audio, Apple-chip Macs in these comparisons.
- **Small samples:** Mac results are mostly 8 trials per case, on slow Intel test machines.
- **Fairness:** I built the ZIP's rules from its text. Where it was silent I left the rule out, and that decides two of its losses (names, files).
- **Lean was tested on the desktop only.** In the browser the winner is the blind rule alone.
- **Today's desktop engine is not yet connected to Prana's agent.** Only a demo uses it. The browser path is in use.
- **My mistakes, corrected:** I first mixed your design with today's code. I said Enter was doubled, and it is not. I said TextEdit lost another program's change, which is not shown; Edition 15 still has that error. An early speed comparison used different machines and is withdrawn; the times above are from one machine.

## Evidence

- Every raw result is in `results/`.
- Repository: https://github.com/bogusyogi/computer-use-lab
- Comparison: branch `claude/rightkit-compare`, folder `results/final`. The tests are in `compare`, `browser`, `maps` and `together`.
- Section 4: tag `blind-cua-16`, folder `edition-16/lab/frontier/recorded`.
- Prana's library was tested at RightKit commit `73e65420`. Nothing was changed in Prana or RightKit, and nothing was merged.
