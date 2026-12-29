"""Use caller semantics on the raw text. Only dispatch the loopback search shape."""
from pathlib import Path
import sys,os,json,contextlib
sys.path.insert(0,'journey')
from stream import CASES,trial
from callers import Stream
from whole import checked
here=Path(__file__).parent
plan=json.loads((here/'plan.json').read_text())
def parse(t):
    steps,kind,_=checked(t)
    return steps if kind=='known' else None
def search(s):
    return (s and len(s)==2 and s[0]==['go','wikipedia.org'] and s[1][0]=='search'
        and len(s[1])==2 and bool(s[1][1]))
def bounded(a,b):
    return a if search(a) and a==b else None
def classify(s,want):
    if s==want:return 'exact'
    return 'wrong' if s else 'hold'
def run(text,query,tag):
    s=parse(text)
    if not search(s):return dict(result='no_eligible_route',steps=s)
    CASES[tag]=([dict(kind='final',text=text)],['/wiki','/wiki/find?'+query],0)
    with contextlib.redirect_stdout(sys.stderr):r=trial(tag,os.environ['CU_CHROMIUM'])
    if r['why']:raise RuntimeError(r['why'])
    return dict(expected=r['want'],received=r['pages'],result=r['result'],asks=len(r['asks']))
if __name__=='__main__':
    if '--typed' in sys.argv:
        for i,(t,q) in enumerate([plan['development'],*plan['heldout']]):
            print(json.dumps(dict(index=i,text=t,steps=parse(t),browser=run(t,q,'reference'))),flush=True)
    else:
        saved={r['voice']:r for r in map(json.loads,(here.parent/'additional.jsonl').read_text().splitlines()) if r['source']==plan['development'][0]}
        existing={r['voice']:r for r in map(json.loads,(here.parent/'long.jsonl').read_text().splitlines())}
        rows=list(map(json.loads,(here/'decoded.jsonl').read_text().splitlines()))
        assert len(rows)==14 and len({(r['text'],r['voice']) for r in rows})==14
        for r in rows:
            t=r['text'];v=r['voice']
            dev=t==plan['development'][0]
            q=dict([plan['development'],*plan['heldout']])[t]
            want=[['go','wikipedia.org'],['search',q]]
            typed=parse(t)
            heard=saved[v]['heard'] if dev else r['original']
            a,b=parse(heard),parse(r['slow'])
            decision=bounded(a,b)
            # Identical decisions share one receiver observation.
            before=existing[v] if dev else run(heard,q,'decoded')
            if dev:assert heard==r['original']
            origin='typed_parse_miss' if typed!=want else ('recognized_correctly' if a==want else 'recognition_changed_intent')
            print(json.dumps(dict(split='development' if dev else 'heldout',voice=v,text=t,want=want,typed=typed,heard=heard,
                first=a,second=b,origin=origin,before=classify(a,want),after=classify(decision,want),
                receiver=before,after_receiver='same' if decision else 'withheld by offline policy')),flush=True)
