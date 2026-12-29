"""Counterfactual single-member lookups. Never change primary OCR results or dispatch."""
from collections import Counter,defaultdict
import json
from pathlib import Path
from readback import PAIRS, check, text, single, edit


def evaluate(path):
    check(path)
    arms=defaultdict(Counter)
    detail=[]
    for line in path.read_text().splitlines():
        row=json.loads(line)
        i,j=row['pair'],row['side']
        actual,absent=[PAIRS[i][k].casefold() for k in (j,1-j)]
        assert actual==row['source'][0].casefold() and actual!=absent
        top=row['mode7']
        tok=single(top)
        distance=edit(actual,absent)
        methods={'raw':text(top),'75':tok,'both':tok if single(row['mode8'])==tok else None,
                 'catalogue':tok if distance>2 else None,'provider':actual}
        for value in (85,90,95,99):
            methods[str(value)]=tok if tok and top[0][1]>=value else None
        outcomes={}
        for key,word in methods.items():
            score=Counter(queries=2,positive=1,missing=1,correct=word==actual,
                          lost=word!=actual,false_positive=word==absent,
                          held_missing=word!=absent and key!='provider',
                          proven_missing=key=='provider',proposed=word in (actual,absent))
            arms[key].update(score)
            arms[key+('/similar' if i<6 else '/ordinary')].update(score)
            outcomes[key]='correct' if word==actual else 'false_positive' if word==absent else 'no_pick'
        detail.append([row['font'],i,j,actual,absent,distance,top,outcomes])
    for data in arms.values():
        assert data['correct']+data['false_positive']==data['proposed']
        assert data['proven_missing']+data['held_missing']+data['false_positive']==data['missing']
        data['false_per_proposed']=round(data['false_positive']/data['proposed'],6) if data['proposed'] else None
    return dict(arms=arms,rows=detail)


if __name__=='__main__':
    print(json.dumps(evaluate(Path(__file__).resolve().with_name('type.jsonl')),sort_keys=True,separators=(',',':')))
