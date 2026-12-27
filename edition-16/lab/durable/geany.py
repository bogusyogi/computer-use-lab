"""Geany save driver. lab/geany/receiver.c runs inside Geany and checks the whole record in the same turn as the save."""
import json,socket,time
from device import Hold
from drivers import Driver,Lane
def call(path,name,*args,timeout=5):
    """One request, one connection. The receiver answers only look, save, settle and verify on this socket."""
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(timeout)
        s.connect(path)
        s.sendall(json.dumps(dict(call=name,args=args),ensure_ascii=False).encode()+b'\n')
        with s.makefile('rb') as f:r=json.loads(f.readline())
    if 'error' in r:raise RuntimeError('receiver')
    return r
class Geany(Driver):
    source='editor_api'
    rule='lab.geany.save'
    rule_rev='1'
    op='invoke'
    deliver_kind='typed'
    impacts=['unsaved_edits']
    predicates=('file_digest',)
    def __init__(self,path):
        self.path=path
        self.lane=Lane()
    def ask(self,name,*args,timeout=5,allowed=None):return self.lane.run(lambda:call(self.path,name,*args,timeout=timeout),timeout=timeout+1,allowed=allowed)
    def gone(self,g,before,found):return found['basis']=='receiver_restarted'
    def fences(self,before,seen):return before['instance']!=seen['instance']   # The receiver refuses a record made for another process.
    def observe(self,g):
        v=self.ask('look',g['record'])
        if v['state']!='bound':raise Hold(v['why'])
        r=g['record']
        return dict(subject=[r['recipient']['lifetime'],r['revision']['tick']],instance=r['recipient']['instance'],done=v['saved'],value=int(v['saved']),
            node=dict(role='document',name=dict(state='known',value=g['write']['binding']['object']),properties=dict(modified=dict(state='known',value=not v['saved']))))
    def deliver(self,op,g,before,timeout,allowed=None):
        # Both processes read the same monotonic clock. The receiver refuses to start a save after this instant.
        return self.read(self.ask('save',op,g['record'],int((time.monotonic()+timeout)*1e6),timeout=timeout,allowed=allowed))
    def outcome(self,op,g,before,cancel):return self.read(self.ask('settle',op,before['instance']))
    def read(self,r):
        if r['state']=='applied':return dict(state='applied',basis='receiver_record',evidence=r['record'])
        state,basis=dict(never=('never','never_delivered'),refused=('refused','receiver_refused'),lost=('unknown','receiver_restarted'),unverified=('unknown','write_unverified'))[r['state']]
        return dict(state=state,basis=basis,evidence={k:r[k] for k in ('why',) if k in r})
    def check(self,g,r):
        ok=self.ask('verify',g['record'])['match']
        return dict(result='satisfied' if ok else 'contradicted',reason='disk_bytes',evidence=['file-digest'])
