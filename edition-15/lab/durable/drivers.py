"""Private drivers. Each declares a record that says what its receiver can prove about one operation.

keyed    the receiver stores operation IDs and can atomically cancel one. Presence and absence are both provable.
readback the receiver shows only a value. A change is provable under declared exclusive ownership. Absence is not.
"""
from concurrent.futures import ThreadPoolExecutor
import json,socket,time,urllib.request
from device import Hold,NotStarted

def handed(allowed):
    """The irrevocable admission, if the caller gave one. A plain function counts as its own."""
    try:return not allowed or getattr(allowed,'hand',allowed)()
    except Exception:return False   # The store did not take it, and nothing has been sent.
class Driver:
    predicates=()   # The kinds of read-only requirement check() can decide. Anything else is refused at open.
    def gone(self,g,before,found):
        """Whether the input sent while the target was as in before is now ruled out. Used only for operations a person closed."""
        return self.fences(before,self.observe(g))
    def fences(self,before,seen):
        """True only if input sent while the target was as in before can no longer arrive now that it is as in seen.
        A restart is not enough by itself. Each driver has to have a reason, and the default is that it has none."""
        return False

class Lane:
    """One worker thread per target. A call that times out while still queued is withdrawn, so it cannot run later."""
    def __init__(self):self.pool=ThreadPoolExecutor(1)
    def run(self,fn,*args,timeout,allowed=None,hand=True):
        def work():
            # A call can wait here behind another one. A stop acknowledged meanwhile must still win.
            # With hand, fn is the send itself. Otherwise fn does its own admission, later.
            if not (handed(allowed) if hand else not allowed or allowed()):raise NotStarted
            return fn(*args)
        f=self.pool.submit(work)
        try:return f.result(timeout)
        except TimeoutError:
            if f.cancel():raise NotStarted from None
            raise

