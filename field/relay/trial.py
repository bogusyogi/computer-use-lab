"""Paired, passive NOCA Store recovery with real delivery-process exits. No model calls."""
import argparse
from contextlib import closing
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from bridge import HERE,ROOT,OPS,INTENTS,Stages,new_samples,provider,BASE,NS,EXPIRES
from store import Store, copy_db, upstream, SOURCE

TASK='preview'
CUTS=('before','inside','admitted','released','rollback','committed','proven')
CHANGES=('quiet','stop','expiry','clock','account','tab','permission','revision','same_line',
         'no_history','offline','cleared')


def verify():
    assert sys.platform=='linux' and threading.active_count()==1
    assert hashlib.sha256(Path(upstream.__file__).read_bytes()).hexdigest()==SOURCE
    for row in (HERE/'frozen.sha256').read_text().splitlines():
        sha,p=row.split('  ',1)
        if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=sha:
            raise ValueError('input changed '+p)


def witness(flow):
    """Independent reads of the durable app event logs and host tables."""
    results=[]
    for op,h in flow.host.items():
        with closing(provider.connect(h.receiver.path)) as db:
            assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
            events=[list(r) for r in db.execute('SELECT delivery,reference FROM events ORDER BY rowid')]
            contents=[r[0] for r in db.execute('SELECT line FROM content ORDER BY rowid')]
            receipt=db.execute('SELECT operation,intention,revision FROM effect').fetchall()
            authentic=(len(receipt)==1 and receipt[0]['operation']==op
                       and receipt[0]['intention']==provider.encoded(INTENTS[op])
                       and receipt[0]['revision']==INTENTS[op].revision+1)
            revision=db.execute('SELECT revision FROM ledger').fetchone()[0]
        with closing(h.approval.connect()) as db:
            assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
            state=db.execute('SELECT state FROM decisions WHERE id=?',(op,)).fetchone()[0]
            entries=db.execute('SELECT attempts FROM queue WHERE operation=?',(op,)).fetchall()
            charges=db.execute('SELECT count(*) FROM wake_calls WHERE id=?',(op,)).fetchone()[0]
            funds=db.execute('SELECT remaining FROM budgets WHERE task=?',(op,)).fetchone()[0]
        results.append([state,entries[0][0] if entries else None,events,contents,authentic,revision,charges,funds])
    return results


def interrupt_delivery(path,arm,op,point):
    expected=60+CUTS.index(point)
    pid=os.fork()
    if not pid:
        # No upstream runner is opened by this child. It touches only host and provider fixtures.
        def boundary(k,s):
            if (k,s)==(op,point):
                os._exit(expected)
        try:
            child=Stages(path,arm,new_samples())
            child.run({k:1 for k in OPS},boundary,op if point=='rollback' else None)
        except BaseException:
            os._exit(100)
        os._exit(101)
    status=os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])
    if status!=expected:
        raise RuntimeError(f'wrong boundary {status}/{expected}')
    return status


def perturb(samples,flow,op,change,old):
    if change=='stop':
        old.queue_control(TASK,'stop-signal','stop')
        for h in flow.host.values():
            h.stop()
    for sample in samples.values():
        if change in ('clock','account','tab','permission','expiry'):
            sample.alter(dict(clock='clock_unverified',account='account',tab='surface',
                              permission='grant',expiry='elapsed_expiry')[change])
    with closing(provider.connect(flow.host[op].receiver.path)) as db,provider.transaction(db):
        if change in ('revision','same_line','cleared'):
            db.execute('UPDATE ledger SET revision=revision+1')
        if change=='same_line':
            if db.execute('SELECT count(*) FROM content').fetchone()[0]==0:
                db.execute('INSERT INTO content VALUES (?)',(INTENTS[op].reference,))
        if change=='cleared':
            db.execute('DELETE FROM content WHERE line=?',(INTENTS[op].reference,))
        if change=='no_history':
            db.execute('UPDATE ledger SET history=history+1')
        if change=='offline':
            db.execute('UPDATE ledger SET available=0')
        if change=='permission':
            db.execute('UPDATE ledger SET permission=0')
        if change=='expiry':
            db.execute('UPDATE ledger SET clock=20')
        if change=='stop':
            db.execute('UPDATE ledger SET cancelled=1')


