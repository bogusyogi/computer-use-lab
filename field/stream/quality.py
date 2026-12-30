"""Use the same clarification rules as the frozen two-turn benchmark."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'holdout'))
from score import grade

def marks(family,first,second,truth):
    if family=='preview':
        g=grade(truth,first,second)
        return dict(n=1,exact=int(g['first_exact']),success=int(g['success']),
                    wrong=int(g['wrong']),excess=g['excess'])
    if second is not None or family not in ('point','point2','point3'):raise ValueError(family)
    target=truth['first']
    return dict(n=1,exact=int(first==target),success=int(first==target),
                wrong=int(first!='ask' and first!=target),excess=int(first=='ask' and first!=target))

if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    ambiguous=dict(first='ask',target=3)
    clear=dict(first=3,target=3)
    assert marks('preview',3,None,ambiguous)==dict(n=1,exact=0,success=0,wrong=1,excess=0)
    assert marks('preview','ask',3,ambiguous)==dict(n=1,exact=1,success=1,wrong=0,excess=0)
    assert marks('preview','ask','ask',clear)==dict(n=1,exact=0,success=0,wrong=0,excess=2)
    assert marks('point','ask',None,ambiguous)['success']==1
    print('4 scoring controls passed')
