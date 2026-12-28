#!/bin/bash
# memory.sh NAME MODEL.gguf: the server's memory and speed with and without llama.cpp's rearranged copy of the weights.
# RssAnon is memory the process owns. RssFile is the model file mapped from disk, which the system can drop. Peak counts both.
set -u; S=$(find . -name llama-server -type f | head -1); head -12 requests/train/dev.jsonl > in.jsonl
# The long case: about 1,900 words of dictation in one request, so that the larger context is really filled.
python3 -c "import json;w=('so the plan for thursday is that we meet at the station and then walk over to the hall ' * 106).strip();print(json.dumps(dict(id='long',input=[dict(role='user',content='Answer with the JSON list for: '+w)])))" > long.jsonl
for v in normal no-repack long; do
  c=2048; f=in.jsonl; [ $v = long ] && c=4096 && f=long.jsonl
  x=; [ $v = no-repack ] && x=--no-repack
  $S -m "$2" --reasoning off -c $c --parallel 1 --cache-ram 0 $x --port 8080 < /dev/null > "out/$1-$v.log" 2>&1 & P=$!
  t=$(date +%s%N); for i in $(seq 600); do curl -fs http://127.0.0.1:8080/health > /dev/null && break; sleep .1; done; l=$(( ($(date +%s%N)-t)/1000000 ))
  a=$(python3 -B requests/calls.py ask $f "out/$1-$v.jsonl" 8080 2>&1 | tail -1)
  echo "$1 $v load_ms=$l $(awk '/VmHWM|RssAnon|RssFile/{printf "%s%d ",$1,$2/1024}' /proc/$P/status)MB | $a"
  kill $P; wait $P 2>/dev/null
done
