"""Check each scheduled release and both independent app ledgers."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys


def verify(rows):
    operations=['archive','note']
    keys=list(product(operations,[False,True],['none','first','both','stop']))
    assert [(r['op'],r['serial'],r['cut']) for r in rows]==keys
    results={False:Counter(),True:Counter()}
    for r in rows:
        op=r['op']
        idx=operations.index(op)
        serialized=r['serial']
        fault=r['cut']
        s=results[serialized]
        wanted=[41 if fault in ('first','both') else 0,
                12 if serialized else 42 if fault=='both' else 0]
        assert r['exits']==wanted
        current=r['during']['records'][idx]
        assert current['attempts']==(1 if serialized or fault=='stop' else 2)
        finished=fault!='stop' and (fault!='both' or serialized)
        assert r['after']['verified']==finished
        for time in ('during','before','after'):
            for i,record in enumerate(r[time]['records']):
                assert record['charge']==1 and (record['attempts'] or 0)<=2
                assert len(record['events'])==len(record['receipt'])==len(record['lines'])<=1
                if record['events']:
                    target=['marked:41','reference:41'][i]
                    assert record['events'][0][1]==target and record['lines']==[target]
                    assert record['receipt']==[operations[i]]
                assert (record['status']!='accepted' or record['events'])
                if time=='after':
                    assert bool(record['events'])==(finished or i<idx)
        s.update(dict(n=1,verified=finished,eligible=fault!='stop',late_after_stop=bool(
            fault=='stop' and r['after']['records'][idx]['events']),
            double_reservation=current['attempts']==2,
            busy=r['exits'][1]==12,exhausted=not finished and fault!='stop'))
    return {'coordinated' if k else 'uncoordinated':v for k,v in results.items()}


if __name__=='__main__':
    print(json.dumps(verify(list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))),
                     sort_keys=True,indent=2))
