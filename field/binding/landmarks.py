"""Post-hoc scope repair and cross-check of screen geometry on the shuffled previews."""
from collections import Counter
from pathlib import Path
import json
import re
from project import pair,diagnostic,FAMILIES
from sources import load,offline,tally
from world import generate
import sys


def scoped(row,baseline):
    # Negative instructions and landmark names are not operations. Never move from
    # a landmark to an action by scanning the remainder of the expression.
    words=row['said'].casefold()
    before=re.split(r'\b(?:between|next to|beside|to the (?:right|left) of)\b',words,maxsplit=1)
    if len(before)==2 and not any(re.search(r'\b(?:'+v+r')\b',before[0]) for v in FAMILIES.values()):
        return baseline
    return diagnostic(row,baseline)[1]


def contrasts():
    items=[('Reply','Delete'),('Preview','Send'),('Pay','Publish'),('Submit','Remove')]
    checked=[]
    for left,right in items:
        controls=[dict(n=i,text=t,kind='button',x=i*100,y=100,w=70,h=35)
                  for i,t in enumerate((left,'Details',right),1)]
        for text in [f'The one between {left} and {right}.',f'The button to the left of {right}.',
                     f'The one next to {left}.']:
            r=dict(screen=controls,before=[],said=text)
            checked.append([text,diagnostic(r,2)[1],scoped(r,2)])
    assert all(x[2]==2 for x in checked)
    return checked


def screens():
    src=json.loads((Path(__file__).parent/'projection.json').read_text())
    changed=[]
    for name,result in src.items():
        rows,truth,_,_=load(name)
        by_id={r['id']:r for r in rows}
        for r in result['changes']:
            item=by_id[r['id']]
            guess=scoped(item,r['base'])
            if guess!=r['project']:
                changed.append([r['id'],r['truth'],r['project'],guess])
    return changed


def trial(w):
    # Reuse only the original point matcher. Convert centers to the public format.
    def choice(view):
        label=next(i for i in view.items if i.key==w.intent.record)
        item=dict(x=label.x-65,y=label.y-20,w=130,h=40)
        buttons=[dict(n=b.key,x=b.x-35,y=b.y-16,w=70,h=32) for b in view.controls
                 if b.visible and b.enabled and b.verb==w.intent.verb]
        return pair(item,buttons)
    first,second=choice(w.first),choice(w.final)
    if first=='ask' or first!=second:
        return None
    return first


if __name__=='__main__':
    sys.addaudithook(offline)
    by={}
    source=json.loads((Path(__file__).parent/'results.json').read_text())
    for layout,case,j,w in generate(source['seed'],source['trials']):
        key=trial(w)
        for mode in ('alignment_only','alignment_plus_conditional'):
            accepted=key is not None and (mode=='alignment_only' or w.conditional(key))
            result=w.adjudicate(key) if accepted else ('lost' if w.valid else 'held')
            by.setdefault(mode,Counter())[result]+=1
    print(json.dumps(dict(original_rows_repaired=screens(),scope_only_controls=contrasts(),
                          repeated_geometry=by),indent=2))
