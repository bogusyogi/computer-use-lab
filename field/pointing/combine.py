"""Score additional structural proposals without changing the original or vector baselines."""
import json
import sys
from collections import Counter
from sources import BASE,load,tally,offline
from relations import refine


def summarize(data):
    out={}
    for name,result in data['sets'].items():
        rows,truth,_,hashes=load(name)
        assert all(data['files'][k]==v for k,v in hashes.items())
        scores={k:[] for k in ('relations','relations_vectors','relations_confirmed')}
        changed=[]
        for r,(uid,_,pred,_,_) in zip(rows,result['rows']):
            assert r['id']==uid
            pick,why=refine(r,pred['current'])
            scores['relations'].append(pick)
            scores['relations_vectors'].append(pred['vectors'] if why=='base' else pick)
            scores['relations_confirmed'].append(pred['vector_confirmed'] if why=='base' else pick)
            if why!='base':
                changed.append([uid,why,pred['current'],pick])
        disabled=[i for i,r in enumerate(rows) if r.get('undo') is False]
        out[name]=dict(scores={k:tally(p,truth) for k,p in scores.items()},
                       undo_disabled={k:tally([p[i] for i in disabled],[truth[i] for i in disabled]) for k,p in scores.items()},
                       changes=changed)
    return out


if __name__=='__main__':
    sys.addaudithook(offline)
    print(json.dumps(summarize(json.loads((BASE/sys.argv[1]).read_text())),indent=2))
