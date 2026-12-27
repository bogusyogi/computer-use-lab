# Reproduce and audit

Run from the extracted folder with normal Python assertions enabled. Inspect scripts before live use. Keep the original folder intact. Use a fresh disposable copy for any rebuild or experiment.

## Offline first

```sh
python3 -B verify_handoff.py
python3 -B -m unittest discover -s tests
python3 -B lab/extended/predict.py Speichern Guardar
```

The first command uses the standard library and checks the current manifest, the two Edition 12 manifests, selected observations and the paired trace audit. The second needs jsonschema 4.18 or newer. Edition 13 has 167 tests, 115 of them from Edition 12. The one editor test is skipped unless CU_NVIM or `nvim` is version 0.10 or later. The last needs NumPy and scikit-learn, recorded at 2.3.5 and 1.8.0. It loads classifier.npz without pickle. It ranks individual labels, without the benchmark’s candidate set or abstention rule. See lab/extended/rank.py for that rule. Loading needs no training. Reconstructing from recover.py requires the original Debian catalogs, Geany and Qt package trees and matching inventory hashes.

Build the HTML and generated examples with Python 3.12, PyYAML, jsonschema and Pandoc 3 using `python3 -B tools/render.py`. Check for differences before replacing generated files. Keep supplements separate from generated output.

## Edition 15

GitHub Actions ran everything, on disposable machines. The setup is in `supplement/edition15-ci`: `setup-linux.sh` installs the recorded versions, and each workflow file holds the exact commands.

```sh
python3 -B -m unittest discover -s tests
cd lab/durable
python3 -B review15.py r.json my-cohort 20 1000
python3 -B shards.py clickload.py cl.json 4 my-cohort 1200
cd ../.. && python3 -B lab/durable/rejudge.py
```

On a disposable Windows guest: `python -X utf8 -B lab/stock/study.py n.json my-cohort notepad 5` and `python -X utf8 -B lab/windows/rows.py rows.json my-cohort 10`. On a disposable Mac: `python -B lab/stock/study.py t.json my-cohort textedit 3`. **The last two kinds close Notepad or TextEdit without saving. Never run them on a computer in use.**

## Edition 14

Offline: `python3 -B -m unittest discover -s tests`. Storage tests need root, tmpfs and gcc. Geany receiver tests need Geany, an unprivileged user and a private Xorg. Skipped tests say why.

Live studies, as an unprivileged user, from `lab/durable`. Each script's first lines give its arguments. Geany needs geany, geany-common, libjson-glib-dev and pkg-config, and Neovim 0.10 or later.

```sh
python3 -B shards.py scenarios.py s.json 5 3
python3 -B shards.py live14.py l.json 2 browser 3
python3 -B shards.py save_study.py n.json 3
python3 -B shards.py geany_study.py g.json 2 my-cohort
python3 -B shards.py restart.py m.json 4 browser 3
python3 -B late_checks.py c.json my-cohort 20
python3 -B window.py w.json my-cohort browser
python3 -B shards.py clickwait.py k.json 4 my-cohort 1600
python3 -B perf.py p.json my-cohort
```

`storage_study.py OUTPUT COHORT 3` mounts small tmpfs volumes and needs root on a disposable machine.

## Edition 13

Offline, with jsonschema only:

```sh
python3 -B examples/durable_demo.py
python3 -B lab/durable/audit.py lab/durable/recorded/campaign
```

Live, as an unprivileged user on a disposable Linux machine. The recorded run used Ubuntu 24.04 with the versions in lab/durable/recorded/environment.json. Install Playwright with Chromium, Neovim 0.10 or later, xserver-xorg-core, xserver-xorg-video-dummy, xfwm4, at-spi2-core, python3-gi, GTK 3 introspection, dbus-x11, xauth and x11-utils. Neovim 0.9 lacks an interface the receiver uses. Then set the paths and use a new name for every output:

```sh
export CU_CHROMIUM=/path/to/chromium CU_NVIM=/path/to/nvim CU_GI_PYTHON=/usr/bin/python3
cd lab/durable
python3 -B shards.py original.py original.json 4
python3 -B shards.py scenarios.py scenarios.json 5 3
python3 -B shards.py save_study.py save.json 5
python3 -B shards.py restart.py restart-browser.json 4 browser 3
python3 -B shards.py restart.py restart-gtk.json 2 gtk 3
python3 -B campaign.py freeze new-run
python3 -B campaign.py run new-run 4
```

The number after each output is how many processes run in parallel. The kill matrices took about 6 minutes together on four cores, and the campaign about 2. Read held writes at any time with `python3 -B attention.py STORE`. Run `cd ../..` before the commands below.

The language study needs Mousepad, its message catalogs and the 25 locales named in lab/languages/study.py. Some container images strip the catalogs when packages are installed. Extract them from the package if so. Run `python3 -B lab/languages/study.py new.json`, then `python3 -B lab/languages/score.py new.json scores.json`. The inventory study is `python3 -B lab/inventory/study.py new.json`. The reader check is `python3 -B tools/check_reader.py new.json`.

## Optional live work on an isolated Debian 13 x86-64 host

- Chart profile — Python 3.12, Playwright 1.62.0, system Chromium at /usr/bin/chromium, jsonschema, Node 24 and Python mcp 1.30.0. Use `python3 -B lab/device/play.py fresh-device.json`. It needs a new output filename, local sockets and a working headless browser.
- Paired campaign — see lab/paired/recorded/manifest.json, tests/Reliability.md and lab/native/README.md. Install native prerequisites including system Python GI with GTK 3, Xorg dummy driver, xfwm4 and AT-SPI. In lab/paired use `python3 -B campaign.py freeze new-run` then `python3 -B campaign.py run new-run`. Use another fresh folder for smoke tests. Keep every failure.
- Native trials — use only private unprivileged sessions. The launcher creates a private display and bus. From lab/extended the generic command is `/usr/bin/python3 -B ../native/run.py --study12 extended-journey --output new-journey.json`. The journey also requires loopback and Chromium. Never attach these experiments to a personal desktop.
- Additional editors — follow lab/blind/README.md for the Geany package tree. supplement/debian-packages.sha256 lists the extra Debian packages used for headers and the Qt, Pluma and Neovim experiments. Verify releases against official signed metadata before extraction. Merge extracted files in a separate prefix and compile its GLib schemas. In lab/extended the matrix.sh arguments are the extra prefix, Geany prefix and trial name such as holdouts or wordcheck. qt.sh takes the extra prefix and trial name such as recipients-repeat. These wrappers require bubblewrap, write named recordings and need the listed locales. The FeatherPad lookup uses Qt 5 lconvert.
- In lab/subject, compile.sh takes the extra prefix, Geany prefix and existing output directory. geany.sh takes the Geany prefix, compiled plug-in directory and study name geany. Never install the test plug-in. buffer.py takes the extra prefix and a new output filename. The Mousepad study uses `/usr/bin/python3 -B ../native/run.py --study12 tabs --output new-tabs.json`.

The live instructions summarize the recorded environment. They are not a clean-machine installer. Raw study results, including unexpected effects, are the baseline. The checksum lists detect changes within this package and do not authenticate an external source.
