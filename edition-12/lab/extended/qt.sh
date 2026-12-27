#!/bin/bash
set -eu
prefix=$(realpath "$1")
bwrap --ro-bind / / --dev /dev --tmpfs /tmp --bind "$PWD" "$PWD" --ro-bind "$prefix" /tmp/qt -- /usr/bin/python3 -B ../native/run.py --study12 "extended-$2" --output "$2.json"
