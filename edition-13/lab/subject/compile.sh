#!/bin/bash
set -eu
headers=$(realpath "$1")/usr
geany=$(realpath "$2")/usr/include/geany
inc=(-DGTK -I"$geany" -I"$geany/scintilla" -I"$geany/tagmanager" -I"$headers/lib/x86_64-linux-gnu/glib-2.0/include")
for d in gtk-3.0 glib-2.0 pango-1.0 atk-1.0 gdk-pixbuf-2.0 cairo harfbuzz fribidi;do
  inc+=(-I"$headers/include/$d")
done
gcc -O2 -Wall -Werror -fPIC -shared "${inc[@]}" -o "$3/binding.so" binding.c
