"""Compare retrieval versus deterministic binding. No UI dispatch."""
import math,json,re,collections,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def read(file):return json.loads((R/file).read_text())
def tok(text):return re.findall('[a-z0-9]+',text.lower())
def norm(text):return ' '.join(tok(text))
aliases={'write file':'Save','store document':'Save','save a copy':'Save As...',
 'persist all':'Save All','open another window':'New Window','undo edit':'Undo',
 'redo edit':'Redo','printer':'Print...','settings':'Preferences...','next occurrence':'Find Next',
 'remove line':'Delete Line','show line numbers':'Line Numbers','tab left':'Previous Tab',
 'capital letters':'To Uppercase','refresh':'Reload','replace text':'Find and Replace...',
 'whole screen':'Fullscreen','clone line':'Duplicate Line / Selection','typeface':'Select Font...',
 'exit':'Quit','load file':'Open...','clipboard':'Paste','highlight everything':'Select All',
 'jump to':'Go to...'}
if __name__=='__main__':
    cases=read('queries.json')
    nodes=read('native.json')['shape']
    counts=collections.Counter(x['label'] for x in nodes if x['label'] and norm(x['label']))
    titles=sorted(counts)
    assert all(not k or k in titles for q in cases.values() for _,k in q)
    if len(sys.argv)>1:
        # Extract only benchmark words from the public 1.1.0 wink-embeddings-sg-100d JSON.
        raw=Path(sys.argv[1]).read_text().split('"vectors":{',1)[1]
        terms=set(tok(' '.join(titles+list(aliases)+[s for q in cases.values() for s,_ in q])))
        vectors={m[1]:json.loads(m[2])[:100] for m in re.finditer(r'"([a-z0-9]+)":(\[[^\]]+\])',raw)
                 if m[1] in terms}
        (R/'vectors.json').write_text(json.dumps(vectors,separators=(',',':')))
    vec=read('vectors.json')
    def unit(a):
        d=math.sqrt(sum(v*v for v in a)) or 1
        return [v/d for v in a]
    def features(s):
        tokens=tok(s)
        grams=['#'+s[i:i+3] for i in range(len(s)-2)]
        return collections.Counter(tokens*3+grams)
    def embed(s):
        words=[unit(vec[w]) for w in tok(s) if w in vec and w not in 'the to and for a an on this in my of'.split()]
        return unit(list(map(sum,zip(*words)))) if words else [0]*100
    def sparse(x,y):
        return sum(v*y[k] for k,v in x.items())/math.sqrt(sum(v*v for v in x.values())*sum(v*v for v in y.values()))
    def dot(x,y):return sum(a*b for a,b in zip(x,y))
    def index(with_alias):
        groups={t:[norm(t)] for t in titles}
        if with_alias:
            for s,t in aliases.items():groups[t].append(norm(s))
        return {t:[(features(s),embed(s)) for s in descriptions] for t,descriptions in groups.items()}
    ix=[index(False),index(True)]
    rows=[]
    for family,qs in cases.items():
        for text,target in qs:
            s=norm(text)
            a,b=features(s),embed(s)
            literal=[t for t in titles if norm(t)==s]
            answers={'exact':literal,'grammar':literal or ([aliases[s]] if s in aliases else [])}
            for arm,i,weight in [('lexical',0,1),('dense',0,0),('blend',0,.5),('expanded',1,1),('expanded_blend',1,.5)]:
                scores={t:max(weight*sparse(a,x)+(1-weight)*dot(b,y) for x,y in pairs) for t,pairs in ix[i].items()}
                answers[arm]=sorted(titles,key=lambda t:(-scores[t],t))[:3]
            rows.append(dict(family=family,text=text,target=target,top=answers))
    totals={}
    for family,qs in cases.items():
        data=[r for r in rows if r['family']==family]
        totals[family]={arm:[sum(bool(r['top'][arm]) and r['top'][arm][0]==r['target'] for r in data),
                             sum(r['target'] in r['top'][arm] for r in data),
                             sum(bool(r['top'][arm]) for r in data)] for arm in rows[0]['top']}
    print(len(titles),len(vec),totals)
    print([x for x,c in counts.items() if c>1])
    print(json.dumps(dict(totals=totals,counts=counts,rows=rows),indent=2),file=open('search.json','w'))

