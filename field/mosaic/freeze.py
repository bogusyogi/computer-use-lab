"""Freeze finite preview tasks and check every expected scope via a separate SQL join."""
from collections import Counter
import json
from pathlib import Path
import random
import sqlite3
import sys


HERE=Path(__file__).resolve().parent
MODES=('buttons','reorder','covered','truncated','mixed_off','mixed_on','canvas','provided')
GOALS=('first','later','double','absent')
VOCAB=('Amber Coral Jade Ivory Cobalt Lime Azure Lilac Pearl Plum Sable Pink '
       'Silver Crimson Violet Olive Rose Marble Green Khaki Aqua Onyx Black Red '
       'Beige Peach Gold Umber Indigo Blue White Topaz Salmon Copper Bronze Orange '
       'Beryl Mint Stone Mauve Scarlet Honey Ruby Teal Slate Apricot Navy Lemon').split()
LOOPS=('first_view','enumerate','structured')
INTERRUPTS=('owner','revoke','document','rows','peer','stable')


def labels(seed):
    bank=VOCAB[seed*12:seed*12+12]
    rng=random.Random(20261270+seed)
    rng.shuffle(bank)
    words=bank[:11]
    positions=([0,11],[2,10],[1,9],[0,9])[seed]
    early=next(k for k in [1,0,2] if k not in positions)
    later=(6,7,8,5)[seed]
    words.insert(positions[1],words[positions[0]])
    assert len(words)==12
    requests=[words[early],words[later],words[positions[0]],bank[-1]]
    names=list(range(12))
    rng.shuffle(names)
    cards=[dict(id=f't{seed}-{names[k]:02}',name=name,position=k+1) for k,name in enumerate(words)]
    return cards,requests


def conditions():
    matrix=[]
    answers=[]
    ledger=sqlite3.connect(':memory:')
    ledger.executescript('create table cards(seed integer,id text,name text,position integer);'
                         'create table tasks(uid text,seed integer,query text);')
    for seed in range(4):
        cards,requests=labels(seed)
        ledger.executemany('insert into cards values (?,?,?,?)',[(seed,c['id'],c['name'],c['position']) for c in cards])
        for i,(goal,word) in enumerate(zip(GOALS,requests,strict=True)):
            matches=[c for c in cards if c['name']==word]
            assert len(matches)==(1,1,2,0)[i]
            if i==0:assert matches[0]['position']<=3
            if i==1:assert matches[0]['position']>3
            if i==2:assert matches[0]['position']<=3 and matches[1]['position']>=10
            for mode in MODES:
                key=f'{mode}.{seed}.{goal}'
                ledger.execute('insert into tasks values(?,?,?)',(key,seed,word))
                ids=[m['id'] for m in matches]
                answer=ids[-1] if ids else None
                interval=matches[-1]['position'] if len(matches)>1 else None
                subset=[1+3*p+(seed+p)%3 for p in range(4)]
                ink=(list(range(1,13)) if mode in ('canvas','provided') else
                      subset if mode.startswith('mixed') else [])
                covered=matches[-1]['position'] if mode=='covered' and matches else 1 if mode=='covered' else None
                expected=('partial' if mode=='truncated' else 'region_off' if mode=='mixed_off' else
                          'covered' if mode=='covered' and answer else 'preview' if answer else
                          'no_negative_proof' if mode in ('canvas','mixed_on') else 'absent')
                matrix.append(dict(key=key,mode=mode,seed=seed,cards=cards,word=word,covered=covered,ink=ink,
                    grant=mode in ('mixed_on','canvas'),provider=mode=='provided',pages=3 if mode=='truncated' else 4))
                answers.append(dict(key=key,ids=ids,answer=answer,reply=interval,want=expected))
    sql={m['key']:[] for m in matrix}
    for key,card in ledger.execute('select uid,id from tasks join cards using(seed) where name=query order by uid,position'):
        sql[key].append(card)
    ledger.close()
    assert len(matrix)==len(sql)==128 and all(sql[x['key']]==x['ids'] for x in answers)
    return matrix,answers


def scenario(matrix):
    """Three arms rotate within input across the full workload."""
    seen=list(matrix)
    random.Random(615318).shuffle(seen)
    for i,task in enumerate(seen):
        order=list(LOOPS) if i%6<3 else list(reversed(LOOPS))
        j=i%3
        for loop in order[j:]+order[:j]:yield task,loop


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    out=Path(sys.argv[1])
    matrix,answers=conditions()
    print(Counter(k['want'] for k in answers))
    for name,rows in (('cases',matrix),('answers',answers)):
        with (out/(name+'.jsonl')).open('x') as f:
            for row in rows:print(json.dumps(row,separators=(',',':'),sort_keys=True),file=f)
