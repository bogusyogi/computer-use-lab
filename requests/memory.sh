#!/bin/bash
# memory.sh NAME MODEL.gguf: the server's memory and speed with and without llama.cpp's rearranged copy of the weights.
# RssAnon is memory the process owns. RssFile is the model file mapped from disk, which the system can drop. Peak counts both.
set -u; S=$(find . -name llama-server -type f | head -1); head -12 requests/train/dev.jsonl > in.jsonl
for v in normal no-repack no-mmap; do
  x=; [ $v = no-repack ] && x=--no-repack; [ $v = no-mmap ] && x=--no-mmap
  $S -m "$2" --reasoning off -c 2048 --parallel 1 --cache-ram 0 $x --port 8080 > "out/$1-$v.log" 2>&1 & P=$!
  t=$(date +%s%N); for i in $(seq 600); do curl -fs http://127.0.0.1:8080/health > /dev/null && break; sleep .1; done; l=$(( ($(date +%s%N)-t)/1000000 ))
  a=$(python3 -B requests/calls.py ask in.jsonl "out/$1-$v.jsonl" 8080 2>&1 | tail -1)
  echo "$1 $v load_ms=$l $(awk '/VmHWM|RssAnon|RssFile/{printf "%s%d ",$1,$2/1024}' /proc/$P/status)MB | $a"
  kill $P; wait $P 2>/dev/null
done
