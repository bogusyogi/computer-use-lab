"""Benign SQLite jobs only. Observe races and late stops on a disposable pair of providers."""
from contextlib import closing,contextmanager
from collections import Counter
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from bridge import Stages,OPS,INTENTS,HERE,new_samples,provider
from wire import Approval
from evidence import offline

EPOCHS={op:1 for op in OPS}
def noop(*args):
    return None


@contextmanager
def start(arm):
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        f=Stages(d,arm,new_samples())
        f.initialize()
        for op in OPS:
            assert f.host[op].record_request(1,'plan-'+op)=='counted'
        yield f


def ready(f,op):
    if op=='note':
        assert f.advance('archive',1,noop)=='proven'


def inspect(f):
    records=[]
    for op in OPS:
        h=f.host[op]
        with closing(provider.connect(h.receiver.path)) as db:
            events=[list(r) for r in db.execute('SELECT delivery,reference FROM events')]
            lines=[r[0] for r in db.execute('SELECT line FROM content')]
            receipts=[r[0] for r in db.execute('SELECT operation FROM effect')]
            assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
        with closing(h.approval.connect()) as db:
            row=db.execute('SELECT attempts FROM queue WHERE operation=?',(op,)).fetchone()
            spent=db.execute('SELECT count(*) FROM wake_calls WHERE id=?',(op,)).fetchone()[0]
            assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
        records.append(dict(events=events,lines=lines,receipt=receipts,charge=spent,
                            status=h.approval.status(),attempts=row[0] if row else None))
    return dict(records=records,verified=f.state()['verified'],historical=f.state()['historical'])


def race(arm,stage,index):
    with start(arm) as flow:
        if stage!='cold':
            ready(flow,stage)
            assert flow.admit(stage,1,noop)
        # Four processes open the same files, with independent SQLite connections.
        r,w=os.pipe()
        ack,signal=os.pipe()
        kids=[]
        for _ in range(4):
            pid=os.fork()
            if pid==0:
                try:
                    os.close(w)
                    os.close(ack)
                    local=Stages(flow.root,arm,new_samples())
                    os.write(signal,b'1')
                    os.close(signal)
                    if os.read(r,1)!=b'G':
                        os._exit(21)
                    os.close(r)
                    statuses=[h.record_request(1,'plan-'+k) for k,h in local.host.items()]
                    if not set(statuses)<={'already counted','held'}:
                        os._exit(22)
                    local.run(EPOCHS)
                    os._exit(0)
                except BaseException:
                    os._exit(23)
            kids.append(pid)
        os.close(r)
        os.close(signal)
        waiting=sum(len(os.read(ack,1)) for _ in kids)
        os.close(ack)
        if waiting==4:
            os.write(w,b'GGGG')
        os.close(w)
        codes=[os.waitstatus_to_exitcode(os.waitpid(kid,0)[1]) for kid in kids]
        return dict(arm=arm,prior=stage,index=index,ready=waiting,exits=codes,**inspect(flow))


def halt(op,cooperative,cut):
    with start('conditional') as f:
        ready(f,op)
        def act(stage,when):
            if stage==op and when==cut:
                for h in f.host.values():
                    h.stop()
                if cooperative:
                    with closing(provider.connect(f.host[op].receiver.path)) as db:
                        db.execute('UPDATE ledger SET cancelled=1')
        reply=f.advance(op,1,act)
        f.run(EPOCHS)
        return dict(stage=op,cooperative=cooperative,cut=cut,reply=reply,**inspect(f))


def setup_quota(db,event,big):
    """SQLite applies a connection-local page limit to this fixture file only."""
    db.execute('CREATE TABLE IF NOT EXISTS volume(payload BLOB)')
    db.execute('PRAGMA temp_store=MEMORY')
    pages=db.execute('PRAGMA page_count').fetchone()[0]
    size=db.execute('PRAGMA page_size').fetchone()[0]
    assert db.execute('PRAGMA max_page_count='+str(pages)).fetchone()[0]==pages
    payload=(pages+1)*size if big else 1
    sql={'admission':'AFTER INSERT ON main.queue',
         'release':'AFTER UPDATE OF attempts ON main.queue',
         'receipt':'AFTER INSERT ON main.effect',
         'confirmation':"AFTER UPDATE OF state ON main.decisions WHEN new.state='accepted'"}
    db.execute('CREATE TEMP TRIGGER additional_bytes '+sql[event]+
               ' BEGIN INSERT INTO volume VALUES(zeroblob('+str(payload)+')); END')


class SizedApproval(Approval):
    """Apply a size limit to all connections used by this one host operation."""
    def __init__(self,old,event,big):
        super().__init__(old.path,old.decision)
        self.event=event
        self.big=big

    def connect(self):
        db=super().connect()
        setup_quota(db,self.event,self.big)
        return db


def quota(arm,op,event,big):
    with start(arm) as f:
        ready(f,op)
        h=f.host[op]
        err=0
        try:
            if event=='receipt':
                assert f.admit(op,1,noop)
                delivery=f.reserve_release(op,True)
                assert delivery==1
                with closing(provider.connect(h.receiver.path)) as db:
                    setup_quota(db,event,big)
                    provider.dispatch(db,'conditional',INTENTS[op],1,op+'-1')
                h.reconcile()
            else:
                h.approval=SizedApproval(h.approval,event,big)
                f.advance(op,1,noop)
        except sqlite3.Error as exc:
            err=exc.sqlite_errorcode
        normal=Stages(f.root,arm,new_samples())
        before=inspect(normal)
        normal.run(EPOCHS)
        normal.run(EPOCHS)
        return dict(arm=arm,stage=op,event=event,large=big,sqlite_code=err,before=before,**inspect(normal))


def no_slots(op):
    with start('conditional') as f:
        ready(f,op)
        assert f.admit(op,1,noop)
        issued=[f.reserve_release(op,new) for new in (True,False,False)]
        normal=Stages(f.root,f.arm,new_samples())
        normal.run(EPOCHS)
        normal.run(EPOCHS)
        return dict(stage=op,issued=issued,**inspect(normal))


def matrix():
    for arm in ('single','conditional'):
        for state in ('cold',*OPS):
            for n in range(6):
                yield 'race',race(arm,state,n)
        for op in OPS:
            for event in ('admission','release','receipt','confirmation'):
                for big in (False,True):
                    yield 'quota',quota(arm,op,event,big)
    for op in OPS:
        for cut in ('admitted','released','committed','none'):
            for cooperative in (False,True):
                yield 'stop',halt(op,cooperative,cut)
        yield 'budget',no_slots(op)


if __name__=='__main__':
    sys.addaudithook(offline)
    counts=Counter()
    with Path(sys.argv[1]).open('x') as sink:
        for name,result in matrix():
            print(json.dumps(dict(test=name,**result),separators=(',',':')),file=sink,flush=True)
            counts[name]+=1
    print(dict(counts))