def trial(path,arm,op,cut,change):
    samples=new_samples()
    first=Stages(path,arm,samples)
    first.initialize()
    live=Store(path/'old',create=True)
    backup=Store(path/'second',create=True)
    live.create_task(TASK,'Local preview only','sequential')
    row=dict(arm=arm,stage=op,cut=cut,change=change)
    with live.runner(TASK) as original:
        copy_db(live.path,backup.path)
        for step,h in first.host.items():
            assert h.record_request(1,'plan-'+step)=='counted'
            live.reserve_model_request(TASK,original,2)
            live.record_audit(TASK,original,{'request':'plan-'+step})
        row['exit']=interrupt_delivery(path,arm,op,cut)
        row['before']=witness(first)
        resumed=Stages(path,arm,samples)
        perturb(samples,resumed,op,change,live)
        with backup.runner(TASK,recover=True) as fresh:
            assert any(e['kind']=='interrupted' for e in backup.events(TASK))
            row['guests']=[live.read_task(TASK)['used_requests'],backup.read_task(TASK)['used_requests']]
            row['controls']=[len(live.read_task(TASK)['requests']),len(backup.read_task(TASK)['requests'])]
            epochs={}
            row['admission']=[]
            for k,h in resumed.host.items():
                if h.approval.status()=='bound':
                    # Only unused grants are eligible for guest transfer.
                    sample=samples[k]
                    sample.value=replace(sample.value,instance='new')
                    epochs[k]=h.wake(1,'new')
                else:
                    epochs[k]=None
                old=h.record_request(1,'plan-'+k)
                planning=h.record_request(epochs[k],'plan-'+k) if epochs[k] else 'held'
                row['admission'].append([epochs[k],old,planning])
            # Already charged plans are fixed. Nothing asks the guest to re-plan.
            row['answers']=[resumed.run(epochs),resumed.run(epochs)]
            row['state']=resumed.state()
            row['after']=witness(resumed)
            row['guests'].append(backup.read_task(TASK)['used_requests'])
            backup.record_audit(TASK,fresh,{'host_verified':row['state']['verified']})
    return row


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--pilot',action='store_true')
    arg=ap.parse_args()
    verify()
    if arg.pilot:
        # Separate plumbing control uses a third interruption not present in the measured matrix.
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            root=Path(temp)
            active=Store(root/'old',create=True)
            renewed=Store(root/'new',create=True)
            active.create_task(TASK,'setup','sequential')
            with active.runner(TASK):
                copy_db(active.path,renewed.path)
                with renewed.runner(TASK,recover=True):
                    assert renewed.read_task(TASK)['used_requests']==0
            print('independent state directories and interrupted runner ready')
        return
    arg.out.mkdir(exist_ok=False)
    failures=[]
    for op in OPS:
        for cut in CUTS:
            with (arg.out/f'{op}-{cut}.jsonl').open('x') as f:
                for n,change in enumerate(CHANGES):
                    for arm in (('single','conditional') if n%2==0 else ('conditional','single')):
                        try:
                            with tempfile.TemporaryDirectory(dir=HERE) as d:
                                result=trial(Path(d),arm,op,cut,change)
                        except Exception as e:
                            result=dict(arm=arm,stage=op,cut=cut,change=change,failed=type(e).__name__)
                            failures.append(result)
                        print(json.dumps(result,sort_keys=True,separators=(',',':')),file=f,flush=True)
            print(op,cut,'paired changes',len(CHANGES),'failures',len(failures),flush=True)
    (arg.out/'failures.json').write_text(json.dumps(failures,indent=2)+'\n')
    if failures:
        raise SystemExit('recorded setup or execution failures')


if __name__=='__main__':
    main()
