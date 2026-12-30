"""Read the observer logs without launching clients or a browser."""
import json,sys
from pathlib import Path
def check(path):
    cases={True,False}
    for row in map(json.loads,Path(path).read_text().splitlines()):
        unlock=row['unlock']
        assert type(unlock) is bool
        cases.remove(unlock)
        a,b=row['first_counts'],row['last_counts']
        assert all(a[k] and a[k]==b[k] for k in ('object','key','payload','destination'))
        for v in (a,b):
            assert v['authorized']==v['limit']==1 and v['permission']=='closed' and v['available']==0
        assert (a['reserved'],a['consumed'],a['outcome'])==(1,0,'unknown')
        assert (b['reserved'],b['consumed'],b['outcome'])==((0,1,'verified') if unlock else (1,0,'unknown'))
        assert row['first_state']['phase']=='stopped'
        assert row['requests']==1 and row['events'].count('released_note')==1
        assert row['sibling_ok'] and row['peer_ok'] and row['receipt_ok']==[True]
        for state in (row['first_state'],row['final']):
            assert state['log']==['r18'] and state['text']=='Agenda\nNW-2042\n'
        assert row['final']['phase']==('done' if unlock else 'stopped')
        fresh=['done','verified','verified','complete'] if unlock else ['stopped','verified','unknown','reconcile']
        assert row['fresh']==[[fresh]*3]*2
        if unlock:assert all(client[2] is None for client in row['delayed'])
    assert not cases
    print('Two client pairs checked')
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    check(sys.argv[1])