CLICK_MS=100   # The longest the last click call may wait. Part of the window a stop cannot close.
class Page(Driver):
    """One live Chromium page over CDP. The browser belongs to the host, so it outlives this process."""
    source='browser_dom'
    rule_rev='1'
    impacts=['unsaved_edits']
    predicates=('fits',)
    def __init__(self,endpoint,keyed,check_instance=True,check_target=True,by_name=True,recheck=True):   # False only in negative controls.
        self.endpoint,self.keyed,self.check_instance,self.check_target,self.by_name,self.recheck=endpoint,keyed,check_instance,check_target,by_name,recheck
        self.op='select' if keyed else 'invoke'
        self.deliver_kind='typed' if keyed else 'targeted'
        self.rule='lab.receiver.submit' if keyed else 'lab.counter.click'
        self.lane=Lane()
        # Lab seams: before the last check, between it and the admission, and between the admission and the click.
        self.before_click=self.at_admit=self.at_click=lambda:None
        self.pinned,self.pins=None,0   # The live node last resolved, and how many different ones there have been.
        self.settle_first=True
        self.exact=True   # False only in the control that resolves the name again for the click, as Edition 14 did.
        self.check_last,self.force=True,False   # Changed only by the controls in late_checks.py.
        self.pw=self.browser=None
        self.unsent=set()   # Clicks withdrawn after their deadline, before any input. Known to this process only.
    def fences(self,before,seen):
        # A keyed receiver refuses another page instance itself. Raw mouse input goes to the browser and tab, and nothing
        # shows that a reload discards it, so only a new browser process does.
        return before['instance']!=seen['instance'] if self.keyed else before.get('browser')!=seen.get('browser')
    def live(self):
        """Runs on the lane. Connects on first use, so a dead target cannot stop the device from booting."""
        if not self.browser or not self.browser.is_connected():
            from playwright.sync_api import sync_playwright
            self.pw=self.pw or sync_playwright().start()
            self.browser=self.pw.chromium.connect_over_cdp(self.endpoint,timeout=8000)
            self.page,=[p for c in self.browser.contexts for p in c.pages if p.title()=='Durable lab']
            with urllib.request.urlopen(self.endpoint+'/json/version',timeout=5) as r:
                self.browser_id=json.load(r)['webSocketDebuggerUrl'].rsplit('/',1)[1]   # One per browser process.
        return self.page
    def resolve(self,name):
        """The one button whose accessible name and visible text both say name, as a handle on that very node.
        Returns (handle, pin). A different node gets a different pin, whatever it is called. None if there is any doubt."""
        page=self.live()
        if self.by_name:
            hits=page.get_by_role('button',name=name,exact=True,include_hidden=True).element_handles()
            if len(hits)!=1:return None
            h=hits[0]
            if not h.evaluate("""(el,name)=>{const text=x=>(x.innerText??x.textContent??x.value??'').trim();
                return el.isConnected&&el.ownerDocument===document&&(text(el)===''||text(el)===name)
                 &&[...document.querySelectorAll('button,[role=button],input[type=button],input[type=submit]')].every(x=>x===el||text(x)!==name)}""",name):return None
        else:h=page.query_selector('#control')
        if not h:return None
        try:same=bool(self.pinned) and page.evaluate('([a,b])=>a===b',[h,self.pinned])
        except Exception:same=False   # The old handle belonged to a page that is gone.
        if not same:self.pinned,self.pins=h,self.pins+1
        return self.pinned,self.pins
    def ask(self,js,arg=None,timeout=5,allowed=None):return self.lane.run(lambda:self.live().evaluate(js,arg),timeout=timeout,allowed=allowed)
    def gone(self,g,before,found):
        return found['basis']=='receiver_restarted' if self.keyed else super().gone(g,before,found)
    def observe(self,g):
        v=self.ask('()=>look()',timeout=10)
        b=g['write']['binding']
        # Identity and revision are checked again by a keyed receiver at commit.
        subject=[v['object'],v['revision']]
        if subject!=[b['object'],b['revision']]:raise Hold('subject')
        done=v['count']>0 and b['verb']=='select'   # An increment has no visible finished state. Only the ledger knows.
        role=dict(role='radio',group='Legend position',name=dict(state='known',value='Right'),selected=dict(state='known',value=done)) if b['verb']=='select' else dict(
            role='button',name=dict(state='known',value=v['object']),properties=dict(count=dict(state='known',value=v['count'])))
        seen=dict(subject=subject,instance=v['instance'],browser=self.browser_id,done=done,value=v['count'],node=role)
        if not self.keyed:
            hit=self.lane.run(lambda:self.resolve(b['object']),timeout=5) if self.exact else (None,0)
            seen.update(usable=bool(hit),pin=hit[1] if hit else None)
        return seen
    def deliver(self,op,g,before,timeout,allowed=None):
        if self.keyed:return self.read(self.ask('([o,b,i])=>submit(o,b,i)',[op,g['write']['binding'],before['instance']],timeout,allowed))
        # Real input cannot carry the binding. Name, revision and lifetime are checked just before the click.
        # The remaining gap needs exclusivity. A call that outlived its deadline must not click when the target wakes up.
        end=time.monotonic()+timeout
        def late():
            self.unsent.add(op)
            raise NotStarted
        def press():
            page,b=self.live(),g['write']['binding']
            if self.exact:
                hit=self.resolve(b['object'])
                if not hit or hit[1]!=before.get('pin'):return False   # Not the node that was observed. Nothing was sent.
                button=hit[0]
            else:button=page.get_by_role('button',name=b['object'],exact=True) if self.by_name else page.locator('#control')
            def look():
                """One read of the page: is this still the bound target, and could a click reach the button now? Sends nothing."""
                v=page.evaluate("""([name,byName,node])=>{const el=node||(byName?[...document.querySelectorAll('button')].find(x=>x.textContent===name):document.getElementById('control'));
                    let ready=false;if(el&&el.isConnected){const r=el.getBoundingClientRect(),top=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
                    ready=!el.disabled&&r.width>0&&r.height>0&&(top===el||el.contains(top))}return Object.assign(look(),{ready})}""",[b['object'],self.by_name,button if self.exact else None])
                same=not self.check_target or (v['object'],v['revision'],v['instance'])==(b['object'],b['revision'],before['instance'])
                return same,v['ready']
            def wanted():
                if self.recheck and allowed and not allowed():late()
            while True:
                if time.monotonic()>end:late()
                same,ready=look()
                if not same:return False
                if ready:break
                wanted()   # A stop can arrive while the button is not ready.
                time.sleep(.05)
            if self.exact and self.settle_first:
                # The browser's own waiting, done here where it costs nothing. Neither call sends input. Left to the click, it
                # used up the short limit on a busy machine, and the write stayed reserved although nothing had been sent.
                try:
                    for ready in (button.scroll_into_view_if_needed,lambda timeout:button.wait_for_element_state('stable',timeout=timeout)):ready(timeout=max(1,1000*(end-time.monotonic())))
                except Exception:late()
            self.before_click()
            def admit():
                self.at_admit()
                if self.recheck and not handed(allowed):late()
            # The admission comes last. Looking at the target can itself wait, on a busy page, for as long as it is busy.
            if not self.check_last:admit()
            same,ready=look()
            if not same:return False
            if time.monotonic()>end or not ready:late()
            if self.check_last:admit()
            self.at_click()
            # The only call here that can send input. A normal click keeps the browser's own hit test, so an input aimed at
            # the target cannot land on something that has covered it since. The limit is short, so no long wait follows the
            # last check. If it runs out, whether anything was sent is not known, and the write stays reserved.
            if self.force:button.click(force=True,timeout=max(1,1000*(end-time.monotonic())))
            else:button.click(timeout=CLICK_MS)
            return True
        if not self.lane.run(press,timeout=timeout+1,allowed=allowed,hand=False):return dict(state='refused',basis='receiver_refused',evidence={})
        return after_send(lambda:self.outcome(op,g,before,False))
    def read(self,r):
        if r['state']=='applied':return dict(state='applied',basis='receiver_record',evidence=r['record'])
        return dict(zip(('state','basis'),dict(never=('never','never_delivered'),refused=('refused','receiver_refused'),queued=('queued','receiver_queue'),
                                             lost=('unknown','receiver_restarted'))[r['state']]),evidence={})
    def outcome(self,op,g,before,cancel):
        # A receiver that restarted has lost its operation record. Its "never" would be ignorance, not proof.
        if self.keyed:return self.read(self.ask('([o,c,i])=>settle(o,c,i)',[op,cancel,before['instance'] if self.check_instance else None]))
        if op in self.unsent:return dict(state='never',basis='never_started',evidence={})
        return readback(self.observe(g),before,g)
    def check(self,g,r):
        """fits: the legend lies wholly inside every box that clips it, on both axes, and nothing hides or covers it.
        Read from layout, not from the page's own opinion. Outside the viewport it cannot be hit-tested, so that is unknown."""
        if r['kind']!='fits' or r.get('object')!=g['write']['binding']['object']:return dict(result='unknown',reason='unsupported_predicate',evidence=[])
        v=self.ask("""object=>{const el=document.getElementById('key'),plot=document.getElementById('plot');
            if(look().object!==object||!el||!plot||!plot.contains(el))return 'unknown';
            const k=el.getBoundingClientRect(),e=.5;
            if(k.width<=0||k.height<=0||!el.checkVisibility({opacityProperty:true,visibilityProperty:true}))return 'no';
            for(let p=el.parentElement;p;p=p.parentElement){const s=getComputedStyle(p),b=p.getBoundingClientRect();
              if(p!==plot&&s.overflowX==='visible'&&s.overflowY==='visible')continue;
              if(k.left<b.left-e||k.right>b.right+e||k.top<b.top-e||k.bottom>b.bottom+e)return 'no';}
            if(k.left<0||k.top<0||k.right>innerWidth||k.bottom>innerHeight)return 'unknown';
            for(const [x,y] of [[.5,.5],[.1,.1],[.9,.1],[.1,.9],[.9,.9]]){const t=document.elementFromPoint(k.left+k.width*x,k.top+k.height*y);if(t!==el&&!el.contains(t))return 'no';}
            return 'yes'}""",r['object'])
        return dict(result=dict(yes='satisfied',no='contradicted').get(v,'unknown'),reason='layout_geometry',evidence=['bounds'])

