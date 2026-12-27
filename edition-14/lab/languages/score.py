"""Score the recovered Edition 12 classifier on languages it never saw. Offline replay of labels recorded by study.py.

python3 -B score.py RECORDED OUTPUT     Goals, thresholds and grading rule are those of lab/extended/rank.py. No refit, no tuning.
"""
import json,sys
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'extended'))
from predict import norm,predict
GOALS=json.loads((HERE.parent/'extended/vocabulary.json').read_text())
def best(scores,floor=.55,margin=.08):
    order=np.argsort(-scores,kind='stable')
    return int(order[0]) if scores[order[0]]>=floor and scores[order[0]]-scores[order[1]]>=margin else None
def grade(expected,answer):
    if expected is None:return 'absent_hold' if answer is None else 'overreach'
    return 'hold' if answer is None else 'right' if answer==expected else 'wrong'
def score(rows):
    base=next(r for r in rows if r['lang']=='C')
    english=[norm(v) for v in base['labels']]
    out=[]
    for r in rows:
        if r['lang']=='C' or r['variant']!='default' or not r.get('structure_matches'):continue
        use=[i for i,v in enumerate(r['labels']) if norm(v)]
        classes,p=predict([r['labels'][i] for i in use])
        column={str(c):k for k,c in enumerate(classes)}
        for g in GOALS:
            hits=[i for i in use if english[i]==g]
            if len(hits)>1:continue
            want=hits[0] if hits else None
            col=p[:,column[g]]
            literal=[i for i in use if norm(r['labels'][i])==g]
            pick=best(col)
            answers=dict(literal=literal[0] if len(literal)==1 else None,model=None if pick is None else use[pick],force_model=use[int(np.argmax(col))])
            out.append(dict(lang=r['lang'],goal=g,expected=want,answers=answers,grades={k:grade(want,v) for k,v in answers.items()}))
    return out
def summarize(q):
    s=defaultdict(Counter)
    for x in q:
        for k,v in x['grades'].items():s[k][v]+=1
    return {k:dict(v) for k,v in s.items()}
def main(source,out):
    q=score(json.loads(Path(source).read_text())['rows'])
    data=dict(kind='offline replay of recorded labels',summary=summarize(q),save=summarize([x for x in q if x['goal']=='save']),questions=q)
    with Path(out).open('x') as f:json.dump(data,f,separators=(',',':'))
    print(json.dumps(dict(all=data['summary'],save=data['save'])))
if __name__=='__main__':main(*sys.argv[1:])
