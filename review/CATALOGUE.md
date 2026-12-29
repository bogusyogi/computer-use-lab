# What to keep between app launches

[Status](STATUS.md) · [Earlier Windows and Mac observations](MAP-COST.md) · [Plan](../field/catalog/PLAN.md) · [Timings and counts](../field/catalog/results.json) · [Raw files at 0941cea](https://github.com/bogusyogi/computer-use-lab/tree/0941cea6ef65341c46fb648bd5ddb79cc9c5ae01/field/catalog)

**Cache capabilities. Recheck the complete set of possible handlers when exclusivity matters.** A new program can create a tie without changing the app picked yesterday. The last check also needs the user's scope and current foreground permission. A launch or action requires its own evidence. No app was launched in these experiments.

## What actually ran

The outside producer generated isolated desktop-entry files in a disposable directory. Linux GIO parsed the entries and watched that directory. The clients saw the requested fictional MIME capability. A private SQLite publisher recorded the same changes plus an incarnation and bounded change log. Only two readers could query it. An independently generated [Python reference](../field/catalog/schedule.json) was compared with the publisher for every observation.

Two sizes × six balanced blocks × six routes × 36 queries gave **2,592 decisions** in 72 processes. Each size and route has 216 queries, covering 132 single choices, 36 ties and 48 absences. These are repeated fault schedules, with four known notification gaps every 36 turns. A unique ID with the wrong version is wrong. An unserved request and a needless question have separate counts. The foreground change is a simulated epoch change in the outside witness. The reader runs no external command. The host never resided in the user's session.

| Route | Exact set / 216 at 32 | Exact set / 216 at 512 | Wrong unique proposals at 512 | False absence | Extra asks | Correct admissions / 114 |
|---|---:|---:|---:|---:|---:|---:|
| Read every entry | 216 | 216 | 0 | 0 | 0 | 108 |
| One scan on startup | 42 | 42 | 156 | 6 | 12 | 18 |
| Periodic scan | 72 | 72 | 108 | 12 | 18 | 24 |
| Notifications | 168 | 164 | 50 | 0 | 2 | 92 |
| Generation and journal | 216 | 216 | 0 | 0 | 0 | 108 |
| Direct typed provider | 216 | 216 | 0 | 0 | 0 | 108 |

The last four columns use 512 entries. Only the first two describe complete sets. For example, a stale cache can still produce an appropriate request for clarification with the wrong alternatives. The observer compares the proposal to membership immediately before admission, independently of the read. The final denominator is 114 live singletons with unchanged focus. Six of those replaced a previously correct revision during the gap and should be reacquired. The full check only withholds in this study.

- Twelve per size of the 24 now-incorrect original fresh proposals would still have passed a check of the selected package and revision alone. Six followed a focus switch. The other six gained a second valid handler. Under notifications, checking that package **and** focus would have missed 24 such competitors at 512 entries. The complete membership check is additional information from the outside fixture.
- Eight of 36 query positions per block showed consequences of the simulated gaps for both sizes. Four further observations at 512 mismatched on active monitoring. The watch reader drained pending changes without waiting for future delivery. These data describe precisely that timing policy. They are not claims about an inherent GIO event loss rate.
- The journal reader rebuilt twice per process due to a truncated log and a publisher restart. It opened 1,557 descriptors at 512 entries against 18,485 for fresh. This experiment assumes publication has settled while the client reads. It provides no atomic guarantee across a database and a mutable file tree.

## Resource cost

The [host](../field/catalog/raw/host.json) ran Linux x86-64, Python 3.13.5, GLib 2.84.4 and SQLite 3.46.1. At 512 entries each row has six cold starts and 210 warm lookups. Times are milliseconds. Cold starts before process creation, includes setup and ends at the first decision. CPU is client process time. Warm excludes the first decision. Every reader imports the same parser stack, including the direct provider client. The idle interval uses a 930 ms GLib event loop. The accelerated periodic arm reparses on a 200 ms timer during idle and every six lookups in the active sequence.

| Method | Cold median wall / CPU | Warm wall p50 / p95 | Warm CPU p50 | Idle CPU p50 | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Fresh | 184.74 / 184.32 | 34.36 / 61.74 | 34.32 | 1.94 | 22.73 |
| Startup | 208.45 / 199.37 | 0.08 / 0.20 | 0.08 | 1.23 | 22.60 |
| Periodic | 175.47 / 169.35 | 0.09 / 49.82 | 0.09 | 187.02 | 22.69 |
| Watch | 198.51 / 187.99 | 3.42 / 11.46 | 1.52 | 1.89 | 22.89 |
| Journal | 199.75 / 185.91 | 5.04 / 45.75 | 1.99 | 7.99 | 23.27 |
| Direct | 122.56 / 122.02 | 0.09 / 0.39 | 0.09 | 2.01 | 21.55 |

The direct source has work of its own. The median 512-entry publisher setup took 32.16 ms and its changes cost another 129.24 ms per 36 requests beyond writing files. It retained 45,056 bytes. These charges apply to deploying a cooperating publisher, separate from the client columns. At 32 entries a full parse took 2.35 ms warm versus 3.87 ms for the journal. A full scan can make sense for small collections. The isolated idle window is far too short to infer power use.

**Memory correction.** The original resource high-water values in [the raw records](../field/catalog/raw/b1-512-watch.json) tracked the launcher's earlier peak. The [diagnostic](../field/catalog/MEMORY.md) and [six controls](../field/catalog/memory/control.json) reproduce the effect. A normal child reported 11,860–11,864 KiB process-local VmHWM even as the inherited resource figure reached 44,640 KiB and stayed there after the parent released its allocation. The table uses the maximum child VmHWM in a [separate three-block measurement](../field/catalog/runtime.json), 36 fresh processes observed at 37 points apiece with 1,296 associated choices. Warm timing and accuracy come from the original six blocks. The memory samples are not additional main trials.

**Storage.** With 512 entries each compact SQLite index used 36,864 bytes. Saving a synthetic 80-control tree per app used 4,235,264 bytes. Median construction rose from 42.94 to 217.89 ms. All six larger snapshots retained the transient marker. No compact one did. At 32 entries the sizes were 12,288 and 278,528 bytes. This tests the specified illustrative JSON shape, without compression, deduplication, encryption, process scans or real application data. It cannot price an arbitrary AX tree.

## When the operating system has no change journal

[Follow-up plan](../field/catalog/VERIFY.md) · [44-step reference](../field/catalog/twice.json) · [Detailed totals](../field/catalog/directory.json) · [First raw trace](../field/catalog/two/b0-512-digest.json)

Four strategies × two sizes × six blocks × 44 paired observations gave **2,112 additional proposals and 2,112 rechecks**. Eight new cases include an in-place installer update and a same-length change that retained its previous modification time. No publisher exists during the client execution. A simulated admission requires identical unique answers at both reads and unchanged focus. The outside scorer requires agreement with both true states. The directory is stable during each read.

| Strategy at 512 entries | Exact first / 264 | Exact second / 264 | Valid admissions / 132 | False admissions | Warm first / second median wall ms | First / second median CPU ms |
|---|---:|---:|---:|---:|---:|---:|
| Parse every descriptor | 264 | 264 | 132 | 0 | 36.83 / 35.89 | 36.67 / 35.88 |
| Check root modification time | 234 | 234 | 108 | 12 | 33.76 / 0.08 | 31.10 / 0.08 |
| File identity, size and mtime | 258 | 258 | 126 | 6 | 11.07 / 6.42 | 8.26 / 6.34 |
| Compare descriptor contents | 264 | 264 | 132 | 0 | 15.77 / 11.64 | 13.05 / 11.41 |

At 32 entries the counts were identical. Full parsing took 2.06 / 1.85 ms versus 4.93 / 0.81 ms for content comparison. The first median excludes the six cold queries. The second includes all 264 rechecks. At 512 entries content comparison parsed only 549 changed or initial descriptors in a run, yet still opened files 45,715 times and read 5,816,183 bytes for comparison. The primary gain here was avoiding reparsing. Both metadata readers could agree twice on the same stale answer. A full recheck before release still leaves a race if the target subsequently changes. No direct provider guarantee follows.

**Implementation choice.** Prefer a current handler query from the owning OS or app. With a versioned publisher, reconcile gaps and compare the complete binding at use. A file-backed catalogue can compare content over its permitted roots when the cost is justified. Make the choice by size and churn. Keep unverified cache hits as hints. Scope this decision to the configured profile. Actual OS precedence, desktop localization, masking, user overrides, native permissions and the cost of scanning thousands of apps are outstanding.

## Reproduce

The [six-route version](https://github.com/bogusyogi/computer-use-lab/tree/fba27baec5f3339cf340f87723d97e085d2b7d4d/field/catalog) preceded the extra memory observer. Its optional callback is inactive in the normal run. The [two-read version](https://github.com/bogusyogi/computer-use-lab/tree/236a64aadd7667cbffc4ae7cd23fdf1b441ba53e/field/catalog) preceded the second measurements. The first block uses Python and saved receipts only. All cost distributions store count, lower median, nearest-rank p95 and maximum. Timing units are nanoseconds, memory samples KiB and file sizes bytes. The final field in the memory trace is the diagnostic inherited resource value.

```sh
set -eu
d=field/catalog
python3 -B "$d/score.py" "$d/raw" | cmp - "$d/results.json"
python3 -B "$d/memory.py" "$d/memory" --check | cmp - "$d/runtime.json"
python3 -B "$d/verify_directory.py" --freeze | cmp - "$d/twice.json"
python3 -B "$d/check_directory.py" "$d/two" | cmp - "$d/directory.json"
```

Fresh runs need Linux, procfs, Python with PyGObject, a writable fixture directory and the inert executable named by the test declarations. No client calls the advertised executable. This tests a simple handler policy restricted to the generated directory. Idle intervals, timings, memory and event arrivals are observations. Recomputing them need not reproduce each count or byte of the raw logs.

```sh
set -eu
d=field/catalog
out=$(mktemp -d)
/usr/bin/python3 -B "$d/cases.py" "$out/schedule.json"
cmp "$out/schedule.json" "$d/schedule.json"
/usr/bin/python3 -B "$d/run.py" "$out/raw"
/usr/bin/python3 -B "$d/score.py" "$out/raw" > "$out/results.json"
/usr/bin/python3 -B "$d/memory.py" "$out/memory"
/usr/bin/python3 -B "$d/memory.py" "$out/memory" --check > "$out/runtime.json"
/usr/bin/python3 -B "$d/verify_directory.py" "$out/two"
/usr/bin/python3 -B "$d/check_directory.py" "$out/two" > "$out/directory.json"
```