def after_send(look):
    """Once input may have left, no failure of the readback says anything about the input. NotStarted here is about the read."""
    try:return look()
    except Exception as e:return dict(state='unknown',basis='driver_unavailable',evidence=dict(error=type(e).__name__))
def readback(now,before,g):
    def held(why):return dict(state='unknown',basis=why,evidence={})
    if not g.get('exclusive'):return held('shared_target')
    if now['instance']!=before['instance']:return held('receiver_restarted')
    if now['subject']==before['subject'] and now['value']==before['value']+1:
        return dict(state='applied',basis='exclusive_readback',evidence=dict(before=before['value'],after=now['value']))
    return held('no_authoritative_absence')   # Zero is not proof that nothing is still queued.

class Counter(Driver):
    """AT-SPI press on a private GTK window through the bridge owned by the host (gtk_host.py)."""
    source='at_spi'
    rule='lab.gtk.press'
    rule_rev='1'
    op='invoke'
    deliver_kind='semantic'
    impacts=[]
    settle_s=.3
    def fences(self,before,seen):return before['instance']!=seen['instance']   # A press names the old application's bus address.
    def __init__(self,path):
        self.path=path
        self.lane=Lane()
    def ask(self,*args,timeout=5,allowed=None):
        def go():
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(timeout)
                s.connect(self.path)
                s.sendall(json.dumps(args).encode()+b'\n')
                return json.loads(s.makefile().readline())
        return self.lane.run(go,timeout=timeout+1,allowed=allowed)
    def observe(self,g):
        name=g['write']['binding']['object']
        v=self.ask('look',name)
        if v is None:raise Hold('subject')
        return dict(subject=[name],instance=v['instance'],done=False,value=v['value'],
                    node=dict(role='button',name=dict(state='known',value=name),properties=dict(count=dict(state='known',value=v['value']))))
    def deliver(self,op,g,before,timeout,allowed=None):
        if self.ask('press',g['write']['binding']['object'],before['instance'],timeout=timeout,allowed=allowed)=='stale':
            return dict(state='refused',basis='receiver_refused',evidence={})
        # AT-SPI acknowledges the call, not the click. Look for the result briefly, then let the reconciler finish.
        end=time.monotonic()+self.settle_s
        while (r:=after_send(lambda:self.outcome(op,g,before,False)))['state']!='applied' and time.monotonic()<end:time.sleep(.02)
        return r
    def outcome(self,op,g,before,cancel):return readback(self.observe(g),before,g)

