"""Top-k retrieval is a read-only diagnostic and never selects a card."""
from collections import Counter
from pathlib import Path
import json
import sys
from bench import encoded,tasks
from routes import OffsetReader,display
from retrieve import content,score


def ranks(nums):
    return [1+sum(y>x for y in nums) if x>0 else None for x in nums]


def shortlist(values):
    ids=sorted([i for i,x in enumerate(values,1) if x>0],key=lambda i:-values[i-1])
    counts=Counter(values[i-1] for i in ids)
    positions=ranks(values)
    tied=any(positions[i-1]<=3<positions[i-1]+counts[values[i-1]]-1 for i in ids)
    shown=[i for i in ids if positions[i-1]+counts[values[i-1]]-1<=3]
    sole=ids[0] if ids and counts[values[ids[0]-1]]==1 else None
    return [sole,shown,tied]


def lists(input_row,vec):
    q=content(input_row['query'])
    labels=[content(display(k)) for k in input_row['items']]
    def compute(v):
        if not q or (v is not None and not all(w in v for w in q)):
            return [0.0]*len(labels)
        return [round(score(q,m,v),6) for m in labels]
    lexical,semantic=compute(None),compute(vec)
    joint=[sum(1/(60+x) for x in pair if x is not None) for pair in zip(ranks(lexical),ranks(semantic))]
    return [input_row['id'],shortlist(lexical),shortlist(semantic),shortlist(joint)]


def tests():
    assert shortlist([0,0,0])==[None,[],False]
    assert shortlist([0,.3,.2,0,.4])==[5,[5,2,3],False]
    assert shortlist([.1,.3,.2,.1])==[2,[2,3],True]
    assert shortlist([.1,.1,.1,.1])==[None,[],True]
    assert shortlist([.1,.1,.1])==[None,[1,2,3],False]
    print('five tie and availability checks passed')


if __name__=='__main__':
    if sys.argv[1:]==['--test']:
        tests()
    else:
        vec=OffsetReader(Path(sys.argv[1]))
        try:
            with Path(sys.argv[2]).open('xb') as f:
                for task in tasks():
                    f.write(encoded(lists(task,vec)))
            print(vec.metrics())
        finally:
            vec.close()
