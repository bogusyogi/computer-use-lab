#!/bin/bash
# Create a disposable resource tree for locally extracted Debian packages.
set -eu
qt=$(realpath "$1")
gtk=$(realpath "$2")
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
loc="$temp/locale"
mkdir "$loc"
for lang in de es fr it pl ru ar ja ko pt_BR zh_CN tr cs uk nl sv fi; do
 for root in /usr "$qt/usr" "$gtk/usr";do
   if test -d "$root/share/locale/$lang";then
     cp -a "$root/share/locale/$lang" "$loc/"
   fi
 done
done
a=(--ro-bind / / --dev /dev --tmpfs /tmp --ro-bind "$qt" /tmp/qt --ro-bind "$gtk" /tmp/gtk --tmpfs /usr/share --bind "$PWD" "$PWD")
for dir in /usr/share/*;do
 test -d "$dir" || continue
 case "$dir" in /usr/share/locale|/usr/share/geany|/usr/share/pluma|/usr/share/featherpad)continue;; esac
 a+=(--ro-bind "$dir" "$dir")
done
a+=(--ro-bind "$loc" /usr/share/locale --ro-bind "$gtk/usr/share/geany" /usr/share/geany)
for name in pluma featherpad;do a+=(--ro-bind "$qt/usr/share/$name" "/usr/share/$name");done
bwrap "${a[@]}" -- /usr/bin/python3 -B ../native/run.py --study12 "extended-$3" --output "$3.json"

