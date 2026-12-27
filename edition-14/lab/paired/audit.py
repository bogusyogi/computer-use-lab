"""Reconstruct the submission from independent traces. No browser or GUI needed."""
from pathlib import Path
import json,hashlib,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
import reliability

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(s):return json.loads(s,object_pairs_hook=reliability.unique_keys)
def frozen(out):
    m=parse((out/'manifest.json').read_text())
    assert digest(out/'schedule.json')==m['plan'] and parse((out/'schedule.json').read_text())==reliability.schedule()
    assert len(m['files'])==10
    for n,h in m['files'].items():assert digest(ROOT/n)==h,n
    assert m['deadline_ms']==10

def controls(out):
    rows=[parse(s) for s in (out/'controls.jsonl').read_text().splitlines()]
    assert len(rows)==16
    for i,d in enumerate(reliability.ROUTES):
        section=rows[i*8:i*8+8]
        for x,fault in zip(section,['ordinary','lost_reply',*reliability.FAULTS,'stale']):
            assert x['route']==d and x['fault']==fault
            if fault=='stale':
                assert x['status']=='stale' and not x['after']['clicks'] and not any(x['after']['values'])
                assert x['before']['key']!=x['after']['key']
            else:
                n=1 if fault in ('ordinary','lost_reply') else 2
                assert x['after']['values'][0]==n and x['after']['changes']==[[x['target'],j] for j in range(n)]
                assert x['after']['clicks']==[x['target']]*n
                assert len([e for e in x['timeline'] if e[0]=='dispatch'])==n
        assert [x['guard'] for x in section[:-1]]==['effect']*2+['request']*5

def assemble(x,assignment):
    assert {k:x[k] for k in assignment}==assignment and x['guard']=='effect'
    k=x['target']
    d=x['route']
    f=x['fault']
    z=[0,0] if d=='native' else [0]
    assert x['before']==dict(key=k,values=z,clicks=[],changes=[],pending=0)
    t=x['timeline']
    a=x['after']
    b=x['pre_drain']
    assert a==dict(key=k,values=[1]+z[1:],clicks=[k],changes=[[k,0]],pending=0)
    assert x['journal']==[[k,'A','consumed']]
    expected=[['first','try','A','reserved',k]]
    if f=='reservation_race':expected+=[['rival','try','B','blocked','reserved']]
    expected+=[['dispatch','A',d,k]]
    if f=='delayed_commit':
        assert b==dict(key=k,values=z,clicks=[k],changes=[],pending=1)
        assert t[3][0]=='expired_ms' and type(t[3][1]) is int and t[3][1]>=10
        expected+=[['read',0],['expired_ms',t[3][1]],['worker_result','A','pending'],['read',0],
                   ['rival','try','B','blocked','reserved']]
    else:
        assert b==a
        if f=='worker_crash':
            expected+=[['killed',-9],['first','lookup','A','state','reserved'],['read',1],
                       ['first','try','B','blocked','reserved']]
        else:
            expected+=[['read',1],['worker_result','A','observed']]
            if f!='reservation_race':
                expected+=[['drop_and_reconnect'],['read',1],['first','try','A' if f=='lost_reply' else 'B','blocked','consumed']]
    if f in ('delayed_commit','worker_crash'):
        expected+=[['first','lookup','A','state','reserved'],['first','settle','A','settled',1]]
    else:expected+=[['first','lookup','A','state','consumed']]
    assert t==expected,(k,t)
    dispatches=[e[3] for e in t if e[0]=='dispatch']
    assert dispatches==a['clicks']
    return dict(**assignment,trace='traces.jsonl#L'+str(x['trial']),injected=True,challenged=True,
                complete=True,delivery='confirmed',reconciled=True,dispatches=dispatches,
                effects=[v[0] for v in a['changes']],before=x['before']['values'][0],after=a['values'][0])

def check(out,smoke=False,write=False):
    if not __debug__:raise RuntimeError("Normal Python assertions required")
    frozen(out)
    controls(out)
    rows=[parse(s) for s in (out/'traces.jsonl').read_text().splitlines()]
    plan=reliability.schedule()
    if smoke:plan=plan[:10]
    assert len(rows)==len(plan)
    runs=[assemble(x,y) for x,y in zip(rows,plan)]
    if smoke:
        print('Wiring check',len(runs))
        return
    data=dict(dataset='target',cohort='linux-gtk-chromium-01',configuration=digest(out/'manifest.json'),
              observer='driver plus GTK signals or Chromium events, ledger and drain',runs=runs)
    if write:
        with (out/'results.json').open('x') as f:json.dump(data,f,separators=(',',':'))
    assert parse((out/'results.json').read_text())==data
    report=reliability.score(data)
    assert report['eligible_for_review']
    return report

if __name__=='__main__':print(check(Path(sys.argv[1])))
