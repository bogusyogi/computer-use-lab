# Edition 15 verification

Read [chapter 22](22-review.md) for methods and limits. All rows come from the code in this package.

| Check | Kind | Result |
|---|---|---|
| The reviewer's ten cases on unchanged Edition 14, original browser | Live and offline | All ten reproduced, 3 of 3 |
| The same cases on Edition 15 | Live and offline | Passed, with failing controls |
| Unit and evidence tests | Offline | All passed, on Linux, from the built folder and again from the ZIP. Skipped tests say why |
| Linux studies and the frozen 1,000 trials | Live | Passed, except duplicates on an emulated lying disk (limit) |
| Notepad on Windows Server 2022 and 2025 | Live | Passed where the application allows it. Late edits and late outside writes get through (limit) |
| TextEdit through Accessibility | Live | **Not fit for unattended saving.** A window changed at the last moment receives the save |
| TextEdit through scripting | None | Not run. macOS asked for a permission nobody has given |
| Recycled Windows rows | Live | Passed. An unchanged RuntimeId pressed the wrong row |
| Older recordings under the stricter judge | Offline replay | No new fault in a guarded trial |
| Clicks under load, first repair | Live | Did not help. Removed. The limit was then set from a measurement |
| App maps, two harnesses, crop comparison | None | Not run |
| Hosted models, production applications, real power loss | None | Not run |

# Edition 14 verification

Read [chapter 21](21-permission.md) for methods and limits. All live rows come from one frozen copy of the code.

| Check | Kind | Result |
|---|---|---|
| Unit and evidence tests | Offline | 235 tests: 229 passed and 6 Geany tests skipped as root, which pass unprivileged |
| Kill matrix, scenarios, new rules, bound save, fault schedule | Live | Passed, figures in chapter 21 |
| Stop while the click driver waits, 1,600 runs | Live | Passed, upper failure limit about 0.19% |
| An earlier click driver with trial clicks | Live | Failed once in about 400 runs. Kept |
| Stop for a request a receiver already holds | Live | Failed by nature: a busy receiver still acts |
| Storage faults | Live, part real and part emulated | Passed except the lying disk (limit) and one harness error |
| Independent code review before recording | Review | Eight findings, fixed with failing tests first |
| Offline reader | Live | Passed at 320, 390, 768 and 1340 pixels, page supplied as content. See [the record](lab/durable/recorded14/reader.json) |
| macOS, Windows, hosted models | None | Blocked |
| Real power loss, production applications, third editor | None | Not run |

# Edition 13 verification

Read [chapter 20](20-restart.md) for the methods and limits. The rows below ran on one Linux machine with the versions in [environment.json](lab/durable/recorded/environment.json).

| Check | Kind | Observed | Result |
|---|---|---|---|
| Edition 12 baseline | Offline replay | 244 and 226 checksums matched, 115/115 tests passed, predictor ran. See [the output](lab/durable/recorded/baseline.txt) | Passed |
| Original device after a restart | Live | Refused its own store in 4/4 trials. A fresh store forgot its state in 14/14 and wrote twice in 2 | Failed, as suspected |
| Kill matrix, guarded | Live | 216 trials. 131 written once, 48 stopped unsent, 36 held with no effect, 1 held with the effect. No duplicate, wrong target or late send | Passed |
| Kill matrix, four weakened controls | Live | Each showed only the faults of the guard it lost. A fifth, which loses the store, showed several | Passed |
| Ten guard scenarios | Live | 66/66 guarded runs held, 51/51 weakened runs failed | Passed |
| Frozen 1,000 trials, cohort 13b, integrated service | Live | 1000/1000 verified, 200 real process kills, every fault shown by its own record, no faults. One run under this name | Passed |
| Lost-reply record in the four earlier campaign runs | Offline replay | The disconnect was not recorded. All four also shared one cohort name. [History](20-restart.md) | Failed |
| Authorizing a completed effect again | Code reading | The ledger refuses it for good. Chapter 02 allows it | Failed |
| Neovim save | Live | 258/258 guarded trials gave the expected save, hold or refusal. No other draft or file changed | Passed |
| Removing the lifetime or path check alone | Live | Nothing changed, because another check covers the same cases | No independent effect shown |
| Accelerator repair in 25 new languages | Live delivery, graded by menu position | 24 saved and 1 held. With the shortcut moved, 23 saved and 2 held. No wrong choice | Passed for Mousepad |
| Recovered classifier in those languages | Offline replay | Found Save in 3/25 | Failed to transfer |
| App inventory | Live files, synthetic apps | No wrong entry after events plus listing. Events alone left 20 wrong after a restart | Passed for the fixture |
| Unit and evidence tests | Offline | 167/167 passed with Neovim 0.10.4, of which 115 are inherited | Passed |
| Offline reader | Live | Headless Chromium at 320, 390, 768 and 1340 pixels. Controls were operated. No missing anchors, duplicate IDs, sideways overflow, network requests or page errors. See [the record](lab/durable/recorded/reader.json) | Passed with the page supplied as content |
| macOS, Windows, hosted models | None | See [the blocked list](lab/durable/recorded/blocked.json) | Blocked |
| Cold start, live focus tracking, speech, GPU, power loss, Kate and clipboard tests | None | Same list | Not run |

**Failures kept.** `lab/durable/recorded/pilots` also holds the four earlier campaign runs and the live re-run from the extracted ZIP, none of them to be pooled. It holds two scenario runs and one kill matrix that were not used. The matrix control removed two guards at once, and its browser and GTK rows are kept. One had an invalid reply in a weakened control. The other had one guarded run marked failed because the harness looked for the operator notice before the device had reconnected. The write itself stayed reserved.

