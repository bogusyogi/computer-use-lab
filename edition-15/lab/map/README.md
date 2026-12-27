# Reproduce Edition 9

Use the extracted folder as shipped for inspection. In a **separate copy** run the following from the root. Live runners write fresh outputs in that copy. Leave assertions enabled.

```sh
python3 -B lab/map/check.py
python3 -B lab/map/catalog.py
python3 -B -m unittest discover -s tests -v
```

These check the recordings, the SQLite replay and offline policy examples. The native commands below require the [Linux lab environment](../native/README.md) including private Xorg, xfwm4, GIO, X11 tools, Mousepad, system Python with PyGObject and an unprivileged disposable account. They run in different temporary sessions. The first starts pairs of editors with D-Bus application registration disabled. The second permits registration inside its private bus. Neither touches an existing open editor.

```sh
/usr/bin/python3 -B lab/native/run.py --map-test --output lab/map/native.json
/usr/bin/python3 -B lab/native/run.py --commands --output lab/map/actions.json
```

The selected projection excludes titles, document values and arbitrary text. It captures control names in a sterile editor only. Real applications can include private entries in control names. Filter them before collection. Initial X11 staging normalizes empty window IDs. Event totals, handles and timing vary. Three named modes are measured once per pair.

For the remaining studies, use Python 3.12, scikit-learn 1.8, Playwright 1.62, Pillow 13 and Chromium 156 on PATH. Run from the root of that copy.

```sh
cd lab/map
python3 -B search.py
python3 -B graph.py
python3 -B rehearse.py
python3 -B challenge.py
python3 -B marker.py
python3 -B check.py
```

- `graph.py` trains two tiny local models in separate subprocesses, learns paths through a disposable page and compares routes. The browser action uses a role locator, DOM focus and Enter. It is a synthetic web control experiment. The device already knows the intended class and rejects conflicting proposals.
- `rehearse.py` and `challenge.py` use learned paths in `graph.json`. Their effect oracle is part of the test harness. All changes are in memory. No external delivery is possible in these fixtures.
- `marker.py` uses actual screenshot crops of generated color blocks and real Chromium mouse events. Browser-internal acquisition extent is unknown.
- `search.py` scores titles rather than individual handles. Ties sort by label. The no-match cases measure candidate overproduction. Precomputed vectors cover only this benchmark vocabulary. The bundled `vectors.json` contains 302 word vectors from [wink-embeddings-sg-100d 1.1.0](https://registry.npmjs.org/wink-embeddings-sg-100d/-/wink-embeddings-sg-100d-1.1.0.tgz). See [upstream license](LICENSE) and [GloVe acknowledgment](ACKNOWLEDGEMENT.md). Those notices apply to the vector material. To regenerate the subset, supply the unpacked upstream JSON as the only search script argument.
- `catalog.py` tests metadata persistence and invalidation on a temporary SQLite database, using recorded fixture labels. It does not run a daemon. `check.py` checks recorded counts and relationships. Passing cannot authenticate observations or qualify a platform.

See [the separate findings](../../15-frontiers.md) and [application map](../../13-application-map.md).

