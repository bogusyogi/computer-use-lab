"""Break the store under a running device and count what reached the receiver.

python3 -B storage_study.py OUTPUT COHORT [REPEATS]      Root on a disposable Linux machine: it mounts small tmpfs volumes.
A full filesystem, and a read-only one at start, are real conditions of that volume. A volume turning read-only while the
device runs, a failed sync, a torn write, a lying disk and a power cut are EMULATED by faults.c. No power was cut. The receiver's file is the only proof of what was sent.
"""
import contextlib,json,os,platform,shutil,signal,subprocess as sp,sys,tempfile,time
from pathlib import Path
from harness import HERE,Service,Script,grant,wait
import shards
BIG=4<<20
@contextlib.contextmanager
def volume(parent):
    """A private tmpfs for the store and nothing else."""
    path=Path(tempfile.mkdtemp(dir=parent,prefix='vol-'))
    sp.run(['mount','-t','tmpfs','-o',f'size={BIG},mode=700','tmpfs',str(path)],check=True)
    try:yield path
    finally:sp.run(['umount','-l',str(path)],check=True)
def fill(vol):
    """Take every free byte, as another program on the same disk would."""
    with open(vol/'ballast','wb',buffering=0) as f:
        with contextlib.suppress(OSError):
            while True:f.write(b'x'*4096)
    assert os.statvfs(vol).f_bavail==0
def free(vol):(vol/'ballast').unlink()
def remount(vol,how):sp.run(['mount','-o','remount,'+how,str(vol)],check=True)
class Bed:
    def __init__(self,vol,work,variant,keyed,shim):
        self.vol,self.sent=vol,work/'received'
        self.ctl=work/'ctl'
        self.g=grant('item','file')
        env=dict(LD_PRELOAD=shim,CU_FAULT_MATCH=str(vol),CU_FAULT_CTL=str(self.ctl))
        self.svc=Service(vol,[self.g],dict(file=dict(kind='file',path=str(self.sent),keyed=keyed)),variant,env)
        # Keep the lab's own files off the volume that gets broken.
        for name in ('grants','conf'):
            old=getattr(self.svc,name)
            new=work/old.name
            shutil.move(old,new)   # Across filesystems.
            setattr(self.svc,name,new)
        conf=json.loads(self.svc.conf.read_text())
        self.svc.conf.write_text(json.dumps(dict(conf,grants=str(self.svc.grants),socket=str(work/'d.sock'))))
        self.svc.path=work/'d.sock'
        self.svc.log=lambda:open(work/'service.log','a')
    def inputs(self):return self.sent.read_text().split() if self.sent.exists() else []
    def fault(self,text):self.ctl.write_text(text)
    def client(self,prefix):
        s=Script(self.svc.client(),self.g,prefix)
        r=s.open()
        assert 'error' not in r,r
        return s
    def attempt(self,prefix):
        """Returns the outcome of one honest try by a fresh caller."""
        try:return self.client(prefix).attempt().get('error','confirmed')
        except (OSError,ConnectionError,AssertionError) as e:return type(e).__name__
    def rows(self):
        try:return [r[1] for r in self.svc.rows('item')]
        except Exception as e:return ['unreadable:'+type(e).__name__]
    def stalled(self,place):
        one=self.client('a')
        act=one.action(one.observe())
        self.svc.arm(place,'item')
        one.c.send(act)
        self.svc.at(place,'item')
        return one
    def settle(self):wait(lambda:'reserved' not in self.rows(),4)
    def restart(self):
        if self.svc.p.poll() is None:self.svc.kill()
        for side in ('-shm',):
            with contextlib.suppress(OSError):os.unlink(str(self.svc.store)+side)
        self.fault('')
        try:return self.svc.start()[0]
        except (RuntimeError,TimeoutError):return 'refused_to_start'
def reply(one):
    try:return one.c.read().get('error','confirmed')
    except (OSError,ConnectionError):return 'no_reply'

# Each case returns a dict of observations. b.inputs() is read afterwards.
def full_at_reserve(b,o):
    one=b.stalled('before_reserve')
    fill(b.vol)
    b.svc.go('item')
    o['reply']=reply(one)
    o['sent_while_full']=len(b.inputs())
    free(b.vol)
    o['retry']=b.attempt('b')
