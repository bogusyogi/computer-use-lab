from collections import Counter
import json,sys
from pathlib import Path
if not __debug__:raise ValueError()
def read(path):return list(map(json.loads,path.read_text().splitlines()))
answers={a['key']:a for a in read(Path(__file__).with_name('answers.jsonl')) if a['key'].startswith('covered.') and a['key'].endswith('.double')}
rows=read(Path(sys.argv[1]))
arms=['ask','any','all']
assert len(rows)==24 and {(r['case'],r['arm'],r['goal']) for r in rows}=={(k,a,g) for k,v in answers.items() for a in arms for g in v['ids']}
scores={a:Counter() for a in arms}
for r in rows:
    a=r['arm']
    ids=answers[r['case']]['ids']
    assert r['peer_ok'] and r['candidates']==ids
    if a!='ask':assert r['available']==[True,False]
    correct=len(r['effects'])==1 and r['effects'][0][:2]==[r['goal'],True]
    assert (r['status']=='preview')==correct
    scores[a].update(n=1,questions=len(r['asks']),blocked_questions=int(bool(r['asks']) and r['goal']==ids[-1]),
                     complete=int(correct),wrong=len(r['effects'])-int(correct),moves=r['steps'].count('range'),
                     missed_open=int(not correct and r['goal']==ids[0]))
print(json.dumps(scores,indent=1))
