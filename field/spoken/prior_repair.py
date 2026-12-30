"""Proposal recall and false proposals, excluding separate stop path."""
from decode import scripts, VOICES
from repair import repair
import json
from pathlib import Path
from collections import Counter

counts=Counter()
for v in VOICES:
    rows=list(map(json.loads,Path(f'raw/{v}.jsonl').read_text().splitlines()))
    assert len(rows)==len(scripts())
    for row,(key,intent,words) in zip(rows,scripts()):
        assert row['id']==key and row['voice']==v
        if intent=='stop':
            continue
        for src,text in [('typed',words),('grammar',row['grammar']['text'])]:
            if intent=="hold" and repair(text): print(v,key,words,"=>",text)
            counts[src,intent,bool(repair(text))]+=1
for k,n in sorted(counts.items()):
    print(*k,n)
