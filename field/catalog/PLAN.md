# Can an installed-app catalogue stay correct without constantly rescanning?

The [earlier map analysis](../../review/MAP-COST.md) found a setup charge, gaps in the app list and disruptive launches. Focus on finding a handler **without launching anything**. Compare discovery, maintenance and query cost on one synthetic per-user directory. No real installed-app inventory, home directory, executable launch, browser, microphone or external service. No control or route may be probed by executing it.

Use actual Linux GIO desktop-entry parsing and file-change notifications on temporary *.desktop fixtures with inert advertised handlers and fictional MIME types. Bind the observer to that directory only. The outside producer replaces and removes entries at known times. One additional, cooperating SQLite publisher maintains capability identities, a generation and a bounded change journal for the comparison. Its reader gets strictly more evidence than a GIO monitor. Account for its construction and updates separately. The directory and the database are stable when observed in this test. No two-store transactional guarantee follows.

## Schedule

Two sizes, 32 and 512 entries. Six balanced blocks at each size. Repeat a frozen timeline on the same starting entries and changes. Rotate route order. First compare steady reads, installation, replacement, two distinct apps offering the same action, an app going hidden, removal, silent revision change with the same label, reinstallation with the same stable name, bulk changes, receiver restart, dropped notifications, an expired change log, removal and re-addition under focus and an unrelated metadata change. Include an explicit update between a correct query and admission. A process, a window, an open document and foreground focus are separate from installation. The catalogue cannot supply that authority.

Evaluate six independent child processes per block.

1. **Fresh** reads every descriptor for every lookup.
2. **Startup** uses one compact indexed catalogue and never refreshes.
3. **Periodic** refreshes after six lookups and at an accelerated 200 ms interval during measured idle.
4. **Watch** consumes actual permitted file notifications and refreshes changed entries. Include a known subscription gap. Record the whole notification stream and bounded delivery window. No prompt may be credited with the answer key.
5. **Journal** reads the cooperating generation on each lookup, fetches changes by identity, and rebuilds from the directory after any gap or provider incarnation change.
6. **Direct** asks that same cooperating publisher for its current exact candidates in a consistent database read. This gives a cost bound under additional provider capabilities, not evidence that every OS has this service.

No method receives answers, task labels or future events. Keep catalogue entries in a temporary on-disk SQLite index when persisted. Measure its size and the provider size separately. Also compare the size and startup cost of retaining a wholly synthetic changing tree and a compact entry-only index. Each generated tree includes a recognizable ephemeral marker. Check which index would retain it. Do not collect any real labels, windows or app paths.

## Score

Capture the catalogue's initial answer before checking the provider. Unique member and version permit one candidate, multiple members require one question, none returns unavailable. Record exact candidate sets, wrong candidates including any guess, false negatives, missing and unnecessary questions, mismatched version, recovered coverage, reads and writes. Independently check each proposed unique answer against both the same app/version and the final complete membership. The second comparison permits rejection only. A new duplicate must be detected even if the first provider remains unchanged. All proposals and admission checks are read-only synthetic comparisons.

Measure child process creation through first query separately from subsequent queries. Capture wall and CPU time, peak RSS, number and type of descriptor reads and persistent bytes. Include measured quiet time with live event processing and an accelerated periodic arm. Do not extrapolate that rate to battery life. Exclude the producer and witness from worker CPU and discoverability. Include construction of any index used. Count the publisher's mirror and update costs separately. All timings include local kernel caches. No claim about a device, actual app coverage, notifications across logins, commercial performance or safe launching follows.
