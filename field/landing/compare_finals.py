"""Join the original renderer trace with a fresh queue decision on the same synthetic transcript."""
from collections import Counter
import json
from pathlib import Path
import sys
from matrix import HERE,INPUT,ROOT,tasks,lines,digest
sys.path[:0]=[str(ROOT/'journey'),str(INPUT)]
from replay import simulate,offline


def changes(path):
    original={r['id']:r for p in sorted((HERE/'finals').glob('*.jsonl')) for r in lines(p)}
    assert len(original)==592
    compact=[]
    for t in tasks('finals'):
        prior=original[t['uid']]
        assert 'error' not in prior and prior['final']==digest(t['words'])
        result=simulate(t['words'],'current')
        assert not result['duplicate_changed']
        old='other' if prior['admitted'] else 'stop' if prior['stops'] else 'hold'
        compact.append([t['uid'],old,result['outcome'],int(prior['asked']),int(result['asked'])])
    with path.open('x') as f:
        for r in compact:print(json.dumps(r,separators=(',',':')),file=f)
    print('old/new',Counter((a,b) for _,a,b,_,_ in compact))


if __name__=='__main__':
    sys.addaudithook(offline)
    changes(Path(sys.argv[1]))
