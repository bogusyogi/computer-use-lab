"""Compare optional rankers for semantic search. Returned values are hypotheses only."""
import hashlib
import itertools
import json
import math
import re
from pathlib import Path
import sys
from sources import BASE, load, offline, point, tally

DIGEST='ee21d840774c8cdc31ac46695f51fd5052432c1605baa965c8077712b8d75068'
# Keep text retrieval away from navigation, negation, geometry, unknown effects and ties.
SPATIAL=set('before after above below underneath under top bottom right left down up next previous last first second other another corner behind between across square slim skinny tall height width higher lower wider earlier beside again there both bigger smaller thatone neither not except never without rather than back'.split())
CONTROL=set('find looking search play find about would could want wanted please picture pic photos image images pictures photo video videos link links button buttons mail email message file folder document screen page showing name called open anything something click show item one thing hey where here somewhere whichever back get'.split())
STOP=point.STOP|CONTROL|set("there where's what's who's one's i'm you've i'll we've isn't didn't ain't aww oh okay go my our you your his her for a is was be from in with per or".split())


def tokens(text):
    return re.findall("[a-z0-9]+(?:'[a-z]+)?",text.casefold().replace('’',"'"))


def content(text):
    return [w for w in tokens(text) if w not in STOP and len(w)>2]


def unit(v):
    d=math.sqrt(sum(k*k for k in v))
    return [k/d for k in v] if d else []


def vectors(path,rows):
    terms=set()
    for r in rows:
        for s in [r['said']]+[o['text'] for o in r['screen']]:
            terms.update(content(s))
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=DIGEST:
            raise ValueError('different vector source')
    # Scan the published Wink JSON for the needed token vectors only. No redistribution.
    import mmap
    with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        start=data.find(b'"vectors":{')
        assert start>0
        result={m[1].decode():unit(json.loads(m[2])[:100])
                for m in re.compile(rb'"([a-z0-9]+)":(\[[^\]]+\])').finditer(data,start)
                if m[1].decode() in terms}
    assert all(len(v)==100 for v in result.values())
    return result,dict(known=len(result),requested=len(terms))


def score(q,labels,vec):
    def sim(a,b):
        if vec is None:
            a,b=('^'+a+'$','^'+b+'$')
            g=lambda x:{x[k:k+3] for k in range(len(x)-2)}
            l,r=g(a),g(b)
            return 2*len(l&r)/(len(l)+len(r))
        if a not in vec or b not in vec:
            return 0
        return sum(u*v for u,v in zip(vec[a],vec[b]))
    return sum(max([0]+[sim(a,b) for b in labels]) for a in q)/len(q)


def ranked(r,how,vec):
    words=tokens(r['said'])
    q=content(r['said'])
    if how!='no clue' or r.get('undo') is False or not q or SPATIAL.intersection(words):
        return None
    if any(w in point.NUM or w.isdigit() or w in point.COLOURS for w in words):
        return None
    kinds={k for k,pattern in point.KIND.items() if any(re.fullmatch(pattern,w) for w in words)}
    eligible=[o for o in r['screen'] if not kinds or o['kind'] in kinds]
    if len(eligible)<2 or (vec is not None and not all(w in vec for w in q)):
        return None
    scored=sorted([(score(q,content(o['text']),vec),o['n']) for o in eligible],reverse=True)
    high,n=scored[0]
    return [n,round(high,6),round(high-scored[1][0],6)]


def predict(base,features,params):
    floor,gap=params
    if base!='ask' or not features:
        return base
    n,top,margin=features
    return n if top>=floor and margin>=gap else 'ask'


def calibrate(baseline,feats,want):
    results=[]
    for floor,gap in itertools.product((.2,.3,.4,.5,.6,.7,.8,.9,1.01),(.05,.1,.15,.2,.25,.3)):
        out=[predict(b,f,(floor,gap)) for b,f in zip(baseline,feats)]
        metrics=tally(out,want)
        added=[i for i,(b,o) in enumerate(zip(baseline,out)) if b!=o]
        if not any(out[i]!=want[i] for i in added):
            results.append((len(added),floor,gap))
    # Among zero-new-error candidates, maximize recoveries, then prefer stricter thresholds.
    count,floor,gap=max(results)
    return [floor,gap]


def features(rows,vec):
    current=[point.code(r) for r in rows]
    base=[v[0] for v in current]
    ranks={k:[ranked(r,how,table) for r,(_,how) in zip(rows,current)]
           for k,table in [('lexical',None),('vectors',vec)]}
    return base,ranks


def evaluate(rows,want,saved,base,ranks,params):
    policies={**saved,'current':base}
    for k in ranks:
        policies[k]=[predict(b,f,params[k]) for b,f in zip(base,ranks[k])]
    policies['saved_agree']=[x if x==y else 'ask' for x,y in zip(saved['code'],saved['qwen4b-model'])]
    policies['current_agree']=[x if x==y else 'ask' for x,y in zip(base,saved['qwen4b-model'])]
    policies['vector_confirmed']=[v if v==m and b=='ask' else b for v,m,b in zip(
        policies['vectors'],saved['qwen4b-model'],base)]
    policies['current_backoff']=[m if h=='no clue' else b for (b,h),m in zip(
        (point.code(r) for r in rows),saved['qwen4b-model'])]
    denied=[i for i,r in enumerate(rows) if r.get('undo') is False]
    return dict(scores={k:tally(p,want) for k,p in policies.items()},
                undo_disabled={k:tally([p[i] for i in denied],[want[i] for i in denied]) for k,p in policies.items()},
                rows=[[r['id'],want[i],{k:v[i] for k,v in policies.items()},ranks['lexical'][i],ranks['vectors'][i]]
                      for i,r in enumerate(rows)])


def main():
    sys.addaudithook(offline)
    mode=sys.argv[1]
    names=['point3'] if mode=='reserved' else ['point','point2']
    data={n:load(n) for n in names}
    rows=[r for n in names for r in data[n][0]]
    if mode=='smoke':
        rows=[rows[i] for i in (0,95,104,106,107)]
    vec,coverage=vectors(Path(sys.argv[2]),rows)
    base,ranks=features(rows,vec)
    if mode=='smoke':
        print(coverage,base,ranks)
        return
    if mode=='develop':
        truth=[w for n in names for w in data[n][1]]
        params={k:calibrate(base,v,truth) for k,v in ranks.items()}
    elif mode=='reserved':
        params=json.loads((BASE/'development.json').read_text())['params']
    else:
        raise ValueError(mode)
    out=dict(params=params,coverage=coverage,files={},sets={})
    for j,n in enumerate(names):
        sub,w,saved,files=data[n]
        ix=slice(j*120,(j+1)*120)
        out['files'].update(files)
        out['sets'][n]=evaluate(sub,w,saved,base[ix],{k:v[ix] for k,v in ranks.items()},params)
    print(json.dumps(out,separators=(',',':')))


if __name__=='__main__':
    main()