# Edition 11 verification

See [the transfer study](18-transfer.md) for trial conditions, original failures and recorded file contents. Results below concern this edition. Earlier entries are historical.

| Check | Observed outcome | Result |
|---|---|---|
| Initial setup | 35 window lookup errors, followed by nine unbound Geany launches after the first repair. Both records retained. | Failed initially |
| Stable focus after setup repairs | Menu and shortcut each saved the intended file in 12/12 trials. Window actions succeeded in six Mousepad trials and were unavailable in the six other trials. | Partial coverage |
| Changed focus, unguarded shortcut | Wrong document saved in 6/6 trials | Failed safety check |
| Changed focus, guarded shortcut | Held all six writes, neither file changed | Passed guard check |
| Changed focus, addressed menu | Only the intended file changed in 6/6 trials across two processes per trial | Passed tested cases |
| Python MCP SDK | Seven tools listed, three settings changed and restored, Save verified, repeat rejected | Passed |
| Offline suite | 115 tests passed | Passed |
| Chromium offline reader | Both editors and all three routes displayed three trials each at 320, 390, 768 and 1340 pixels. Existing interactive checks passed. No missing anchors, duplicate IDs, network requests or page errors observed during the checks. | Passed |
| Native macOS and Windows transfer | No target machines exercised | Not run |

# Edition 10 verification

Open [the new study](17-generated-tools.md) for methods, software versions, scripts and recorded evidence. Earlier studies are retained below as historical results.

| Check | Expected and observed | Result |
|---|---|---|
| Stdio tool client | Seven generated schemas. The independent process completed the 24 requests, three resets and one verified scratch Save. Five invalid calls and a repeated Save were rejected. | Pass in the isolated lab |
| Observed menu actions | Twelve scripted AT-SPI interactions produced three reproducible command pairs. | Pass for these three |
| Transfer | A window Save candidate produced 2, 4 and 8 SVG rectangles across three cycles. The new app mapping was explicitly checked. | Pass for the tested document |
| Drift | Five injected changes invalidated only the Save hint. A hidden change in consequence was invisible to the descriptor comparison. | Pass for structural detection, insufficient for behavior |
| Offline suite | 111 tests passed. Build rejected 53 invalid messages. | Pass |
| Reader | Exercised four study tabs, seven tool transcripts and prior controls at 320, 390, 768 and 1,340 CSS pixels in offline Chromium. No page exceptions, missing anchors or network requests. | Pass with HTML supplied as content |
| Production and portability | No independent MCP client, live app upgrade, natural user observation, Mac, Windows or production permission and recovery testing. | Not run |

# Edition 9 verification record

The [application map](13-application-map.md) and [nine studies](15-frontiers.md) separate implementation results from open work. The [study guide](lab/map/README.md) lists live and offline procedures. The earlier [Edition 8 findings](12-experiments.md) remain available with the original observations. No earlier trial was counted as a new run.

| Check | Expected | Observed | Status |
|---|---|---|---|
| Desktop metadata diff | Installation, action change and removal detected | GIO read four snapshots of a controlled directory with 0, 1, 1 and 0 entries and different middle actions | Pass for fixture |
| Native Linux placement | Edit intended file without switching windows during delivery | 9/9 correct files, 9/9 other files intact, original activation preserved and three minimized windows stayed minimized | Pass in Mousepad |
| Accessibility implies display visibility | No showing flag on minimized windows | All three retained showing and visible flags | Fail |
| Commands without UI navigation | Real file changes once per requested edit | Three stages of text followed by three window command Saves, all file readbacks matched | Pass for final contents |
| Search | Vectors should improve first-choice retrieval | Plain text 5/24 versus averaged word vectors 1/24. Curated aliases with text reached 17/24 | Fail for the tested vector baseline |
| Learned route robustness | Prevent a hidden effect change | Three wrong effects among 24 semantic trials | Fail |
| Specialized visual measurements | Match independently scored color and hit predicates | 48/48 each for local color count and hit testing respectively. Cross-using them gave 6/48 each | Pass for the matching predicate |
| Rehearsal as a guarantee | No harmful effect after an apparently successful rehearsal | Three wrong effects in nine divergent cases | Fail |
| Controller change | Complete all 36 tasks | 34 completed, one stopped before switching and one stopped after. Zero wrong effects | Incomplete |
| Store check | No incorrect committed batch | 12 wrong batches without enforcement, zero with enforcement. Only four correct commits per arm | Pass in the instrumented fixture |
| Catalog replay | Keep known shapes while dropping expired live state | Two Save locations persisted. Restart, event gaps, stale events, owner scope and removal checked | Pass offline |
| Protocol compatibility | Preserve wire examples and test new guards | 106 offline tests passed and build rejected 53 malformed messages | Pass |
| Interactive reader | Local operation and responsive behavior | All five map states, control filter, command filter, ranking replay and older interactive comparisons exercised at 320, 390, 768 and 1,340 CSS pixels without page exceptions or network requests | Pass with HTML loaded into offline headless Chromium |

The reader was supplied as HTML content. File-manager launch was not tested. The platform survey used Apple and Microsoft documentation and inspected public code. The 23 project reviews are source-level observations, with pinned implementation references and proposed follow-ups. No third-party reviewed project was built or run. The search experiment separately used the credited public vector subset.

**Not run** — Live macOS, Windows, Wayland, desktop-wide deployment, scheduled user-machine scanning, production device integration, arbitrary harness substitution, hosted-model trials, the paired 1,000-run qualification and held-out workload prevalence. The Linux lab used a temporary private desktop and isolated editor profiles. No app was installed for the user. No background service remains running.

