# Work in progress · toward Edition 13

Folders: `edition-12/` is the untouched original and must stay byte-identical. `edition-13/` is the working copy. So far its only addition is `lab/durable/`.

## Verified so far (local, before testing moved to the cloud)
- Original ZIP SHA-256 cd79f06e7c7b42d9dfc122762a14c3567713de9c706b13a691e3e4f87310bbe0. Both manifests match (244 and 226). verify_handoff.py passed, 115/115 tests passed on Python 3.12, predictor ran.
- lab/durable/ holds a durable Protocol 3 device: ledger.py, device.py, link.py, drivers.py, receiver.html, runner.py, weakened.py (negative controls), harness.py, restart.py.
- One EXPLORATORY kill-matrix pass, 1 repeat, 6 shards, Debian 13 arm64 VM, Chromium 156. Only printed summaries survive in exploratory-printed.txt. The raw rows were not retrieved. Do not pool or cite this as a main trial. The printed output was truncated, so these totals cover ONLY 2 of the 6 shards (80 of 240 trials):

    2 shards
    guarded {'verified': 9, 'held_uncertain': 2, 'not_sent': 5} 16
    request_only {'duplicate': 8, 'not_sent': 6, 'unrecorded_effect': 2} 16
    quiet_release {'duplicate': 8, 'not_sent': 5, 'unrecorded_effect': 3} 16
    forget_stop {'verified': 11, 'held_uncertain': 2, 'after_stop': 3} 16
    amnesia {'verified': 4, 'duplicate': 7, 'after_stop': 5} 16

## Not run or not finished
- Failing restart case recorded against the ORIGINAL lab/device/device.py. By reading, a restart on its existing store fails at "create table slot", and a fresh store forgets the spend. Prove it by running.
- drivers.Editor needs an editor.lua receiver (look, save, settle, verify) that does not exist yet. drivers.Counter needs a host bridge offering look and press. Neither class has run.
- No unit tests, durable campaign, stalled-driver stop, principal or second-process tests yet. No oracle review.
- Check why weakened variants report unrecorded_effect and after_stop, and that each control removes exactly one guard.
- Milestones 2 to 5, chapter 20, reader rebuild, manifests and the final ZIP.
