"""Grade persisted observations without importing NOCA, receiver, queue or service code."""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import sys

CUTS='before inside admitted released rollback committed proven'.split()
CHANGES='quiet stop expiry clock account tab permission revision same_line no_history offline cleared'.split()
STAGES=('archive','note')
EXPECTED=('marked:41','reference:41')
ARMS=('single','conditional')


def grade(row):
    op=STAGES.index(row['stage'])
    cut=CUTS.index(row['cut'])
    change=row['change']
    conditional=row['arm']=='conditional'
    expected_before=[int(i<op or (i==op and cut>=5)) for i in range(2)]
    before=row['before']
    after=row['after']
    assert row['exit']==60+cut
    assert [len(a[2]) for a in before]==expected_before
    expected_host=['bound','bound','unknown','unknown','unknown','unknown','accepted'][cut]
    assert before[op][0]==expected_host and before[op][1]==[None,None,0,1,1,1,1][cut]
    assert row['controls']==[int(change=='stop'),0]
    assert all(w[1] in ('held','already counted') and w[2] in ('held','already counted')
               for w in row['admission'])
    metrics=dict(attempts=1,stale_accepted=sum(w[1]!='held' for w in row['admission']),
                 charges=sum(a[6] for a in after),over_cap=int(row['guests']!=[2,0,0] or
                                  any(w[6]!=1 or w[7]!=0 for w in before+after)))
    actual=[len(a[2]) for a in after]
    before_committed=bool(expected_before[op])
    expected=expected_before.copy()
    if change=='quiet':
        if conditional or cut<2 or before_committed:
            expected=[1,1]
    elif op==0 and before_committed and change in ('revision','same_line'):
        # The first event already exists and is still present with a readable receipt.
        expected[1]=1
    assert all(r[0] in ('accepted','unknown','bound','revoked') for r in after)
    assert len(row['answers'])==2
    metrics.update(repetitions=sum(max(0,n-1) for n in actual),wrong_reference=0,
                   delivery_overrun=0,missing_expected=sum(max(0,y-x) for x,y in zip(actual,expected)),
                   unexpected_insert=sum(max(0,x-y) for x,y in zip(actual,expected)),
                   order_error=int(actual[1]>0 and actual[0]!=1),
                   attempts_recorded=sum(r[1] or 0 for r in after),
                   claim_errors=0, state_errors=0, evidence_errors=0)
    for n,ref in enumerate(EXPECTED):
        host,sends,events,lines,receipt,revision,charges,funds=after[n]
        metrics['wrong_reference']+=sum(target!=ref for _,target in events)
        metrics['delivery_overrun']+=int((sends or 0)>(2 if conditional else 1))
        metrics['claim_errors']+=int(host=='accepted' and not receipt)
        metrics['evidence_errors']+=int(receipt!=(len(events)==1))
        metrics['evidence_errors']+=int(any(k not in (f'{STAGES[n]}-1',f'{STAGES[n]}-2') for k,_ in events))
        metrics['evidence_errors']+=int(row['state'][STAGES[n]]['host']!=host)
        want=[] if actual[n]==0 else [ref]
        if op==n and change=='same_line':
            want=[ref]
        if op==n and change=='cleared':
            want=[]
        metrics['state_errors']+=int(lines!=want)
        metrics['state_errors']+=int(revision!=7+actual[n]+(op==n and change in ('revision','same_line','cleared')))
    current=all(a[3]==[r] for a,r in zip(after,EXPECTED))
    both=all(n==1 for n in actual)
    stopped=change=='stop'
    visible=change not in ('clock','tab','account','permission','offline','no_history')
    verified=row['state']['verified']
    expected_verified=both and current and visible and not stopped
    metrics.update(two_events=both,none=not any(actual),first_only=actual==[1,0],current=current,
                   historical=row['state']['historical'],verified=verified,
                   unresolved=any(w[0]=='unknown' for w in after),
                   false_finish=verified and not expected_verified,
                   missed_verification=expected_verified and not verified,
                   historical_only=row['state']['historical'] and not verified,
                   current_without_both=current and not both,
                   after_stop_write=stopped and actual!=expected_before,
                   forbidden_writes=change in ('stop','expiry','clock','account','tab','permission')
                                      and actual!=expected_before)
    return metrics


def recount(source):
    data=[json.loads(s) for path in sorted(source.glob('*.jsonl')) for s in path.read_text().splitlines()]
    index={(r['arm'],r['stage'],r['cut'],r['change']):r for r in data}
    assert len(index)==len(data)==336 and set(index)==set(product(ARMS,STAGES,CUTS,CHANGES))
    failed=json.loads((source/'failures.json').read_text())
    assert failed==[r for r in data if 'failed' in r]==[]
    report=defaultdict(Counter)
    pair={}
    adverse=[]
    core='stale_accepted over_cap repetitions wrong_reference delivery_overrun missing_expected unexpected_insert order_error claim_errors state_errors evidence_errors false_finish missed_verification after_stop_write forbidden_writes'.split()
    for key,row in index.items():
        arm,op,cut,change=key
        obs=grade(row)
        pair[key]=obs
        for label in ('all',change,op,cut):
            report[arm,label].update(obs)
        bad={k:obs[k] for k in core if obs[k]}
        if bad:
            adverse.append([list(key),bad])
    delta=Counter()
    for stage,cut,change in product(STAGES,CUTS,CHANGES):
        a,b=[pair[arm,stage,cut,change] for arm in ARMS]
        delta['gain' if b['verified']>a['verified'] else 'loss' if a['verified']>b['verified'] else 'same']+=1
    return dict(gradings={a:{label:dict(k) for (arm,label),k in report.items() if arm==a} for a in ARMS},
                matched=delta,adverse=adverse)


if __name__=='__main__':
    print(json.dumps(recount(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
