"""Generate positions and visit references independently of the language reader."""
from collections import Counter
import json
from pathlib import Path
import random
import sqlite3
import sys


ORD=['','first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth']
WORDS=['zero','one','two','three','four','five','six','seven','eight','nine','ten']
NOUN=('image','tab','link','video')
TITLES=['Pine','Lark','Stream','Ocean','Reed','Light','Meadow','Ash','Cedar']


def scene(i):
    rng=random.Random(431865+i)
    size=5+i%4
    keys=rng.sample(range(21,90),size)
    pos=2+rng.randrange(size-3)
    previous=(pos-1 if i%3==0 else pos+1)
    # Repeated visits count as separate events. About half the final visits are repeats.
    visits=[keys[-1],keys[0],keys[previous],keys[pos]]
    if i%2:visits.append(keys[pos])
    v=i%2==0
    kind=NOUN[(i//2)%4]
    items=[dict(n=k,kind=kind,colour='blue',text=TITLES[j],x=(20 if v else 20+120*j),
                y=(20+64*j if v else 20),w=90,h=36) for j,k in enumerate(keys)]
    return dict(scene=i,screen=items,before=[dict(did='click',n=k) for k in visits],undo=True)


def statements(record):
    i=record['scene']
    k=2+(i//2)%3
    kind=record['screen'][0]['kind']
    start,end=(('top','bottom') if i%2==0 else ('left','right'))
    inward=('up' if i%2==0 else 'in')
    alt=ORD[k+1]
    n=ORD[k]
    yield 'rank',f'The {n} {kind} from the {start}.','screen',k
    yield 'reverse',f'The {n} {kind} {inward} from the {end}.','screen',-k
    yield 'inset',f'{WORDS[k]} in from the {end}.','screen',-(k+1)
    yield 'endpoint',f'The {kind} before the last one.','screen',-2
    yield 'cardinal',f'Show {kind} number {WORDS[k]}.','screen',k
    yield 'earliest',f'The first {kind} I viewed.','visit',1
    yield 'visit',f'I want the {n} one I opened.','visit',k
    yield 'latest',f'The {kind} I selected most recently.','visit',-1
    yield 'repeat',f'The second to last {kind} I opened.','visit',-2
    yield 'distinct','The previous different one I visited.','distinct',-1
    yield 'prior','The previous one.','prior',-1
    yield 'relative',f'The {kind} just after that one.','relative',1
    yield 'repair_neighbor',f'The one after this one, sorry, before this one.','relative',-1
    yield 'repair_number',f'{alt} {kind}, make that the {n}.','screen',k
    yield 'repair_end',f'The {n} from the {start}, correction, from the {end}.','screen',-k
    yield 'unclear',f'I cannot remember which {kind}.','ask',None
    yield 'out_of_range',f'The tenth {kind} from the {start}.','absent',10
    yield 'description',f'The {kind} named {record["screen"][k-1]["text"]}.','title',k


def python_target(mode,rank,items,events):
    old=events[-1]
    neighbor=items[items.index(old)-1]
    distinct=next(e for e in reversed(events) if e!=old)
    if mode=='prior':return distinct if neighbor==distinct else 'ask'
    if mode=='relative':return items[items.index(old)+rank]
    if mode=='distinct':return distinct
    if mode=='ask':return 'ask'
    if mode=='absent':return 'hold'
    seq=events if mode=='visit' else items
    return seq[rank-1 if rank>0 else rank]


def sql_target(c,mode,rank,title):
    def one(sql,params=()):
        row=c.execute(sql,params).fetchone()
        return row[0] if row else None
    if mode=='title':return one('select k from cards where name=?',(title,))
    if mode=='ask':return 'ask'
    if mode in ('screen','visit','absent'):
        source='events' if mode=='visit' else 'cards'
        order='asc' if rank>0 else 'desc'
        return one(f'select k from {source} order by pos {order} limit 1 offset ?',(abs(rank)-1,)) or 'hold'
    recent=one('select k from events order by pos desc limit 1')
    prev=one('select k from events where k<>? order by pos desc limit 1',(recent,))
    next_card=one('select b.k from cards a join cards b on b.pos=a.pos+? where a.k=?',(rank,recent))
    if mode=='distinct':return prev
    if mode=='prior':return prev if prev==next_card else 'ask'
    if mode=='relative':return next_card
    raise ValueError(mode)


def freeze():
    screens=[]
    words=[]
    keys=[]
    for i in range(24):
        record=scene(i)
        screens.append(record)
        items=[o['n'] for o in record['screen']]
        visits=[e['n'] for e in record['before']]
        c=sqlite3.connect(':memory:')
        c.executescript('create table cards(pos,k,name);create table events(pos,k);')
        c.executemany('insert into cards values(?,?,?)',[(pos,o['n'],o['text']) for pos,o in enumerate(record['screen'])])
        c.executemany('insert into events values(?,?)',enumerate(visits))
        for f,text,mode,rank in statements(record):
            key=f'v{len(words):04}'
            title=record['screen'][rank-1]['text'] if mode=='title' else None
            oracle=python_target(mode,rank,items,visits)
            if sql_target(c,mode,rank,title)!=oracle:raise ValueError(key)
            reply=1+i%len(items) if oracle=='ask' else None
            words.append([key,i,text])
            keys.append([key,f,mode,rank,title,oracle,reply,items[reply-1] if reply else oracle])
        c.close()
    return dict(scenes=screens,language=words,labels=keys)


if __name__=='__main__':
    data=freeze()
    print(len(data['language']),Counter('pick' if type(x[5]) is int else x[5] for x in data['labels']))
    for name,rows in data.items():
        with (Path(sys.argv[1])/(name+'.jsonl')).open('x') as dest:
            for row in rows:print(json.dumps(row,separators=(',',':')),file=dest)
