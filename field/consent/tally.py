"""Rescore a stored choice, grant or cancellation without consulting a browser."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from decisions import ROUTES,CONTEXTS,heard,speech,kind


def tally(inputs,rows):
    def get(name):return iter(map(json.loads,(rows/(name+'.jsonl')).read_text().splitlines()))
    logs={m:get(m) for m in ROUTES}
    stats=defaultdict(Counter)
    rejected=defaultdict(Counter)
    speaker=defaultdict(Counter)
    unexpected=[]
    for uid,v,want,s,record in heard(inputs):
        for method in ROUTES:
            for mode in CONTEXTS if want=='allow' else ('current',):
                key,voice,context,answer,got,kind_of_answer,*raw=next(logs[method])
                assert (key,voice,context)==(uid,v,mode) and got==kind(*raw)
                assert speech(s,record,method)==answer
                ask=kind_of_answer in ('ask','restate')
                if mode!='current':
                    rejected[method+'/'+mode].update(n=1,grants=got=='allow',changed=got!='hold',
                          presented=bool(answer),asked=ask,refused=kind_of_answer=='refused')
                    continue
                wrong=got!='hold' and got!=want
                counts=Counter(n=1,goal=want!='hold',allow=want=='allow',do_not_allow=want!='allow',
                   accepted=want==got=='allow',missed=want=='allow' and got!='allow',
                   unintended=got=='allow' and want!='allow',cancelled=got==want=='cancel',
                   picked=got==want=='sales',held=got==want=='hold',exact=got==want,wrong=wrong,
                   missed_change=got=='hold' and want!='hold',other_error=wrong and got!='allow',
                   transcript=answer==s,restated=kind_of_answer=='restate',asked=kind_of_answer=='ask',
                   extra=ask and want!='hold',silent=answer is None)
                speaker[method+'/'+v].update(counts)
                stats[method].update(counts)
                if wrong:unexpected.append([uid,v,method,s,answer,want,got])
    assert all(next(lines,None) is None for lines in logs.values())
    for c in stats.values():
        assert c['n']==160==c['exact']+c['wrong']+c['missed_change']
        assert c['goal']==64 and c['allow']==32
    return dict(arms=stats,by_voice=speaker,context=rejected,errors=unexpected)


if __name__=='__main__':
    if not __debug__:raise ValueError('use assertions')
    print(json.dumps(tally(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=1))
