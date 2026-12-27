"""How admission, settlement, status and restart scale with the size of the store. One process, in-memory receiver.

python3 -B perf.py OUTPUT COHORT [SIZES]     The store lives on the working disk. Only the filling runs with sync off.
The numbers describe this virtual machine. Its root filesystem is mounted nobarrier, so a sync here does not flush a device
cache, and real disks will be slower.
"""
import json,os,platform,statistics,sys,tempfile,time
from pathlib import Path
from device import Device,token_hash
from harness import Script,grant
from ledger import Ledger,canon,digest
import shards

class Receiver:
    source,rule,rule_rev,op,deliver_kind,impacts='perf','perf','1','invoke','typed',[]
    def __init__(self,answers=True):self.answers,self.done,self.asked=answers,set(),0
    def fences(self,a,b):return False
    def observe(self,g):return dict(subject=[g['write']['binding']['object']],instance='one',done=False,value=0,node=dict(role='button'))
    def deliver(self,op,g,before,timeout,allowed=None):
        if self.answers:self.done.add(op)
        return self.outcome(op,g,before,False)
    def outcome(self,op,g,before,cancel):
        self.asked+=1
        return dict(state='applied',basis='receiver_record',evidence={}) if op in self.done else dict(state='unknown',basis='no_authoritative_absence',evidence={})
def fill(store,n,phase='consumed'):
    """n finished (or held) operations, each with its task, request and events, as the device would have left them."""
    led=Ledger(store)
    led.db.execute('pragma synchronous=off')
    g=grant('old','perf')
    start=led.db.execute('select count(*) from operation').fetchone()[0]
    with led.tx() as db:
        for i in range(start,start+n):
            t=f'{phase}-{i:07d}'
            db.execute('insert into task(id,principal,session,opened,digest,lease,expires_ms) values(?,?,?,?,?,1,?)',(t,'alice','s-'+t,canon(g['open']),digest(g),2**62))
            db.execute("insert into request(task,id,principal,method,digest,generation) values(?,'r1','alice','act',?,?)",(t,'d',led.generation))
            led.reserve(db,'op-'+t,t,'W1','r1',dict(g['open']['requirements'][0]['binding'],object=t),dict(instance='one'),'auth-'+t,('alice','d'))
            if phase=='consumed':led.consume(db,'op-'+t,'receiver_record',{},dict(task=t,effect='confirmed'))
    led.db.execute('pragma wal_checkpoint(truncate)')
    led.close()
def timed(fn):
    t=time.perf_counter()
    fn()
    return (time.perf_counter()-t)*1000
def spread(raw):
    """Every sample is kept in the order it was taken, so each figure can be recomputed."""
    xs=sorted(raw)
    return dict(median_ms=round(statistics.median(xs),2),p95_ms=round(xs[max(0,int(len(xs)*.95)-1)],2),n=len(xs),samples_ms=[round(x,3) for x in raw])
def measure(folder,n,held,acts=150):
    store=str(Path(folder)/f's-{n}-{held}.sqlite')
    if n:fill(store,n)
    if held:fill(store,held,'held')
    fresh=[grant(f'new-{i:04d}','perf') for i in range(acts)]
    olds={}
    grants=dict(principals=dict(alice=token_hash('a')),tasks=fresh)
    receiver=Receiver()
    boots=[]
    for _ in range(5):
        t=time.perf_counter()
        d=Device(store,grants,dict(perf=receiver))
        boots.append((time.perf_counter()-t)*1000)
        d.close()
    d=Device(store,grants,dict(perf=receiver))
    admit,status=[],[]
    start=time.perf_counter()
    for g in fresh:
        s=Script(lambda q:d.call('alice',q),g,'c')
        s.open()
        act=s.action(s.observe())
        admit.append(timed(lambda:s.send(act)))
        status.append(timed(lambda:s.status(act['request_id'])))
    elapsed=time.perf_counter()-start
    rate=acts/elapsed
    assert len(receiver.done)==acts
    d.close()
    db=Ledger(store)
    sizes={k:db.db.execute(f'select count(*) from {k}').fetchone()[0] for k in ('task','request','operation','event')}
    event_bytes=db.db.execute('select coalesce(sum(length(detail)+length(kind)+coalesce(length(task),0)+24),0) from event').fetchone()[0]
    db.db.execute('pragma wal_checkpoint(truncate)')
    db.close()
    return dict(finished=n,held=held,act_to_receipt=spread(admit),status=spread(status),boot=spread(boots),tasks_per_second=round(rate,1),elapsed_s=round(elapsed,3),
                store_bytes=os.path.getsize(store),rows=sizes,event_payload_bytes=event_bytes)
def main(out,cohort,sizes='0,1000,10000,50000'):
    with tempfile.TemporaryDirectory(prefix='cu-perf-',dir='/var/tmp') as folder:
        rows=[measure(folder,n,0) for n in map(int,sizes.split(','))]
        rows+=[measure(folder,0,k,acts=50) for k in (10,100,1000)]
    data=dict(cohort=cohort,platform=platform.platform(),python=platform.python_version(),cores=os.cpu_count(),sources=shards.sources('perf.py'),rows=rows)
    with Path(out).open('x') as f:json.dump(data,f,indent=1)
    for r in rows:print(r['finished'],r['held'],'act',r['act_to_receipt']['median_ms'],r['act_to_receipt']['p95_ms'],'status',r['status']['median_ms'],'boot',r['boot']['median_ms'],'rate',r['tasks_per_second'],'MB',round(r['store_bytes']/1e6,1),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
