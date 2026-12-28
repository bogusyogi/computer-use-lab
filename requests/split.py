"""Split by risk.   python3 -B split.py CASES CODE.json MODEL.json        Fixed before the third set was written.

A case may carry "undo": true (a wrong press is easily undone) or false (send, delete, pay).
undo true   the code's answer if it has one. The model's only if the code found no clue at all. If the code found several that fit, ask.
undo false  act only if code and model name the same thing. Else ask, with a guess: "This one?"
The guess is the code's answer if it has one, else the model's. With no guess at all the question is open.
"""
import json,sys
from collections import Counter
def decide(undo,code,model,how='no clue'):
    """Returns act or ask, and the thing meant or guessed (None if there is no guess)."""
    best=code if code!='ask' else model if model!='ask' else None
    if undo:return ('act',best) if best and (code!='ask' or how=='no clue') else ('ask',best)
    return ('act',code) if code==model!='ask' else ('ask',best)
def score(rows):
    T=Counter()
    for undo,want,(did,what) in rows:
        if did=='act':T['right' if what==want else 'WRONG ACTION']+=1
        elif want=='ask':T['asked, rightly']+=1
        else:T['asked, a yes is enough' if what==want else 'asked, guess was wrong' if what else 'asked, no guess']+=1
    return dict(T)
if __name__=='__main__':
    C=[json.loads(l) for l in open(sys.argv[1]) if l.strip()];c,m,h=[{r['id']:r[k] for r in json.load(open(f))['rows']} for f,k in((sys.argv[2],'got'),(sys.argv[3],'got'),(sys.argv[2],'how'))]
    for undo in(True,False):
        x=[r for r in C if r.get('undo',undo)==undo];print('easily undone' if undo else 'cannot be undone',len(x))
        for n,f in(('split',lambda i:decide(undo,c[i],m[i],h[i])),('code alone',lambda i:('act',c[i]) if c[i]!='ask' else ('ask',None)),('model alone',lambda i:('act',m[i]) if m[i]!='ask' else ('ask',None))):print('  ',n,score([(undo,r['want'],f(r['id'])) for r in x]))
