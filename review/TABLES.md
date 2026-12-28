# What each result covers

Made by `review/tables.py` from the raw rows. Read this before any other table here. Different rows measure different things and must not be added up.

| Result | What was joined together | Versions | Count | Still fails or missing |
|---|---|---|---|---|
| TextEdit with two tabs, right file: writing the caller's text to the named file | One step. Replaces the file through the system's coordinated write; it does not save the draft in TextEdit | macOS 15.8.3, Intel | 30 of 30 | saving a live draft; not in the full job |
| The same: asking the system to read the named file, which makes TextEdit save its own draft | One step. Saves the live draft | macOS 15.8.3, Intel | 30 of 30 | not in the full job |
| The same: checking the window first (control) | One step | macOS 15.8.3, Intel | 19 of 30 | wrong document 11 |
| TextEdit with two tabs, right file: writing the caller's text to the named file | One step. Replaces the file through the system's coordinated write; it does not save the draft in TextEdit | macOS 27.0.1, M6, one machine | 20 of 20 | saving a live draft; not in the full job |
| The same: asking the system to read the named file, which makes TextEdit save its own draft | One step. Saves the live draft | macOS 27.0.1, M6, one machine | 20 of 20 | not in the full job |
| The same: checking the window first (control) | One step | macOS 27.0.1, M6, one machine | 9 of 20 | wrong document 11 |
| Browser guard, page changes at one of 16 set delays | One press on a test page | RightKit 73e65420 with this repository's patches; Chrome 159, Linux | 2400 timing tries: once 2400 | not an estimate for real sites |
| Browser guard, every other case | One press on a test page | RightKit 73e65420 with this repository's patches; Chrome 159, Linux | 260 tries, 13 cases: held 220, once 40 | a change that shows nowhere; saying "held" after an effect began (repaired since, being rerun) |
| The joined job, no crash, Windows | Browser page, desktop app and two documents, one process, first browser guard | RightKit 73e65420 with this repository's patches; Windows Server 2022 | completed 100 of 160, wrong effects 0 | 60 stopped partway, Archive already done in 20 |
| The joined job, no crash, Mac | Browser page, desktop app and two documents, one process, first browser guard | RightKit 73e65420 with this repository's patches; macOS 15, Intel | completed 40 of 64, wrong effects 0 | 24 stopped partway, Archive already done in 8 |
| The job killed and resumed | Desktop app and Notepad. No browser, no naming of the file | RightKit 73e65420 with this repository's patches; Windows Server 2022 | finished 165, stopped_and_says_where 30 of 195 | stopped before Archive 15, after it 15 |
| The job killed and resumed without its record (control) | Desktop app and Notepad. No browser, no naming of the file | RightKit 73e65420 with this repository's patches; Windows Server 2022 | finished 75, archived_twice 120 of 195 | stopped before Archive 0, after it 0 |
| NOCA | One press at a time, its Windows controller alone | NOCA 0.0.2, Windows Server 2022 | once 75, wrong_target 45, pressed_without_warning 15, says_unproven 15, twice 15 of 165 | restore, governance, cost, Mac and Linux not tried |
| The common journey, script caller | Service, browser page and a text file, with 16 cases, crashes included | playwright 1.63.0, Chrome 159, Linux | as wanted 96 of 96 | no desktop app, Mac or Windows. Control without the record: wrong in 36 of 96 |
| The common journey, voice caller | Service, browser page and a text file, with 16 cases, crashes included | playwright 1.63.0, Chrome 159, Linux | as wanted 96 of 96 | no desktop app, Mac or Windows. Control without the record: wrong in 36 of 96 |
