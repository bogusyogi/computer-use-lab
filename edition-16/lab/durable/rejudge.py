"""Put today's stricter judge over every kept recording. python3 -B rejudge.py, from the package folder. Reads only."""
import json,sys,gzip,zipfile,io
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
sys.path.insert(0,'lab/durable')
import oracle
c=Counter();bad=[]
def look(o,src):
    if isinstance(o,list):
        for x in o:look(x,src)
    elif isinstance(o,dict):
        tr=o.get('after') if isinstance(o.get('after'),dict) and 'commits' in o.get('after',{}) else o.get('final')
        if isinstance(tr,dict) and 'commits' in tr and 'inputs' in tr and isinstance(o.get('rows'),list) and 'result' in o:
            t=o.get('target') or tr.get('object')
            r=oracle.judge(t,tr,o['rows'],o.get('stop_mark'))
            v=o.get('variant','guarded')
            new=[f for f in r['faults'] if f in('unknown_operation','receipt_without_effect','effect_after_release','receipt_mismatch')]
            c[src.split('/')[-1][:40],v if v=='guarded' else 'control','NEW '+','.join(new) if new else 'no new fault',any(x[1] for x in tr['commits'])]+=1
            if new and v=='guarded':bad.append((src,o.get('id'),o.get('scenario') or o.get('case'),new,o['result']))
        else:
            for x in o.values():look(x,src)
for f in Path('lab/durable').glob('recorded*/**/*'):
    if f.suffix=='.json':look(json.load(open(f)),str(f))
    elif f.suffix=='.jsonl':[look(json.loads(l),str(f)) for l in open(f) if l.strip()]
    elif f.suffix=='.gz':
        s=gzip.open(f,'rt').read()
        try:look(json.loads(s),str(f))
        except ValueError:[look(json.loads(l),str(f)) for l in s.splitlines() if l.strip()]
t=Counter()
for (s,v,n,k),x in c.items():t[v,n,'keyed effect' if k else 'unkeyed or none']+=x
for k,x in sorted(t.items()):print(k,x)
print('files',len({k[0] for k in c}));print('guarded with new faults',len(bad),bad[:8])
