# Computer Use Lab

**For a visual walkthrough**, extract the directory and open [review/guide.html](review/guide.html) locally. Select each saved observation under “Explore a job”. The page contains the whole design, including the system diagram, the evidence behind the policy and the limits of the studies. It runs without a server, remote assets or JavaScript. Source links point to the corresponding local Markdown, JSON and code.

**For implementation**, start with [Status](review/STATUS.md), [Design](review/DESIGN.md) and [the current register](review/TRACKER.md). Use [the service guide](journey/README.md), [the report contract](review/REPORT-VIEW.md), [the client example](review/READER.md) and [native draft evidence](review/DRAFTS.md) for the working subset. The [historical handoff](review/STATUS-ee88617.md) and [initial comparison](review/Report.md) describe earlier checkpoints.

**For verification**, from this directory with Python 3.12 and assertions enabled, run the following separately. The first command checks the extracted portable bundle. In a full checkout without a bundle manifest, start at the second command.

~~~sh
python3 -B review/pack.py --verify
python3 -S -B review/receipts.py
python3 -B field/offline.py
python3 -B field/pointing/verify_models.py
python3 -B field/visits/check.py test
python3 -B review/tables.py
~~~

The [receipt check](review/receipts.py) runs 34 checks using Python 3.12 without site packages. It regrades archived outcomes without starting models or apps. The [evidence guide](review/BOUNDARIES.md) distinguishes portable checks from full experiments. The main suite contains 40 offline programs. The pointing check recounts archived predictions. Compare the last command's output with [the original table](review/TABLES.md). Optional checks need [jsonschema and Node](review/READER.md). Rebuild the HTML from the Markdown with `python3 -B review/guide.py` using Pandoc. The source files and expected results in the ZIP are byte-matched to the commit identified by its generated SOURCE.md. The package manifest checks accidental changes. The pinned repository is the reference for provenance.

## What is in scope

The portable snapshot contains the current design, executable lab service, scoped source, tests and public fixture records. It excludes sealed evaluation data, private handoff material, raw audio, credentials, model weights, external runtime dependencies, workflows, installers and unrelated branches. See the pinned repository for other historical experiments. The shipping libraries are separate. A lab patch cannot establish production behavior.

Use the listed offline checks for a local review. Some historical programs can manipulate an entire desktop, launch browsers, type, write files or close applications. Never run those on a personal desktop. Qualification needs a dedicated, permissioned test target and the prerequisites in the register. Neither a new model download nor an application run is part of the offline checks.
