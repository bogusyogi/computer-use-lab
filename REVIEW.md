# For the reviewer

Please try to prove this wrong. Everything needed to recount it is here, except Prana's design documents, which are left out on purpose.

**The question.** What is the best design for an agent that operates desktop apps and the browser, and takes spoken requests? Four rule sets were built into the same published library (RightKit, commit `73e65420`) and given the same faults: `today` (as published), `target` (Prana's design), `blind` (my design, made without seeing it) and `best` or `lean` (combinations). `lean` is my proposal.

## Where things are

| What | Where |
|---|---|
| Write-up with every table | [review/Report.md](review/Report.md) |
| All 62 items asked for, and what is done or missing | [review/Coverage.md](review/Coverage.md) |
| Final raw rows, one JSON row per trial | `results/final` |
| Trial rounds, including failed and invalid ones | `results/pilots` |
| Desktop rules and test | `compare/rules.patch`, `compare/src/main.rs`, `compare/fixtures` |
| Browser rules and test | `browser/rules.patch`, `browser/src/main.rs` |
| App maps, on a test page and on real TextEdit | `maps`, `macmap` |
| Handing over control, approvals, lost answers, saved logins | `control` |
| Reading screens that expose no buttons | `sight` |
| Other published drivers | `rivals` |
| One whole job, and speech while typing | `together`, `voice` |
| How each test was run | `.github/workflows` |
| Earlier blind work: restarts, 1,000 fault trials, two controllers | tags `blind-cua-14`, `blind-cua`, `blind-cua-16` |

## What I claim

1. **Desktop:** hold the exact control, check only it and what stands beside it, check Stop before every input, and never resend an unclear action.
2. **Browser:** hold the exact element during the click. A second look just before the click is worse than holding.
3. **App map:** a saved map helps after an app restarts, and not while it stays open.
4. **Control, approvals, logins:** Prana's rules, plus two for passwords and a same-label resend after a lost answer.
5. **Picture-only screens:** Apple's built-in reader on Mac. On Windows, two readers that must agree.

## Where I think it is weakest

- I wrote the rule sets, the test apps and the scoring. `target` is my reading of a document. Where it was silent I left the rule out, and that decides some of its losses.
- Most tests use small apps I made. Real ones so far: Notepad, TextEdit, and a look at 12 Mac apps without pressing anything.
- In `control`, `today` follows an audit of the shipped code. It is not the shipped code.
- Mac samples are small, on slow virtual machines.
- The faults were placed on purpose. The counts are not rates from real use.
- The pairs of Windows readers were chosen after seeing the results, on 80 drawn screens.
- `lean` in the browser was never run. The browser winner is the `blind` rule alone.
- The other drivers were called over a connection, mine directly. Cua Driver has no Mac result, because macOS needs a person to grant access.
- Giving the front back on Windows: in half of the trials where a person switches apps, the simulated switch itself was refused, so that case is not settled.
- Speech: "Zephyr stop" is being measured now. No spoken request has gone from microphone to finished task yet.

## What I would like from you

1. Recount any table from the raw rows, and say which do not match.
2. Find a fault the winning mix misses. A failing case is worth more than an opinion.
3. Say where a comparison is unfair to the loser.
4. Say which tests are a waste of time, and which everyday situation is missing.
5. Say what you would cut from the final design.

## Mistakes already found and corrected

An earlier version of this work said that TextEdit loses another program's change. That is not shown. It said that Enter is typed twice on Windows. Letters double, Enter does not. A first speed comparison used different machines and was withdrawn. My own screen reader looked perfect on flat buttons and failed on others. The first scoring of the two vision models was too strict and was redone.
