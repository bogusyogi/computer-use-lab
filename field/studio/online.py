"""Replay discovery alone from complete browser observations."""
import json
from collections import Counter,defaultdict
from pathlib import Path
from cards import deck

root=Path(__file__).parent
def main():
    tasks=json.loads((root/'manifest.json').read_text())
    practice=json.loads((root/'practice.json').read_text())
    full=[r for f in (root/'raw').glob('*.jsonl') for r in map(json.loads,f.read_text().splitlines()) if r['arm']=='full']
    trace={r['unit']:r['inspect'] for r in full}
    assert len(trace)==len(full)==len(tasks)==176
    assert set(trace)=={t['id'] for t in tasks}
    scores=defaultdict(Counter)
    for schedule,rows in [('mixed',tasks),('ordered',sorted(tasks,key=lambda t:t['build']))]:
        common,versioned={},{}
        for t in rows:
            app,build,op=t['app'],t['build'],t['op']
            order,reference=deck(app,build)
            found=trace[t['id']][-1]
            assert found==reference[op] and trace[t['id']]==order[:order.index(found)+1]
            hint=practice[app]['practice'][op]
            hints=dict(cold=None,static=hint,shared=common.get((app,op),hint),
                       versioned=versioned.get((app,build,op),hint))
            reads={}
            for policy,h in hints.items():
                path=order if h is None else [h]+[s for s in order if s!=h]
                k=path.index(found)+1
                reads[policy]=k
                scores[schedule+'/'+policy].update(n=1,first=int(k==1),two=int(k<=2),reads=k)
            print(json.dumps(dict(schedule=schedule,unit=t['id'],found=found,hints=hints,reads=reads),separators=(',',':')))
            common[app,op]=versioned[app,build,op]=found
    import sys
    print(json.dumps(scores,indent=1),file=sys.stderr)
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    main()
