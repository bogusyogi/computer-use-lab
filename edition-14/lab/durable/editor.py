"""Neovim save driver. editor.lua runs inside the editor and checks the whole private driver record in the same turn as the write."""
import json,os,subprocess as sp
from device import Hold
from drivers import Driver,Lane
def call(server,fn,*args,timeout=5):
    # The arguments cross as one JSON string inside a Vim literal string, where only a quote is special.
    literal="'"+json.dumps(args).replace("'","''")+"'"
    r=sp.run([os.environ.get('CU_NVIM','nvim'),'--clean','--headless','--server',server,'--remote-expr',f"luaeval('_G.CU.{fn}(_A)',{literal})"],
             capture_output=True,text=True,timeout=timeout,stdin=sp.DEVNULL)
    if r.returncode:raise RuntimeError('editor')
    return json.loads(r.stdout or r.stderr)
class Editor(Driver):
    source='editor_api'
    rule='lab.editor.save'
    rule_rev='1'
    op='invoke'
    deliver_kind='typed'
    impacts=['unsaved_edits']
    def __init__(self,server):
        self.server=server
        self.lane=Lane()
    def ask(self,fn,*args,timeout=5):return self.lane.run(lambda:call(self.server,fn,*args,timeout=timeout),timeout=timeout+1)
    def fences(self,before,seen):return before['instance']!=seen['instance']   # The receiver refuses a record made for another instance.
    def observe(self,g):
        v=self.ask('look',g['record'])
        if v['state']!='bound':raise Hold(v['why'])
        r=g['record']
        return dict(subject=[r['recipient']['lifetime'],r['revision']['tick']],instance=r['recipient']['instance'],done=v['saved'],value=int(v['saved']),
            node=dict(role='document',name=dict(state='known',value=g['write']['binding']['object']),properties=dict(modified=dict(state='known',value=not v['saved']))))
    def deliver(self,op,g,before,timeout):return self.read(self.ask('save',op,g['record'],timeout=timeout))
    def outcome(self,op,g,before,cancel):return self.read(self.ask('settle',op,cancel,before['instance']))
    def read(self,r):
        if r['state']=='applied':return dict(state='applied',basis='receiver_record',evidence=r['record'])
        state,basis=dict(never=('never','never_delivered'),refused=('refused','receiver_refused'),lost=('unknown','receiver_restarted'),unverified=('unknown','write_unverified'))[r['state']]
        return dict(state=state,basis=basis,evidence={k:r[k] for k in ('why',) if k in r})
    def check(self,g,r):
        ok=self.ask('verify',g['record'])['match']
        return dict(result='satisfied' if ok else 'contradicted',reason='disk_bytes',evidence=['file-digest'])