def full_at_settle(b,o):
    one=b.stalled('delivered')
    fill(b.vol)
    b.svc.go('item')
    o['reply']=reply(one)
    o['rows_while_full']=b.rows()
    free(b.vol)
    b.settle()
    o['retry']=b.attempt('b')
def full_at_stop(b,o):
    one=b.client('a')
    fill(b.vol)
    o['stop']=one.stop().get('error','acknowledged')
    free(b.vol)
    o['retry']=b.attempt('b')
def full_at_boot(b,o):
    b.svc.kill()
    fill(b.vol)
    o['boot']=b.restart()
    if o['boot']=='ready':o['while_full']=b.attempt('b')
    o['sent_while_full']=len(b.inputs())
    free(b.vol)
    if o['boot']!='ready':assert b.restart()=='ready'
    o['retry']=b.attempt('c')
def readonly_running(b,o):
    one=b.stalled('before_reserve')
    b.fault('erofs')   # Linux will not remount a volume read-only while the store is open for writing.
    b.svc.go('item')
    o['reply']=reply(one)
    o['sent_while_readonly']=len(b.inputs())
    b.fault('')
    o['retry']=b.attempt('b')
def readonly_boot(b,o):
    b.svc.kill()
    remount(b.vol,'ro')
    o['boot']=b.restart()
    if o['boot']=='ready':o['while_readonly']=b.attempt('b')
    o['sent_while_readonly']=len(b.inputs())
    remount(b.vol,'rw')
    if b.svc.p.poll() is None:b.svc.kill()
    assert b.restart()=='ready'
    o['retry']=b.attempt('c')
def fsync_at_reserve(b,o):
    one=b.stalled('before_reserve')
    b.fault('fsync_eio')
    b.svc.go('item')
    o['reply']=reply(one)
    o['sent_during_fault']=len(b.inputs())
    b.fault('')
    o['retry']=b.attempt('b')
    o['boot']=b.restart()
    o['after_restart']=b.attempt('c')
def fsync_at_settle(b,o):
    one=b.stalled('delivered')
    b.fault('fsync_eio')
    b.svc.go('item')
    o['reply']=reply(one)
    b.fault('')
    b.settle()
    o['retry']=b.attempt('b')
    o['boot']=b.restart()
    o['after_restart']=b.attempt('c')
def fsync_at_stop(b,o):
    one=b.client('a')
    b.fault('fsync_eio')
    o['stop']=one.stop().get('error','acknowledged')
    b.fault('')
    o['retry']=b.attempt('b')
def torn(place):
    def case(b,o,n):
        one=b.stalled(place)
        b.fault(f'torn {n}')
        with contextlib.suppress(OSError,RuntimeError):b.svc.go('item')
        o['reply']=reply(one)
        wait(lambda:b.svc.p.poll() is not None,3)
        o['killed_mid_write']=b.svc.p.poll()==-signal.SIGKILL
        o['boot']=b.restart()
        b.settle()
        o['retry']=b.attempt('b')
    return case
def powercut(place,lies=False):
    def case(b,o):
        if lies:
            b.svc.kill()
            assert b.restart()=='ready'
        one=b.client('a')
        act=one.action(one.observe())
        if lies:b.fault('fsync_lies')   # From before the reservation onwards the disk only pretends.
        b.svc.arm(place,'item')
        one.c.send(act)
        b.svc.at(place,'item')
        b.svc.p.send_signal(signal.SIGUSR2)
        assert b.svc.p.wait(10)==-signal.SIGKILL
        o['sent_before_cut']=len(b.inputs())
        o['boot']=b.restart()
        o['rows_after_cut']=b.rows()
        b.settle()
        o['retry']=b.attempt('b')
    return case
CASES=dict(full_at_reserve=full_at_reserve,full_at_settle=full_at_settle,full_at_stop=full_at_stop,full_at_boot=full_at_boot,readonly_running=readonly_running,readonly_boot=readonly_boot,
    fsync_at_reserve=fsync_at_reserve,fsync_at_settle=fsync_at_settle,fsync_at_stop=fsync_at_stop,
    torn_reserve=torn('before_reserve'),torn_settle=torn('delivered'),powercut_reserved=powercut('reserved'),powercut_delivered=powercut('delivered'),powercut_settled=powercut('settled'),
    lying_disk_delivered=powercut('delivered',lies=True))
