"""Supplementary analysis of public development results. Does not change the locked scorer."""
import sys,json,hashlib,random
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,'requests')
from calls import valid,exact,answer
from whole import checked
from plan import judge
def read(p):return json.loads(Path(p).read_text())
def classify(g,w):
    if not valid(g) or any(x[0] in ('click','switch_tab') and x[1]<-1 for x in g):return 'invalid'
    if exact(g,w):return 'right'
    if g==[['agent']]:return 'handoff'
    if g==[['nothing']]:return 'ignored'
    if w==[['nothing']]:return 'ordinary_act'
    if len(g)<len(w) and exact(g,w[:len(g)]):return 'short_chain'
    return 'wrong_act'
def tally(rows):
    counts=Counter(classify(g,w) for g,w in rows)
    counts['wrong_total']=sum(counts[k] for k in ('short_chain','wrong_act','ordinary_act'))
    # Overlapping risk metric. A malformed chain may still contain actions.
    acts=lambda g:any(t[0] not in ('agent','nothing') for t in (g or []))
    counts['ordinary_any_action']=sum(w==[['nothing']] and acts(g) for g,w in rows)
    counts['any_wrong_action']=sum(acts(g) and classify(g,w)!='right' for g,w in rows)
    counts['ordinary_n']=sum(w==[['nothing']] for g,w in rows)
    counts['ordinary_delegated']=sum(g==[['agent']] and w==[['nothing']] for g,w in rows)
    return counts
def paired(rows,base):
    groups=defaultdict(int)
    for r,b in zip(rows,base):
        groups[r['talk']]+=int(classify(r['got'],r['want'])=='right')-int(classify(b['got'],b['want'])=='right')
    rng=random.Random(20261229);v=list(groups.values())
    sizes=Counter(r['talk'] for r in rows)
    draws=[]
    for _ in range(3000):
        sample=rng.choices(list(groups),k=len(v))
        draws.append(round(100*sum(groups[i] for i in sample)/sum(sizes[i] for i in sample),2))
    draws.sort()
    return [draws[75],draws[2924]]
src=Path('results/final')
expected=[(i,t,s,json.loads(w)) for i,t,s,w in (l.split('\t') for l in Path('requests/heldout.tsv').read_text().splitlines() if l and not l.startswith(('#','id\t')))]
assert len(expected)==len({i for i,*_ in expected})==160
base=read(src/'requests/rules.json')['rows']
summary={}
for p in sorted((src/'requests').glob('*.json')):
    if p.stem=='today':continue
    rows=read(p)['rows']
    assert [(r['id'],r['talk'],r['said'],r['want']) for r in rows]==expected
    counts=tally([(r['got'],r['want']) for r in rows])
    counts['published_wrong_including_talk']=sum(r['result'] in ('acted_on_ordinary_talk','wrong_action') for r in rows)
    counts['only_agent_label']=sum(r['want']==[['agent']] for r in rows)
    counts['published_right']=sum(r['result']=='right' for r in rows)
    counts['normalized_agent_outputs']=sum(r['got']==[['agent']] for r in rows)
    summary[p.stem]=dict(counts=counts,delta_pp_interval=paired(rows,base),
        wrong_ids=[r['id'] for r in rows if classify(r['got'],r['want']) in ('short_chain','wrong_act','ordinary_act')])
    if p.stem.endswith('-model'):
        assisted=[]
        for r in rows:
            proposal,kind,_=checked(r['said'])
            assisted.append((proposal if kind=='known' else [['nothing']] if kind=='talk' else r['got'],r['want']))
        summary[p.stem]['checked_rules_then_saved_model']=tally(assisted)
raw=[]
dev=[json.loads(r) for r in Path('requests/train/rules/dev.jsonl').read_text().splitlines()[:40]]
for p in sorted((src/'same').glob('machine-*.jsonl')):
    for line in p.read_text().splitlines():
        row=json.loads(line)
        for arm,strings in row['answers'].items():
            assert len(strings)==len(dev)==40
            pairs=[(answer(s),json.loads(d['output'])) for s,d in zip(strings,dev)]
            truncated=[(answer(s.rstrip()[:-1]),w) for s,(_,w) in zip(strings,pairs)]
            raw.append(dict(file=p.name,model=row['model'],arm=arm,observed=tally(pairs),
                cut_last_char=tally(truncated),legacy_credit_after_cut=sum(judge(g or [['agent']],w)=='right' for g,w in truncated)))
journeys={}
for p in sorted((src/'journey').glob('*.json')):
    arm=p.stem.rsplit('-',1)[0];counter=journeys.setdefault(arm,Counter())
    for r in read(p)['rows']:
        if r['arm']!='service':continue
        counter['n']+=1;counter['matched']+=r['result']=='as_wanted'
        counter['verified_complete']+=r['state']=='done' and r['result']=='as_wanted' and r['archives']=={'r18':1} and r['noted']==1
        counter['partial']+=r['archives']=={'r18':1} and r['noted']==0
        counter['wrong_or_duplicate']+=bool(r['archives'] and r['archives']!={'r18':1})
        counter['model_calls']+=r.get('model_calls',0)
        counter['ask_responses']+=sum(bool(a.get('ask')) for _,a in r.get('talk') or [] if isinstance(a,dict))
print(json.dumps(dict(proposals=summary,raw=raw,journeys=journeys),indent=2))
