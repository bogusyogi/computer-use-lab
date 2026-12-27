"""A save route through an unmodified application. Nothing of ours runs inside it, so three things are weaker than in
the editor receivers, and the study measures them: the check and the save are two steps, the application cannot name
the operation, and a command it already holds cannot be recalled.

An adapter (notepad.py, textedit.py) gives look(record) and send(record, seconds). The host makes the record.
"""
import hashlib,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'durable'))
from device import Hold,NotStarted
from drivers import Driver,Lane,after_send,handed
def sha(b):return hashlib.sha256(b).hexdigest()
def file_state(path):
    """Bytes and identity. Two equal readings do not prove that nothing was written in between."""
    try:
        with open(path,'rb') as f:b=f.read()
        s=Path(path).lstat()
        return dict(digest=sha(b),id=[s.st_dev,s.st_ino],mtime=s.st_mtime_ns)
    except FileNotFoundError:return dict(digest=None,id=None,mtime=None)
class StockSave(Driver):
    source,rule_rev,op,deliver_kind='accessibility','1','invoke','targeted'
    impacts=['unsaved_edits']
    predicates=('file_digest',)
    settle_s=2
    def __init__(self,app,check=True):   # check=False only in the control that trusts the first look.
        self.app,self.check_last,self.rule=app,check,'lab.stock.'+app.name
        self.lane=Lane()
        self.at_admit=self.at_send=lambda:None   # Lab seams, either side of the admission.
    def state(self,r):
        """What the application and the disk say now. Holds at the first thing that differs from the record."""
        v=self.app.look(r)
        disk=file_state(r['path'])
        for k in ('instance','path'):
            if v[k]!=r[k]:raise Hold(k)
        if v['blocked']:raise Hold('modal')
        if sha(v['text'].encode())!=r['draft']:raise Hold('revision')
        done=disk['digest']==r['expected'] and not v['modified']
        if not done and (disk['digest'],disk['id'])!=(r['before']['digest'],r['before']['id']):raise Hold('destination')
        return v,disk,done
    def observe(self,g):
        r=g['record']
        v,disk,done=self.lane.run(lambda:self.state(r),timeout=10)
        return dict(subject=[r['path'],r['draft']],instance=v['instance'],done=done,value=int(done),disk=disk,
            node=dict(role='document',name=dict(state='known',value=g['write']['binding']['object']),properties=dict(modified=dict(state='known',value=v['modified']))))
    def deliver(self,op,g,before,timeout,allowed=None):
        r,end=g['record'],time.monotonic()+timeout
        def press():
            if self.check_last:
                try:_,_,done=self.state(r)
                except Hold:return False
                if done:return False
            self.at_admit()
            if time.monotonic()>end or not handed(allowed):raise NotStarted
            self.at_send()
            self.app.send(r,max(.05,end-time.monotonic()))
            return True
        if not self.lane.run(press,timeout=timeout+1,allowed=allowed,hand=False):return dict(state='refused',basis='receiver_refused',evidence={})
        end=time.monotonic()+self.settle_s
        while (x:=after_send(lambda:self.outcome(op,g,before,False)))['state']!='applied' and time.monotonic()<end:time.sleep(.05)
        return x
    def outcome(self,op,g,before,cancel):
        """The expected bytes are on disk, were not before, and the same document says it is clean. Who caused it is known only
        while nobody else may use this target. Anything else stays unknown: a command may still be queued."""
        r=g['record']
        if not g.get('exclusive'):return dict(state='unknown',basis='shared_target',evidence={})
        try:v,disk,done=self.lane.run(lambda:self.state(r),timeout=10)
        except Hold as e:return dict(state='unknown',basis='target_'+str(e),evidence={})
        if done and before['disk']['digest']!=disk['digest']:return dict(state='applied',basis='exclusive_readback',evidence=dict(before=before['disk']['digest'],after=disk['digest']))
        return dict(state='unknown',basis='no_authoritative_absence',evidence={})
    def check(self,g,r):
        ok=r['kind']=='file_digest' and file_state(g['record']['path'])['digest']==g['record']['expected']
        return dict(result='satisfied' if ok else 'contradicted',reason='disk_bytes',evidence=['file-digest'])
