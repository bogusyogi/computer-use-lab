"""Diagnostic scoring on existing public labels. Every return value is a number or 'ask'."""
import json
from pathlib import Path
import sys
import re
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pointing'))
from sources import load, tally, offline
from relations import refine

# The vocabulary is fitted to public tasks. A recognized word is never authorization.
FAMILIES={'delete':r'delete|deleted|get rid of|bin|chuck|remove',
          'pay':r'pay|paid|settle','submit':r'submit|hand in','send':r'send|sent',
          'publish':r'publish|make it live|put .* live','preview':r'preview'}
NUM={'first':1,'second':2,'third':3,'fourth':4,'fifth':5,'sixth':6,'last':-1}


def pair(item,controls):
    # Look only for a unique alignment. No nearest-neighbor press.
    y=item['y']+item['h']/2
    x=item['x']+item['w']/2
    aligned=[b for b in controls if b['y']<=y<b['y']+b['h'] or
             (b['x']<=x<b['x']+b['w'] and 0<=b['y']-item['y']-item['h']<=60)]
    return aligned[0]['n'] if len(aligned)==1 else 'ask'


def diagnostic(r,base):
    utterance=r['said'].casefold()
    kinds={k for k,v in FAMILIES.items() if re.search(r'\b(?:'+v+r')\b',utterance)}
    visible=r['screen']
    by={o['n']:o for o in visible}
    if not kinds:
        return base,base,'same'
    if len(kinds)!=1 or re.search(r"\b(?:or was|one of those|not sure|might be|either one|don't know)\b",utterance):
        return 'ask','ask','uncertain'
    key=next(iter(kinds))
    options=[o for o in visible if o['kind']=='button' and o['text'].casefold()==key]
    if not options:
        return base,base,'same'
    guard=base if base=='ask' or base in {o['n'] for o in options} else 'ask'
    selected=base
    clicks=[e['n'] for e in r['before'] if e['did']=='click']
    if re.search(r'\bfirst of the two\b',utterance) and len(clicks)>=2:
        selected=clicks[-2]
    elif (m:=re.search(r'\b(\w+) (?:one )?(?:up )?from (?:the )?bottom\b',utterance)) and m[1] in NUM:
        n=NUM[m[1]]
        return guard,options[-n]['n'] if 1<=n<=len(options) else 'ask','reverse_order'
    elif (base=='ask' and clicks and not re.search(r'\b(?:other|two|either|above|below|instead)\b',utterance)
          and re.search(r'\b(?:it|that|just looking at)\b',utterance)):
        selected=clicks[-1]
    if selected=='ask':
        return guard,'ask','not_found'
    if by[selected]['kind']=='button':
        return guard,(selected if selected in {o['n'] for o in options} else 'ask'),'button'
    return guard,pair(by[selected],options),'project'


def collect(name,smoke=False):
    raw,truth,_,_=load(name)
    locked=json.loads((Path(__file__).resolve().parents[1]/'pointing'/
                       ('reserved.json' if name=='point3' else 'development.json')).read_text())
    records=locked['sets'][name]['rows']
    ids=[60,63,82,95] if smoke else range(len(raw))
    changes=[]
    arms={'base':[],'role_hold':[],'project':[]}
    for i in ids:
        r=raw[i]
        assert r['id']==records[i][0]
        base,_=refine(r,records[i][2]['current'])
        hold,guess,reason=diagnostic(r,base)
        for k,v in zip(arms,(base,hold,guess)):
            arms[k].append(v)
        if guess!=base or hold!=base:
            changes.append(dict(id=r['id'],truth=truth[i],base=base,role_hold=hold,project=guess,reason=reason))
    y=[truth[i] for i in ids]
    disabled=[i for i,j in enumerate(ids) if raw[j].get('undo') is False]
    return dict(changes=changes,regressions=[x['id'] for x in changes if x['base']==x['truth']!=x['project']],
                scores={k:tally(a,y) for k,a in arms.items()},
                undo_disabled={k:tally([a[i] for i in disabled],[y[i] for i in disabled]) for k,a in arms.items()})


if __name__=='__main__':
    sys.addaudithook(offline)
    if '--smoke' in sys.argv:
        print(collect('point3',True)['changes'])
    else:
        print(json.dumps({n:collect(n) for n in ('point','point2','point3')},indent=2))
