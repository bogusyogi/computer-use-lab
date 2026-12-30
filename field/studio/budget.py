"""Count the cost of discovering a new location when the read budget is binding."""
import json,sys
from pathlib import Path
from collections import Counter,defaultdict
from cards import deck
root=Path(__file__).parent
def main():
    prior=json.loads((root/'practice.json').read_text())
    tasks=json.loads((root/'manifest.json').read_text())
    receipts=[json.loads(line) for line in (root/'online.jsonl').read_text().splitlines()]
    assert len(receipts)==352
    stats=defaultdict(Counter)
    for strategy in ('restart','continue','fallback'):
        memory={}
        for t,row in zip(tasks,receipts[:176],strict=True):
            assert row['unit']==t['id'] and row['schedule']=='mixed'
            a,b,o=t['app'],t['build'],t['op']
            key=(a,b,o)
            order=deck(a,b)[0]
            first=prior[a]['practice'][o]
            path=memory.get(key,[first]+[s for s in order if s!=first])
            seen=[]
            for section in path[:4 if strategy=='fallback' else 2]:
                seen.append(section)
                if section==row['found']:break
            ok=seen[-1]==row['found']
            if ok:memory[key]=[seen[-1]]+[s for s in order if s!=seen[-1]]
            elif strategy=='continue':memory[key]=path[2:]+path[:2]
            stats[strategy].update(n=1,found=int(ok),reads=len(seen),missed=int(not ok))
            print(json.dumps([strategy,row['unit'],seen,ok],separators=(',',':')))
    print(json.dumps(stats),file=sys.stderr)
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    main()