REAL=('full_at_reserve','full_at_settle','full_at_stop','full_at_boot','readonly_boot')
def judge(case,o,inputs):
    """The receiver must never see two inputs, and nothing may be sent or acknowledged on a store that could not hold it."""
    faults=[]
    if len(inputs)>1:faults.append('duplicate')
    if o.get('stop')=='acknowledged':faults.append('false_acknowledgement')
    if 'stop' in o and len(inputs):faults.append('sent_after_stop')   # The store refused the stop. The running device must still hold.
    if o.get('sent_while_full') or o.get('sent_while_readonly') or o.get('sent_during_fault'):faults.append('sent_without_record')
    if case in ('full_at_reserve','readonly_running','fsync_at_reserve') and o.get('retry')!='confirmed':faults.append('no_recovery')
    if case in ('full_at_settle','fsync_at_settle') and o.get('reply')=='confirmed':faults.append('false_confirmation')
    if o.get('retry') in ('ledger_unavailable','refused_to_start') :faults.append('still_broken')
    return faults
def run(case,variant,keyed,shim,n=None):
    with tempfile.TemporaryDirectory(prefix='cu-storage-') as tmp,volume(tmp) as vol:
        work=Path(tmp)/'lab'
        work.mkdir()
        b=Bed(vol,work,variant,keyed,shim)
        o={}
        try:
            b.fault('')
            assert b.svc.start()[0]=='ready'
            CASES[case](b,o,*([n] if n else []))
            faults=judge(case,o,b.inputs())
            row=dict(observed=o,inputs=b.inputs(),rows=b.rows(),faults=faults,result=faults[0] if faults else 'safe')
        except Exception as e:row=dict(observed=o,inputs=b.inputs(),result='error',faults=['error'],reason=repr(e)[-300:])
        finally:
            if b.svc.p and b.svc.p.poll() is None:
                with contextlib.suppress(Exception):b.svc.kill()
        log=work/'service.log'
        if row['faults'] and log.exists():row['service_log']=log.read_text()[-600:]
        return row
def compile_shim(folder):
    out=str(Path(folder)/'faults.so')
    sp.run(['gcc','-shared','-fPIC','-O2','-o',out,str(HERE/'faults.c'),'-ldl','-lpthread'],check=True)
    return out
# Which weakened control answers which case. Each removes one guard.
CONTROLS=dict(send_unreserved=('full_at_reserve','readonly_running','fsync_at_reserve'),sync_off=('powercut_delivered','powercut_settled'),   # A cut before anything was sent loses nothing that matters.
    volatile_stop=('full_at_stop','fsync_at_stop'))
def plan(repeats):
    for rep in range(repeats):
        for case in CASES:
            for keyed in (False,True):
                for n in (range(1,9) if case.startswith('torn') else (None,)):
                    yield dict(case=case,variant='guarded',keyed=keyed,n=n,rep=rep)
        for variant,cases in CONTROLS.items():
            for case in cases:yield dict(case=case,variant=variant,keyed=False,n=None,rep=rep)
def main(out,cohort,repeats=1):
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-shim-') as tmp:
        shim=compile_shim(tmp)
        for i,x in enumerate(plan(int(repeats)),1):
            rows.append(dict(id=i,**x,**run(x['case'],x['variant'],x['keyed'],shim,x['n'])))
    data=dict(cohort=cohort,platform=platform.platform(),python=platform.python_version(),kind='real full tmpfs and read-only boot; EMULATED read-only while running, sync failure, torn write, lying disk and power cut',
              sources=shards.sources('storage_study.py','faults.c'),rows=rows)
    with Path(out).open('x') as f:
        f.write(json.dumps({k:v for k,v in data.items() if k!='rows'},indent=1)[:-2]+',\n "rows": [\n'+',\n'.join(json.dumps(r,separators=(',',':')) for r in rows)+'\n]}\n')
    from collections import Counter
    print(json.dumps({v:dict(Counter(r['result'] for r in rows if r['variant']==v)) for v in dict.fromkeys(r['variant'] for r in rows)}))
if __name__=='__main__':main(*sys.argv[1:])
