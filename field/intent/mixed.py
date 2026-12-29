"""Mixed columns with explicit kind filters. All targets are reversible candidates."""
import json
from pathlib import Path
import random
import sqlite3
import sys
from contrast import ORD


def generate():
    for i in range(24):
        rng=random.Random(50462+i)
        kind=('image','video','link','tab')[i%4]
        n=4+i%3
        k=2+i%2
        group=[]
        for j in range(n):
            if j==1:group.append(('divider','Selection'))
            group.extend([('button','Inspect'),(kind,'Card '+str(j+1))])
        order=rng.sample(range(21,99),len(group))
        screen=[dict(n=x,kind=role,text=title,colour='green',x=20+j*64,y=30,w=45,h=32)
                for j,((role,title),x) in enumerate(zip(group,order))]
        cards=[o['n'] for o in screen if o['kind']==kind]
        visits=[cards[1],order[0],cards[-1],cards[0],cards[0]]
        c=sqlite3.connect(':memory:')
        c.executescript('create table shown(pos,k,role); create table seen(pos,k);')
        c.executemany('insert into shown values(?,?,?)',[(j,o['n'],o['kind']) for j,o in enumerate(screen)])
        c.executemany('insert into seen values(?,?)',enumerate(visits))
        def sql(table,role,rank):
            order='asc' if rank>0 else 'desc'
            src='shown' if table=='screen' else 'seen join shown using(k)'
            first='shown' if table=='screen' else 'seen'
            return c.execute(f"select k from {src} where role<>'divider' and (? is null or role=?) order by {first}.pos {order} limit 1 offset ?",
                             (role,role,abs(rank)-1)).fetchone()[0]
        examples=[
            ('kind',f'The {ORD[k]} {kind} from the left.','screen',kind,k),
            ('end',f'The {ORD[k]} {kind} from the right.','screen',kind,-k),
            ('button',f'The {ORD[k]} button from the left.','screen','button',k),
            ('global',f'The {ORD[k+1]} selectable item from the left.','screen',None,k+1),
            ('visit',f'The second {kind} I opened.','visit',kind,2),
            ('repeat',f'The second to last {kind} I opened.','visit',kind,-2),
            ('unclear','The third one.','ask',None,3)]
        for name,said,mode,role,rank in examples:
            if mode=='ask':
                assert sql('screen',kind,rank)!=sql('screen',None,rank)
                gold='ask'
            else:
                gold=sql(mode,role,rank)
                roles={o['n']:o['kind'] for o in screen}
                check=[key for key in (order if mode=='screen' else visits) if roles[key]!='divider' and role in (None,roles[key])]
                assert gold==check[rank-1 if rank>0 else rank]
            yield [i,name,said,mode,role,rank,gold],dict(screen=screen,before=[dict(did='click',n=x) for x in visits],said=said,undo=True)
        c.close()


if __name__=='__main__':
    with Path(sys.argv[1]).open('x') as f:
        for key,_ in generate():print(json.dumps(key,separators=(',',':')),file=f)
