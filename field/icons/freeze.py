"""Build a new inert icon picker, with data-based labels and a separate relational recount."""
import collections
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SEED='picker-v1-29371'
ALLOWED="""
activity alert-circle alert-octagon alert-triangle align-center align-justify align-left align-right
anchor award aperture bar-chart bar-chart-2 battery battery-charging bell bell-off book-open book
bookmark box briefcase calendar camera chevron-down chevron-up circle clock cloud-drizzle
cloud-lightning cloud-rain cloud-snow cloud coffee columns compass corner-down-left corner-down-right
corner-left-down corner-left-up corner-right-down corner-right-up corner-up-left corner-up-right
crop disc droplet film filter flag folder frown gift globe headphones heart help-circle
hexagon home image layers layout life-buoy list map-pin map meh menu message-circle message-square
monitor moon more-horizontal more-vertical mouse-pointer music navigation navigation-2 octagon package
paperclip pause pause-circle pen-tool percent phone pie-chart play play-circle plus plus-circle
plus-square radio repeat rotate-ccw rotate-cw rss scissors search settings shuffle skip-back skip-forward
sliders smartphone smile speaker star stop-circle sun sunrise sunset tablet tag target thermometer
thumbs-down thumbs-up tool triangle truck tv type umbrella video volume volume-1 volume-2 volume-x
watch wind zap-off zap zoom-in zoom-out
""".split()
TITLE=lambda k:k.replace('-',' ')
norm=lambda s:' '.join(s.casefold().split())


def composition():
    src=(HERE/'tags.json').read_bytes()
    assert hashlib.sha256(src).hexdigest()=='6113b740fbbf9debf372e7df32d684cfa825bdd13026655db1e96e78ab582398'
    official=json.loads(src)
    assert len(ALLOWED)==len(set(ALLOWED))
    if set(ALLOWED)-official.keys():
        raise ValueError(sorted(set(ALLOWED)-official.keys()))
    groups=collections.defaultdict(set)
    for icon in ALLOWED:
        for key in [TITLE(icon),*official[icon]]:
            groups[norm(key)].add(icon)
    controls={TITLE(icon) for icon in ALLOWED}
    tasks=[]
    for term in sorted(groups):
        matches=sorted(groups[term])
        r=random.Random(SEED+'/'+term)
        r.shuffle(matches)
        base=r.sample(sorted(set(ALLOWED)-set(matches)),7)
        i,j=r.sample(range(7),2)
        variants=['name'] if term in controls else ['alias','absent']+(['tie'] if len(matches)>1 else [])
        for shape in variants:
            items=base.copy()
            used=[]
            if shape!='absent':
                items[i]=term.replace(' ','-') if shape=='name' else matches[0]
                used.append(i+1)
            if shape=='tie':
                items[j]=matches[1]
                used.append(j+1)
            # Two kinds of missing metadata. Only the observational interface gets this mask.
            mask={'one':r.randrange(7)+1,'critical':used[-1] if used else i+1}
            target=r.choice(used) if used else None
            payload=dict(query=term,items=items)
            key=dict(kind=shape,eligible=sorted(used),intended=target,
                     first='ask' if len(used)>1 else (target or 'absent'))
            tasks.append((payload,key,mask))
    random.Random(SEED).shuffle(tasks)
    for n,bundle in enumerate(tasks):
        for obj in bundle:
            obj['id']=f'i{n+1:04}'
    return tasks


def check(tasks):
    # Independent set query. No inverse index or where-the-card-was-placed argument.
    c=sqlite3.connect(':memory:')
    c.executescript('''
        CREATE TABLE cards(caseid, position, item, query);
        CREATE TABLE alias(item,tag);
    ''')
    for name,vals in json.loads((HERE/'tags.json').read_text()).items():
        c.executemany('INSERT INTO alias VALUES (?,?)',[(name,v) for v in vals])
    c.executemany('INSERT INTO cards VALUES (?,?,?,?)',
                  [(t['id'],i+1,obj,t['query']) for t,_,_ in tasks for i,obj in enumerate(t['items'])])
    found=collections.defaultdict(list)
    for key,place in c.execute('''
       SELECT DISTINCT caseid,position FROM cards
       LEFT JOIN alias USING(item)
       WHERE replace(item,'-',' ')=query OR lower(trim(tag))=query
       ORDER BY caseid,position
    '''):
        found[key].append(place)
    contrast=collections.defaultdict(dict)
    for t,a,m in tasks:
        assert len(set(t['items']))==7 and set(t['items'])<=set(ALLOWED)
        assert found[t['id']]==a['eligible'],(t,a,found[t['id']])
        assert (a['intended'] in a['eligible']) if a['eligible'] else (a['intended'] is None)
        assert 1<=m['one']<=7 and 1<=m['critical']<=7
        if a['kind']!='name':
            contrast[t['query']][a['kind']]=t['items']
    for v in contrast.values():
        for k in ('absent','tie'):
            if k in v:
                assert sum(a!=b for a,b in zip(v[k],v['alias']))==1
    return dict(tasks=len(tasks), symbols=len(ALLOWED),aliases=len(contrast),
                classes=collections.Counter(a['kind'] for _,a,_ in tasks),
                verified_sql=len(tasks),source_hash=hashlib.sha256((HERE/'tags.json').read_bytes()).hexdigest())


def data(tasks):
    for i,which in enumerate(('tasks','key','masks')):
        yield which+'.jsonl',''.join(json.dumps(t[i],separators=(',',':'))+'\n' for t in tasks)
    yield 'population.json',json.dumps(check(tasks),indent=2,sort_keys=True)+'\n'


if __name__=='__main__':
    tasks=composition()
    generated=list(data(tasks))
    for path,content in generated:
        if sys.argv[1:]==['--write']:
            with (HERE/path).open('x') as f:
                f.write(content)
        else:
            assert (HERE/path).read_text()==content,path
    print(generated[-1][1])