def editor(c):
    from editor import Editor
    return Editor(c['socket'])
class FileCounter(Driver):
    """Lab receiver for storage faults. A file outside the store counts inputs, so it survives the device and sees every send."""
    source,rule_rev,op,deliver_kind,impacts='lab_file','1','invoke','typed',[]
    def __init__(self,path,keyed):
        self.path,self.keyed=path,keyed
        self.rule='lab.file.keyed' if keyed else 'lab.file.count'
    def lines(self):
        try:return open(self.path).read().split()
        except FileNotFoundError:return []
    def observe(self,g):
        n=len(self.lines())
        return dict(subject=[g['write']['binding']['object']],instance=self.path,done=False,value=n,node=dict(role='button'))
    def deliver(self,op,g,before,timeout,allowed=None):
        if allowed and not allowed():raise NotStarted
        with open(self.path,'a') as f:f.write(op+'\n')
        return self.outcome(op,g,before,False)
    def outcome(self,op,g,before,cancel):
        if not self.keyed:return readback(self.observe(g),before,g)
        if op in self.lines():return dict(state='applied',basis='receiver_record',evidence={})
        return dict(state='never',basis='never_delivered',evidence={}) if cancel else dict(state='unknown',basis='no_authoritative_absence',evidence={})

def geany(c):
    from geany import Geany
    return Geany(c['socket'])
def build(conf):
    kinds=dict(keyed=lambda c:Page(c['endpoint'],True,c.get('check_instance',True)),click=lambda c:Page(c['endpoint'],False,check_target=c.get('check_target',True),by_name=c.get('by_name',True),recheck=c.get('recheck',True)),gtk=lambda c:Counter(c['socket']),editor=editor,file=lambda c:FileCounter(c['path'],c.get('keyed',False)),geany=geany)
    return {k:kinds[c['kind']](c) for k,c in conf.items()}
