"""Two fictional pages, a normal browser driver and separate effect readbacks over a pipe."""
import json
import resource
import sys
import time
from diagnostic import require_private, HERE

SITE='https://draft.internal.invalid/'
URL=SITE+'left'
TITLE='Twin atlas'
LABEL='Preview'
PAGE="""<!doctype html><html lang="en"><title>Twin atlas</title><body>
<main aria-label="Drafts"><input id="editor" aria-label="Working draft" value="Heading">
<input id="aside" aria-label="Comments" value="Sidebar"><p id="count">Items</p>
<div><button id="north">Preview</button><button id="east">Inspect</button></div></main>
<script>
window.arrivals=[];
document.addEventListener('click',e=>{
  if(e.target.matches('button')) arrivals.push([location.pathname.substring(1),e.target.id,
     e.target.textContent, e.isTrusted]);
});
</script></body></html>"""
EDIT={
 'steady':'void 0',
 'counter':'document.querySelector("#count").textContent="Two items"',
 'reorder':'document.querySelector("#north").before(document.querySelector("#east"))',
 'remount':'document.querySelector("#north").replaceWith(document.querySelector("#north").cloneNode(true))',
 'name':'document.querySelector("#north").textContent="Details"',
 'row':'document.querySelector("#north").id="west"',
 'disabled':'document.querySelector("#north").disabled=true',
 'remove':'document.querySelector("#north").remove()',
}
READ="""() => [document.visibilityState,document.hasFocus(),document.activeElement.id,
     location.pathname.slice(1),document.title,document.querySelector('#editor').value,
     document.querySelector('#aside').value]"""


class Twin:
    def __init__(self,browser,mode,pos):
        assert mode in ('standard','off') and type(pos) is int and pos in (0,1)
        self.c=browser.new_context(offline=True,service_workers='block')
        self.stray=0
        def local(route):
            if route.request.resource_type=='document' and route.request.url in [SITE+s for s in ('left','right','replacement')]:
                return route.fulfill(status=200,content_type='text/html; charset=utf-8',body=PAGE)
            self.stray+=1
            return route.abort()
        self.c.route('**/*',local)
        pages=[self.c.new_page() for _ in range(2)]
        self.p,self.q=pages[::1 if pos==0 else -1]
        self.connections=[self.c.new_cdp_session(pg) for pg in pages]
        if mode=='off':
            for s in self.connections:s.send('Emulation.setFocusEmulationEnabled',{'enabled':False})
        self.pos=pos
        self.mode=mode
        self.epoch=0

    def snapshot(self):
        return [pg.evaluate(READ) for pg in (self.p,self.q)]

    def start(self):
        for pg,url in [(self.q,SITE+'right'),(self.p,URL)]:
            pg.goto(url,wait_until='load',timeout=4500)
            pg.locator('#editor').focus(timeout=1500)
        self.p.bring_to_front()
        self.p.locator('#editor').focus(timeout=1500)
        return dict(before=self.snapshot(),epoch=self.epoch,shared=self.shared())

    def shared(self):
        return len({s.send('Browser.getWindowForTarget')['windowId'] for s in self.connections})==1

    def edit(self,case):
        if case in EDIT:self.p.evaluate(EDIT[case])
        elif case=='other_tab_edit':self.q.evaluate(EDIT['counter'])
        elif case in ('switch','return'):
            self.epoch+=1
            self.q.bring_to_front()
            if case=='return':
                self.epoch+=1
                self.p.bring_to_front()
        elif case in ('other_focus','focus_return'):
            self.epoch+=1
            self.p.locator('#aside').focus(timeout=1500)
            if case=='focus_return':
                self.epoch+=1
                self.p.locator('#editor').focus(timeout=1500)
        elif case=='navigation':
            self.p.goto(SITE+'replacement',wait_until='load',timeout=4500)
            self.p.locator('#editor').focus(timeout=1500)
        else:raise ValueError('unregistered case')
        return dict(now=self.snapshot(),epoch=self.epoch,shared=self.shared())

    def page(self):
        cpu=time.process_time_ns()
        start=time.perf_counter_ns()
        visible,focus,field,part,title,_,_=self.p.evaluate(READ)
        btn=self.p.get_by_role('button',name=LABEL,exact=True).and_(self.p.locator('button#north'))
        reason=next((k for k,val in (
            ('document',part=='left' and title==TITLE and self.p.url==URL),
            ('foreground',visible=='visible' and focus),('field',field=='editor'),
            ('control',btn.count()==1 and btn.is_visible() and btn.is_enabled(timeout=1200))) if not val),None)
        at=time.perf_counter_ns()
        cpu2=time.process_time_ns()
        attempted=reason is None
        response=False
        if attempted:
            try:
                btn.click(timeout=1400)
                response=True
            except self.timeout:
                reason='timeout'
        return dict(attempt=attempted,reply=response,reason=reason,check_ns=at-start,check_cpu_ns=cpu2-cpu,
            send_ns=time.perf_counter_ns()-at,send_cpu_ns=time.process_time_ns()-cpu2)

    def judge(self,attempt):
        if attempt:
            # An AT-SPI acceptance may precede the application callback.
            limit=time.monotonic()+.45
            while time.monotonic()<limit:
                if any(pg.evaluate('arrivals.length') for pg in (self.p,self.q)):break
                self.p.wait_for_timeout(12)
        # Same grace even for a claimed hold, followed by final independent reads.
        self.p.wait_for_timeout(45)
        return dict(after=self.snapshot(),receipts=[pg.evaluate('arrivals') for pg in (self.p,self.q)],
                    shared=self.shared(),others=self.stray,
                    client_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

    def close(self):self.c.close()


def run():
    require_private()
    from playwright.sync_api import sync_playwright,TimeoutError
    Twin.timeout=TimeoutError
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,
                              args=['--force-renderer-accessibility'])
        t=None
        try:
            for line in sys.stdin:
                op,value=json.loads(line)
                if op=='end':return
                if op=='open':
                    assert t is None
                    t=Twin(br,*value)
                    result=dict(chromium=br.version)
                elif op=='start':result=t.start()
                elif op=='edit':result=t.edit(value)
                elif op=='page':result=t.page()
                elif op=='judge':result=t.judge(value)
                elif op=='close':
                    t.close()
                    t=None
                    result=True
                else:raise ValueError('protocol')
                print(json.dumps(result,separators=(',',':')),flush=True)
        finally:
            if t:t.close()
            br.close()


if __name__=='__main__':run()
