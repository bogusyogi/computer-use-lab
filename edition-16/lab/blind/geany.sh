#!/bin/bash
set -eu
prefix=$(realpath "$1")
args=(--ro-bind / / --dev /dev --tmpfs /tmp --tmpfs /usr/share --bind "$PWD" "$PWD")
for x in /usr/share/{X11,dbus-1,locale,fonts,icons,themes,mime,glib-2.0,xml,fontconfig,xfwm4,xfce4,applications,pixmaps,gtk-3.0,defaults,at-spi2,drirc.d,libdrm}; do
 if test -d "$x";then args+=(--ro-bind "$x" "$x");fi
done
bwrap "${args[@]}" --ro-bind "$prefix/apps/usr/share/geany" /usr/share/geany -- /usr/bin/python3 -B ../native/run.py --study geany --blind "$prefix" --output geany.json
