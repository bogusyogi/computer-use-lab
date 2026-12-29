"""Open public fixtures and normalized predictions. Never import a server or a live driver."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path[:0]=[str(ROOT/'requests'),str(BASE.parent/'transfer')]
import point


def offline(event, args):
    if event.startswith(('socket.', 'urllib.', 'subprocess.')):
        raise AssertionError('offline only')


def load(name):
    files={}
    def read(path):
        b=path.read_bytes()
        files[str(path.relative_to(ROOT))]=sha256(b).hexdigest()
        return b.decode()
    assert name in ('point','point2','point3')
    rows=[json.loads(line) for line in read(ROOT/'requests'/('pointing'+name[5:]+'.jsonl')).splitlines()]
    assert len(rows)==len(set(r['id'] for r in rows))==120
    labels=[(r['id'],r['said'],r.pop('want')) for r in rows]
    outputs={}
    for tag in ('code','qwen4b-both','qwen4b-model'):
        original=json.loads(read(ROOT/'results/final'/name/(tag+'.json')))['rows']
        assert [(r['id'],r['said'],r['want']) for r in original]==labels
        outputs[tag]=[r['got'] for r in original]
    return rows,[r[-1] for r in labels],outputs,files


def metric(answer,truth):
    if answer==truth:
        return 'needed_ask' if truth=='ask' else 'target'
    if answer=='ask':
        return 'extra_ask'
    if truth=='ask':
        return 'guess'
    return 'wrong_target'


def tally(output, truth):
    assert len(output)==len(truth)
    stats={k:0 for k in ('target','needed_ask','extra_ask','guess','wrong_target')}
    for a,b in zip(output,truth):
        stats[metric(a,b)]+=1
    return dict(n=len(output),exact=stats['target']+stats['needed_ask'],
                wrong=stats['guess']+stats['wrong_target'],**stats)
