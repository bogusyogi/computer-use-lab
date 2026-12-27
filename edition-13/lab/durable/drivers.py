"""Private drivers. Each declares a record that says what its receiver can prove about one operation.

keyed    the receiver stores operation IDs and can atomically cancel one. Presence and absence are both provable.
readback the receiver shows only a value. A change is provable under declared exclusive ownership. Absence is not.
"""
from concurrent.futures import ThreadPoolExecutor
import json,subprocess as sp

class Page:
    """One live Chromium page over CDP. The browser belongs to the host, so it outlives this process."""
    source='browser_dom'
    rule='lab.receiver.submit'
    rule_rev='1'
    impacts=['unsaved_edits']
    def __init__(self,endpoint,keyed):
        self.keyed=keyed
        self.op='select' if keyed else 'invoke'
        self.deliver_kind='typed' if keyed else 'targeted'
        if not keyed:self.rule='lab.counter.click'
        self.pool=ThreadPoolExecutor(1)
        self.pool.submit(self.connect,endpoint).result(30)
    def connect(self,endpoint):
        from playwright.sync_api import sync_playwright
        self.browser=sync_playwright().start().chromium.connect_over_cdp(endpoint)
        self.page,=[p for c in self.browser.contexts for p in c.pages if p.title()=='Durable lab']
    def ask(self,js,arg=None,timeout=5):return self.pool.submit(self.page.evaluate,js,arg).result(timeout)
    def observe(self,g):
        v=self.ask('()=>look()')
        b=g['write']['binding']
        # Identity and revision are checked again by a keyed receiver at commit.
        subject=[v['object'],v['revision']]
        if subject!=[b['object'],b['revision']]:raise ValueError('wrong subject')
        done=v['count']>0 and b['verb']=='select'   # An increment has no visible finished state. Only the ledger knows.
        role=dict(role='radio',group='Legend position',name=dict(state='known',value='Right'),selected=dict(state='known',value=done)) if b['verb']=='select' else dict(
            role='button',name=dict(state='known',value=v['object']),properties=dict(count=dict(state='known',value=v['count'])))
        return dict(subject=subject,done=done,value=v['count'],node=role)
    def deliver(self,op,g,before,timeout):
        if self.keyed:return self.read(self.ask('([o,b])=>submit(o,b)',[op,g['write']['binding']],timeout))
        self.pool.submit(self.page.click,'#control',timeout=timeout*1000).result(timeout+1)
        return self.outcome(op,g,before,False)
    def read(self,r):
        if r['state']=='applied':return dict(state='applied',basis='receiver_record',evidence=r['record'])
        return dict(state=r['state'],basis={'never':'never_delivered','refused':'receiver_refused','queued':'receiver_queue'}[r['state']],evidence={})
    def outcome(self,op,g,before,cancel):
        if self.keyed:return self.read(self.ask('([o,c])=>settle(o,c)',[op,cancel]))
        return readback(self.observe(g),before,g)
    def check(self,g,r):
        ok=self.ask('()=>fits()')
        return dict(result='satisfied' if ok else 'contradicted',reason='layout_geometry',evidence=['bounds'])

def readback(now,before,g):
    if not g.get('exclusive'):return dict(state='unknown',basis='shared_target')
    if now['subject']==before['subject'] and now['value']==before['value']+1:
        return dict(state='applied',basis='exclusive_readback',evidence=dict(before=before['value'],after=now['value']))
    return dict(state='unknown',basis='no_authoritative_absence')   # Zero is not proof that nothing is still queued.

class Counter:
    """AT-SPI press on a private GTK window through the bridge owned by the host."""
    source='at_spi'
    rule='lab.gtk.press'
    rule_rev='1'
    op='invoke'
    deliver_kind='semantic'
    impacts=[]
    def __init__(self,path):
        self.path=path
        self.pool=ThreadPoolExecutor(1)
    def ask(self,*args,timeout=8):
        def go():
            import socket
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(timeout)
                s.connect(self.path)
                s.sendall(json.dumps(args).encode()+b'\n')
                return json.loads(s.makefile().readline())
        return self.pool.submit(go).result(timeout)
    def observe(self,g):
        b=g['write']['binding']
        v=self.ask('look',b['object'])
        if v is None:raise ValueError('wrong subject')
        return dict(subject=v['subject'],done=False,value=v['value'],node=dict(role='button',name=dict(state='known',value=b['object']),properties=dict(count=dict(state='known',value=v['value']))))
    def deliver(self,op,g,before,timeout):
        r=self.ask('press',g['write']['binding']['object'],timeout=timeout)
        if r=='stale':return dict(state='refused',basis='receiver_refused')
        return self.outcome(op,g,before,False)
    def outcome(self,op,g,before,cancel):return readback(self.observe(g),before,g)

class Editor:
    """Neovim save. editor.lua runs inside the editor and checks the whole binding in the same turn as the write."""
    source='editor_api'
    rule='lab.editor.save'
    rule_rev='1'
    op='invoke'
    deliver_kind='typed'
    impacts=['unsaved_edits']
    def __init__(self,socket):self.socket=socket
    def ask(self,fn,*args,timeout=8):
        # Data crosses as one JSON string literal. No caller text is ever evaluated.
        payload=json.dumps(json.dumps(args)).replace("'","\\u0027")
        r=sp.run(['nvim','--server',self.socket,'--remote-expr',f"luaeval('_G.CU.{fn}(_A)',{payload})"],capture_output=True,text=True,timeout=timeout)
        if r.returncode:raise RuntimeError('editor')
        return json.loads(r.stdout or r.stderr)
    def observe(self,g):
        v=self.ask('look',g['record'])
        if v['state']!='bound':raise ValueError(v['state'])
        return dict(subject=v['subject'],done=v['saved'],value=int(v['saved']),node=dict(role='document',name=dict(state='known',value=g['write']['binding']['object']),
                    properties=dict(modified=dict(state='known',value=not v['saved']))))
    def deliver(self,op,g,before,timeout):return self.read(self.ask('save',op,g['record'],timeout=timeout))
    def outcome(self,op,g,before,cancel):return self.read(self.ask('settle',op,cancel))
    def read(self,r):
        if r['state']=='applied':return dict(state='applied',basis='receiver_record',evidence=r['record'])
        return dict(state=r['state'],basis={'never':'never_delivered','refused':'receiver_refused'}[r['state']],evidence=dict(why=r.get('why','')))
    def check(self,g,r):
        v=self.ask('verify',g['record'])
        return dict(result='satisfied' if v['match'] else 'contradicted',reason='disk_bytes',evidence=['file-digest'])

def build(conf):
    kinds=dict(keyed=lambda c:Page(c['endpoint'],True),click=lambda c:Page(c['endpoint'],False),gtk=lambda c:Counter(c['socket']),editor=lambda c:Editor(c['socket']))
    return {k:kinds[c['kind']](c) for k,c in conf.items()}
