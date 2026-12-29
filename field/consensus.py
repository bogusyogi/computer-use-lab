"""Paired offline arbitration rules, no calls. Answer agreement cannot authorize an effect."""
from pathlib import Path
from collections import Counter
import json,sys
base=Path(sys.argv[1])
def rows(folder,arm):return json.loads((base/folder/(arm+'.json')).read_text())['rows']
def grade(want,got):
    if got==want:return 'right'
    if got=='ask':return 'unneeded_question'
    return 'guess' if want=='ask' else 'wrong'
for folder in ('point','point2','point3'):
    code=rows(folder,'code')
    assert len(code)==len({r['id'] for r in code})==120
    for name in ('qwen','lfm3','qwen2b','qwen4b'):
        model=rows(folder,name+'-model')
        hybrid=rows(folder,name+'-both')
        assert len(code)==len(model)==len(hybrid)
        stats={k:Counter() for k in ('code','model','hybrid','require_agreement')}
        for a,b,c in zip(code,model,hybrid):
            assert all(a[k]==b[k]==c[k] for k in ('id','want','said'))
            picks=(a['got'],b['got'],c['got'],a['got'] if a['got']==b['got'] else 'ask')
            for counter,pick in zip(stats.values(),picks):
                counter[grade(a['want'],pick)]+=1
        print(json.dumps(dict(set=folder,model=name,results=stats)))
