# State of the work

`edition-12/` is the untouched original and must stay byte-identical. `edition-13/` is the finished working copy. The deliverable is `dist/Computer-Use-Edition-13.zip`, built with `python3 -B edition-13/tools/package.py dist/Computer-Use-Edition-13.zip`.

Read `edition-13/START-HERE.md`, then `20-restart.md`, `Verification.md` and `NEXT.md`. Failed, blocked and not-run checks are listed in `Verification.md` and `lab/durable/recorded/blocked.json`.

`exploratory-printed.txt` is the only remnant of an early run on another machine. It covers 2 of 6 shards, predates the current code and must not be cited.

The branch `claude/edition-13-final` adds `edition-13/ERRATA.md`, the restored `e40d376a` campaign and two items in NEXT.md. Code, chapter 20 and the reader are the same as at `f645308e`.
