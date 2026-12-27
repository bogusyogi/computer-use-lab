#!/bin/bash
set -eu
app=$(realpath "$1")
plugin=$(realpath "$2")/binding.so
args=(--ro-bind / / --dev /dev --tmpfs /tmp --tmpfs /usr/share --bind "$PWD" "$PWD")
for x in /usr/share/{X11,dbus-1,locale,fonts,icons,themes,mime,glib-2.0,xml,fontconfig,xfwm4,xfce4,applications,pixmaps,gtk-3.0,defaults,at-spi2,drirc.d,libdrm}; do
 if test -d "$x";then args+=(--ro-bind "$x" "$x");fi
done
bwrap "${args[@]}" --ro-bind "$app/usr/share/geany" /usr/share/geany --ro-bind "$app" /tmp/lab-geany --ro-bind "$plugin" /tmp/binding.so -- /usr/bin/python3 -B ../native/run.py --study12 "$3" --output "$3.json"

