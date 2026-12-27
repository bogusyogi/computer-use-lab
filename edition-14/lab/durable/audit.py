"""Rebuild a durable campaign's submission from its traces. Needs no browser, GUI or running service.

python3 -B audit.py DIR
"""
import json,sys
from collections import Counter
from pathlib import Path
from oracle import judge
import shards
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
import reliability
parse=lambda s:json.loads(s,object_pairs_hook=reliability.unique_keys)
def frozen(out,current=True):
    m=parse((out/'manifest.json').read_text())
    assert shards.sha(out/'schedule.json')==m['plan'] and parse((out/'schedule.json').read_text())==reliability.schedule(),'schedule changed'
    for n,h in (m['files'].items() if current else ()):assert shards.sha(ROOT/n)==h,n+' changed after the freeze'
    return m
def injected(x):
    """True only if the injector's own record shows that the scheduled fault was applied."""
    log={e[0]:e[1:] for e in x['timeline']}
    if x['fault']=='lost_reply':
        d=log.get('disconnected',[None])[0]
        return bool(d) and d['replies_read']==0 and d['socket_closed'] is True and bool(d['request'])
    if x['fault']=='new_request':
        ids=log.get('requests',[None])[0]
        return bool(ids) and len(set(ids))==2 and log.get('first')==['confirmed']
    if x['fault']=='worker_crash':return log.get('killed')==[-9,['reserved']] and 'generation' in log
    if x['fault']=='delayed_commit':return log.get('before_drain')==[dict(count=0,pending=1),['reserved']]
    if x['fault']=='reservation_race':
        ids=log.get('stalled',[None])[0]
        return bool(ids) and len(ids)==2
    return False
def challenged(x):
    """True only if the guard had to act on the fault, as the recorded timeline shows."""
    log={e[0]:e[1:] for e in x['timeline']}
    if not injected(x):return False
    blocked=log.get('after_drain')==['occupied']
    if x['fault']=='lost_reply':return blocked and log.get('same_id')==['replayed']
    if x['fault']=='new_request':return blocked and log.get('fresh_id')==['occupied'] and log.get('rival')==['occupied']
    if x['fault']=='worker_crash':return (blocked and log.get('killed')==[-9,['reserved']] and log.get('same_id') in (['replayed'],['uncertain_check_status'])
                                          and log.get('fresh_id')==['occupied'])
    if x['fault']=='delayed_commit':return (blocked and log.get('first')==['uncertain_check_status'] and log.get('fresh_id')==['occupied'] and log.get('rival')==['occupied']
                                            and log.get('before_drain')==[dict(count=0,pending=1),['reserved']])
    if x['fault']=='reservation_race':return blocked and log.get('race')==[['confirmed','occupied']]
def assemble(x,plan):
    """A failed or missing observation stays in the submission as a failure. It is never dropped."""
    assert {k:x[k] for k in plan}==plan,'schedule mismatch'
    base=dict(plan,trace='traces.jsonl#L'+str(plan['trial']))
    if x['result']=='error':return dict(base,injected=False,challenged=False,complete=False,reconciled=False,delivery='unknown',dispatches=None,effects=None,before=None,after=None)
    t=x['target']
    assert judge(t,x['after'],x['rows'])==dict(result=x['result'],faults=x['faults']),'verdict does not follow from the trace'
    assert x['before']['count']==0 and not x['before']['inputs'] and not x['before']['commits'],'dirty start'
    done=x['result']=='verified'
    return dict(base,injected=injected(x) is True,challenged=challenged(x) is True,complete=not x['after']['pending'],reconciled=all(r[1]!='reserved' for r in x['rows']),
                delivery='confirmed' if done else 'unknown',dispatches=[i[0] for i in x['after']['inputs']],effects=[c[0] for c in x['after']['commits']],before=x['before']['count'],after=x['after']['count'])
def check(out,write=False,current=True):   # current=False replays a recording made by an earlier edition's code.
    if not __debug__:raise RuntimeError('Normal Python assertions required')
    m=frozen(out,current)
    rows=[parse(s) for s in (out/'traces.jsonl').read_text().splitlines()]
    plan=reliability.schedule()
    assert len(rows)==len(plan),'missing rows'
    data=dict(dataset='target',cohort=m['cohort'],configuration=shards.sha(out/'manifest.json'),observer=m['observer'],runs=[assemble(x,p) for x,p in zip(rows,plan)])
    text=json.dumps(data,separators=(',',':'))
    if write:
        with (out/'results.json').open('x') as f:f.write(text)
    assert (out/'results.json').read_text()==text,'results do not follow from the traces'
    ends=parse((out/'shards.json').read_text())
    assert sorted(e['shard'] for e in ends)==sorted({x['shard'] for x in rows}),'a shard has no closing record'
    assert all(e['store']['integrity']=='ok' for e in ends)
    crashes=sum(x['fault']=='worker_crash' for x in rows)
    score=reliability.score(data)
    return dict(score,outcomes={r:dict(Counter(x['result'] for x in rows if x['route']==r)) for r in reliability.ROUTES},crash_restarts=crashes,
                store_generations=sum(e['store']['generation'] for e in ends),operations={k:sum(e['store']['operations'].get(k,0) for e in ends) for k in ('reserved','consumed','released')})
if __name__=='__main__':
    r=check(Path(sys.argv[1]))
    print(json.dumps(r,indent=1))
    raise SystemExit(0 if r['eligible_for_review'] else 1)
