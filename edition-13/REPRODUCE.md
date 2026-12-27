# Reproduce and audit

Run from the extracted folder with normal Python assertions enabled. Inspect scripts before live use. Keep the original folder intact. Use a fresh disposable copy for any rebuild or experiment.

## Offline first

```sh
python3 -B verify_handoff.py
python3 -B -m unittest discover -s tests
python3 -B lab/extended/predict.py Speichern Guardar
```

The first command uses the standard library and checks both manifests, selected observations and the paired trace audit. The second needs jsonschema 4.18 or newer. The recorded suite has 115 tests. The last needs NumPy and scikit-learn, recorded at 2.3.5 and 1.8.0. It loads classifier.npz without pickle. It ranks individual labels, without the benchmark’s candidate set or abstention rule. See lab/extended/rank.py for that rule. Loading needs no training. Reconstructing from recover.py requires the original Debian catalogs, Geany and Qt package trees and matching inventory hashes.

Build the HTML and generated examples with Python 3.12, PyYAML, jsonschema and Pandoc 3 using `python3 -B tools/render.py`. Check for differences before replacing generated files. Keep supplements separate from generated output.

## Optional live work on an isolated Debian 13 x86-64 host

- Chart profile — Python 3.12, Playwright 1.62.0, system Chromium at /usr/bin/chromium, jsonschema, Node 24 and Python mcp 1.30.0. Use `python3 -B lab/device/play.py fresh-device.json`. It needs a new output filename, local sockets and a working headless browser.
- Paired campaign — see lab/paired/recorded/manifest.json, tests/Reliability.md and lab/native/README.md. Install native prerequisites including system Python GI with GTK 3, Xorg dummy driver, xfwm4 and AT-SPI. In lab/paired use `python3 -B campaign.py freeze new-run` then `python3 -B campaign.py run new-run`. Use another fresh folder for smoke tests. Keep every failure.
- Native trials — use only private unprivileged sessions. The launcher creates a private display and bus. From lab/extended the generic command is `/usr/bin/python3 -B ../native/run.py --study12 extended-journey --output new-journey.json`. The journey also requires loopback and Chromium. Never attach these experiments to a personal desktop.
- Additional editors — follow lab/blind/README.md for the Geany package tree. supplement/debian-packages.sha256 lists the extra Debian packages used for headers and the Qt, Pluma and Neovim experiments. Verify releases against official signed metadata before extraction. Merge extracted files in a separate prefix and compile its GLib schemas. In lab/extended the matrix.sh arguments are the extra prefix, Geany prefix and trial name such as holdouts or wordcheck. qt.sh takes the extra prefix and trial name such as recipients-repeat. These wrappers require bubblewrap, write named recordings and need the listed locales. The FeatherPad lookup uses Qt 5 lconvert.
- In lab/subject, compile.sh takes the extra prefix, Geany prefix and existing output directory. geany.sh takes the Geany prefix, compiled plug-in directory and study name geany. Never install the test plug-in. buffer.py takes the extra prefix and a new output filename. The Mousepad study uses `/usr/bin/python3 -B ../native/run.py --study12 tabs --output new-tabs.json`.

The live instructions summarize the recorded environment. They are not a clean-machine installer. Raw study results, including unexpected effects, are the baseline. The checksum lists detect changes within this package and do not authenticate an external source.
