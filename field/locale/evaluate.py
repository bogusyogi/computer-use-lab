"""Resolve a translated preview, check against a separate source key, never send input."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MODES=('english','foreign','includes','local','palette','identifier')


def sources():
    for line in (HERE/'frozen.sha256').read_text().splitlines():
        digest,path=line.split('  ',1)
        assert sha256((ROOT/path).read_bytes()).hexdigest()==digest
    read=lambda p:json.loads(p.read_text())
    info=read(HERE/'sources.json')
    palettes=[item for path in sorted(HERE.glob('palettes-*.json')) for item in read(path)]
    assert len(palettes)==info['palette_count']==266
    assert len({(t['app'],t['locale']) for t in palettes})==len(palettes)
    return info,palettes,read(HERE/'archived.json')


def sole(rows):
    return rows[0] if len(rows)==1 else None


def propose(english,other,own,labels,command,mode):
    matches=[]
    for index,token in enumerate(labels):
        meanings=own.get(token,set())
        match={'english':token==english[command], 'foreign':other.get(token,set())=={command},
               'includes':command in meanings, 'local':meanings=={command},
               'palette':meanings.difference({-1})=={command}}[mode]
        if match:
            matches.append(index)
    return sole(matches)


def table(data):
    return {int(k):set(v) for k,v in data['mapping']}


def outside(palettes,app,locale):
    index=defaultdict(set)
    for row in palettes:
        if row['locale']==locale and row['app']!=app:
            for label,meanings in row['mapping']:
                index[label].update(meanings)
    return index


def grade(want,pick):
    if want is None:
        return 'absent_hold' if pick is None else 'absent_wrong'
    return 'hold' if pick is None else 'right' if want==pick else 'wrong'


def score_palettes(info,palettes):
    english=info['vocabulary_ids']
    overall=defaultdict(Counter)
    raw=[]
    for row in palettes:
        labels=[k for k,_ in row['deck']]
        ids=[v for _,v in row['deck']]
        assert len(ids)==len(set(ids)) and all(0<=v<len(english) for v in ids)
        app,lang=row['app'],row['locale']
        other=outside(palettes,app,lang)
        own=table(row)
        decisions=[]
        for goal in range(len(english)):
            picks=[propose(english,other,own,labels,goal,m) for m in MODES[:-1]]
            # Only the explicit-ID upper bound gets a stable command ID. All other methods get labels.
            picks.append(sole([n for n,v in enumerate(ids) if v==goal]))
            correct=ids.index(goal) if goal in ids else None
            for mode,got in zip(MODES,picks,strict=True):
                status=grade(correct,got)
                for group in ('total',app,'prior_language' if row['old_family'] else 'other_language',
                              'save' if goal==2 else 'other_command'):
                    overall[mode,group][status]+=1
            decisions.append([-1 if p is None else p for p in picks])
        raw.append([app,lang,decisions])
    scores={k:{group:c for (m,group),c in overall.items() if m==k} for k in MODES}
    assert all(sum(z['total'].values())==18*266 for z in scores.values())
    return scores,raw


def history(info,palettes,old):
    english=info['vocabulary_ids']
    catalogues={(r['app'],r['locale']):table(r) for r in palettes}
    scores=defaultdict(Counter)
    rows=[]
    for r in old['menus']:
        app,loc=r['app'],r['locale']
        if not r['aligned']:
            rows.append(dict(app=app,locale=loc,layout='unavailable'))
            continue
        lang=loc if (app,loc) in catalogues else loc.split('_')[0]
        own=catalogues.get((app,lang))
        other=outside(palettes,app,lang)
        fallback=r['labels'][r['save']]==english[2]
        entry=dict(app=app,locale=loc,source=lang if own is not None else None,
                   english=fallback,proxy=r['save'],responses={})
        for mode in MODES[:-1]:
            if (mode in ('includes','local','palette') and own is None) or (mode=='foreign' and not other):
                entry['responses'][mode]='missing'
                scores[mode]['missing']+=1
                continue
            p=propose(english,other,own or {},r['labels'],2,mode)
            status=grade(r['save'],p)
            entry['responses'][mode]=p
            scores[mode][status]+=1
        rows.append(entry)
    assert len(rows)==60
    prior=Counter()
    by_name={}
    for r in old['effects']:
        assert r['known_start'] and r['untouched'] and (r['changed']!=r['same'])
        ident=r['app'],r['lang']
        if r['source']=='wordcheck':
            assert ident not in by_name
            by_name[ident]=r
            prior['changed' if r['changed'] else 'held']+=1
        else:
            assert by_name[ident]['same'] and r['key'] and r['meanings'] and max(r['meanings'])>1
            prior['recovered' if r['changed'] else 'lost']+=1
        prior['preserved']+=r['untouched']
    return dict(scores=scores,matched=sum('proxy' in r for r in rows),
                english_count=sum(bool(r.get('english')) for r in rows),
                fallback_count=sum(bool(r.get('english')) and r['locale']!='C' for r in rows),
                menus=rows,earlier_files=prior)


def check_kate(snapshot):
    pool=snapshot['save_prefix']
    assert snapshot['total']==992 and len(pool)==11
    matches={
        'prefix':lambda x:True,
        'exact':lambda x:x['exact'],
        'menu':lambda x:x['exact'] and x['role']=='menu item' and 'menu bar' in x['ancestry'],
        'any_toolbar':lambda x:x['exact'] and x['role']=='push button' and 'tool bar' in x['ancestry'],
        'frame_toolbar':lambda x:x['exact'] and x['role']=='push button' and x['ancestry']==['frame','tool bar']}
    def one(rows,full=True,revision=1):
        return {k:dict(count=len(group),selected=sole([x['index'] for x in group])
                       if full and revision==1 else None)
                for k,f in matches.items() for group in [[x for x in rows if f(x)]]}
    toolbar=sole([x for x in pool if matches['frame_toolbar'](x)])
    trials={'archived':one(pool),'extra_sibling':one(pool+[dict(toolbar,index=[0,22,3])]),
            'incomplete':one([toolbar],False),'changed':one(pool,True,2)}
    assert all(not trials[k]['frame_toolbar']['selected'] for k in ('extra_sibling','incomplete','changed'))
    return trials


if __name__=='__main__':
    info,palettes,old=sources()
    result,raw=score_palettes(info,palettes)
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=False)
    for first in range(0,len(raw),45):
        (out/f'choices-{first//45}.json').write_text(json.dumps(raw[first:first+45],separators=(',',':'))+'\n')
    (out/'summary.json').write_text(json.dumps(dict(order=MODES,catalogues=result,history=history(info,palettes,old),
                                                      kate=check_kate(old['kate'])),separators=(',',':'),sort_keys=True)+'\n')
