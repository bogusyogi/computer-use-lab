# Reproducing the transfer challenge

Use a disposable, unprivileged Debian 13 x86-64 environment. Use the [native lab prerequisites](../native/README.md), including xfwm4, XTest, xprop, system Python with GI and bubblewrap with usable mount namespaces. Each study uses a private display, private temporary documents, separate bus and temporary home. The shortcut arm intentionally sends input after a focus change. Never run its component functions against an interactive session.

In a fresh copy of this folder create a directory named `packages`. Obtain the following from the [Debian archive](https://deb.debian.org/debian/pool/main/). The recorded checksums are in [packages.sha256](packages.sha256). Verify packages against trusted Debian release metadata before use. Do not install a downgrade over your system editor.

| Archive path relative to main | Local name | Extract with dpkg-deb -x into |
|---|---|---|
| g/geany/geany_2.0-2_amd64.deb | unchanged | packages/apps |
| g/geany/geany-common_2.0-2_all.deb | unchanged | packages/apps |
| l/l3afpad/l3afpad_0.8.18.1.11-4_amd64.deb | unchanged | packages/apps |
| m/mousepad/mousepad_0.5.10-2_amd64.deb | mousepad.deb | packages/old |
| m/mousepad/libmousepad0_0.5.10-2_amd64.deb | libmousepad.deb | packages/old |

```sh
glib-compile-schemas packages/old/usr/share/glib-2.0/schemas
sha256sum -c frozen.sha256
/usr/bin/python3 -B ../native/run.py --blind packages --output runs.json
bash geany.sh packages
bash race.sh packages
```

These commands replace the recordings in the working copy. `setup.py` is the original harness retained for comparison. It is never called by the launcher. `trial.py` reads the first active-window identifier only. `geany_check.py` differs only in selecting the one app whose resources needed a separate mount. The shell wrappers mount Geany's extracted resource folder at its expected path inside a private namespace. They also create an empty temporary filesystem for the display. They assume the current directory is writable. GTK emitted icon and accessibility warnings during these tests. The independent file checks determine the result.

For the SDK run, use a virtual environment with `mcp==1.30.0` from PyPI, then run `python3 -B sdk_probe.py` here. It drives the unchanged Edition 10 tool projection through a subprocess. The protocol negotiated in this run was 2025-06-18. The SDK starts its own copy of the disposable session via the same launcher. No credential or remote endpoint is needed.

The results are specific to the recorded images, English UI, test documents, keyboard layout and three trials per case. No coverage estimate for all installed programs follows.

