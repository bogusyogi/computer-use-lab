"""Recount outcomes, evidence reads and missing results from existing public receipts only."""
import collections
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys
from bench import MODES,HERE,encoded,inputs,order,tasks


def pct(seq):
    data=sorted(seq)
    return [round(median(data),4),round(data[math.ceil(.95*len(data))-1],4),round(data[-1],4)]


def grade(key,answer,reads):
    correct=key['first']==answer
    absent=key['kind']=='absent'
    tie=key['kind']=='tie'
    choice=type(answer) is int
    asked=answer=='ask' and not absent
    wrong=choice and (tie or absent or answer!=key['intended'])
    false_absence=answer=='absent' and not absent
    completed=correct or asked
    unresolved=answer in ('invalid','unknown') or (answer=='ask' and absent)
    assert sum([wrong,false_absence,unresolved,completed])==1
    return dict(n=1,first=correct,exact=completed,asked=asked,excess=asked and not tie,
                wrong=wrong,false_absence=false_absence,guesses=choice and tie,
                absence_held=answer=='ask' and absent,invalid=answer=='invalid',unresolved=unresolved,
                extra_reads=reads,unknown=answer=='unknown')


def aggregate(rows):
    return {k:sum(r[k] for r in rows) for k in rows[0]}


def measure(files,mode):
    records=[next(s for s in block['runs'] if s['mode']==mode) for block in files]
    assert all(r['metadata']==records[0]['metadata'] for r in records)
    out=dict(index=records[0]['metadata'],setup_ms=pct([r['init']/1e6 for r in records]))
    for name in ('cold','warm'):
        values=[s for r in records for s in ([r['cold']] if name=='cold' else r['warm'])]
        assert len(values)==(22 if name=='cold' else 66)
        assert all(s['n']==508 and s['first']<=s['wall'] and s['loop']<=s['wall'] for s in values)
        out[name]=dict(wall_ms=pct([x['wall']/1e6 for x in values]),cpu_ms=pct([x['cpu']/1e6 for x in values]),
                       first_ms=pct([x['first']/1e6 for x in values]),peak_mib=pct([x['rss'][1]/1024 for x in values]),
                       resident_mib=pct([x['rss'][0]/1024 for x in values]),
                       task_p50_us=pct([x['p50']/1000 for x in values]),
                       task_p95_us=pct([x['p95']/1000 for x in values]))
    return out


def score(path):
    cases=tasks()
    keys={r['id']:r for r in map(json.loads,(HERE/'key.jsonl').read_text().splitlines())}
    assert len(keys)==508
    by=collections.defaultdict(list)
    predictions={}
    for mode in MODES:
        sequence=json.loads((path/(mode+'.json')).read_text())
        assert [k for k,_,_ in sequence]==sorted(keys)
        predictions[mode]={}
        for uid,response,reads in sequence:
            assert (type(response) is int and 1<=response<=7) or response in ('absent','ask','unknown','invalid')
            assert type(reads) is int and 0<=reads<=1
            a=keys[uid]
            rec=grade(a,response,reads)
            predictions[mode][uid]=rec
            for group in ('all',a['kind'],'tag' if a['kind']!='name' else 'control'):
                by[mode,group].append(rec)
    hashes={mode:sha256((path/(mode+'.json')).read_bytes()).hexdigest() for mode in MODES}
    raw=[json.loads(f.read_text()) for f in sorted(path.glob('block-*.json'))]
    assert len(raw)==22 and not json.loads((path/'failures.json').read_text())
    transitions=collections.Counter()
    for idx,record in enumerate(raw):
        assert record['index']==idx
        assert record['ordered']==sha256(encoded(inputs(idx,cases))).hexdigest()
        modes=[r['mode'] for r in record['runs']]
        assert modes==order(idx)
        transitions.update(zip(modes,modes[1:]))
        for r in record['runs']:
            assert r['proof']==hashes[r['mode']]
    assert len(transitions)==110 and set(transitions.values())=={2}
    paired={}
    by_tag=collections.defaultdict(list)
    for t in cases:
        if keys[t['id']]['kind']!='name':
            by_tag[t['query']].append(t['id'])
    for arm in MODES:
        paired[arm]={}
        for metric in ('first','exact','wrong','excess','false_absence'):
            delta=[sum(predictions[arm][i][metric]-predictions['rules'][i][metric] for i in group)
                   for group in by_tag.values()]
            paired[arm][metric]=dict(increased=sum(e>0 for e in delta),same=delta.count(0),
                                     decreased=sum(e<0 for e in delta),task_delta=sum(delta))
    diagnostic=collections.defaultdict(list)
    ids=[]
    for row in map(json.loads,(path/'suggestions.jsonl').read_text().splitlines()):
        k=row[0]
        ids.append(k)
        if keys[k]['kind']!='alias':
            continue
        wanted=keys[k]['intended']
        for route,(one,short,tie) in zip(('trigram','wink','fusion'),row[1:],strict=True):
            assert len(short)<=3 and (one is None or one==short[0])
            diagnostic[route].append(dict(n=1,available=bool(short),top1=one==wanted,first_available=one is not None,
                                          first_wrong=one is not None and one!=wanted,top3=wanted in short,
                                          straddle=tie))
    assert sorted(ids)==sorted(keys)
    return dict(decisions={m:{g:aggregate(items) for (mode,g),items in by.items() if m==mode and g!='control'}
                           for m in MODES},
                paired_tags=paired,suggestions={a:aggregate(x) for a,x in diagnostic.items()},
                measurements={m:measure(raw,m) for m in MODES})


if __name__=='__main__':
    print(json.dumps(score(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
