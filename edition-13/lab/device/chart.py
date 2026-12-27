"""Cooperative test target. Playwright and CDP live on one driver thread."""
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
from pathlib import Path

PAGE="""<!doctype html><meta charset=utf-8><title>Lab</title>
<style>#plot{position:relative;width:160px;height:60px;overflow:hidden}
#key{position:absolute;width:30px;left:0;top:5px;height:20px}
</style>
<fieldset><legend>Legend position</legend>
<label><input type=radio name=dir id=l checked>Left</label>
<label><input type=radio name=dir id=r>Right</label>
</fieldset>
<div id=plot><div id=key>Key</div></div>
<script>
let doc='chart42',revision='doc19',original=document.getElementById('r');
const commits=[];
const trace={inputs:[],commits};
document.addEventListener('change', e=>trace.inputs.push([e.target.id,doc]),true);
window.propose=x=>{
 if(doc!==x.object || revision!==x.revision || x.account!=='work' ||
   x.destination.kind!=='none' || x.payload.id!=='legendRight' || x.payload.revision!=='value1' ||
   x.verb!=='select' || document.querySelectorAll('#r').length!==1 ||
   original!==document.getElementById('r') || original.disabled || original.checked ||
   commits.length!==0)return 'rejected';
 // The receiver handles one predetermined local update synchronously.
 // No external listeners, yields, other mutations or general expressions.
 original.checked=true;
 document.getElementById('key').style.left='XXpx';
 commits.push([doc,revision,x.payload.id]);
 original.dispatchEvent(new Event('change',{bubbles:true}));
 return 'applied';
};
window.measure=()=>{
 let p=document.getElementById('plot').getBoundingClientRect(), k=document.getElementById('key').getBoundingClientRect();
 return k.left>=p.left && k.right<=p.right && k.top>=p.top && k.bottom<=p.bottom;
};
</script>"""
class Chart:
    def __init__(self):
        self.queue=ThreadPoolExecutor(max_workers=1)
        self.run(self.open)
    def run(self,fn,*args):return self.queue.submit(fn,*args).result(timeout=20)
    def open(self):
        self.pw=sync_playwright().start()
        self.browser=self.pw.chromium.launch(headless=True,executable_path='/usr/bin/chromium')
    def reset(self,clip=False):
        if hasattr(self,'page'):self.page.close()
        self.page=self.browser.new_page(offline=True)
        self.page.set_content(PAGE.replace('XX','150' if clip else '118'))
        self.cdp=self.page.context.new_cdp_session(self.page)
        self.cdp.send('Accessibility.enable')
    def observe(self):
        nodes=self.cdp.send('Accessibility.getFullAXTree')['nodes']
        right,=[n for n in nodes if n['role']['value']=='radio' and n['name']['value']=='Right']
        state=next(x['value']['value'] for x in right['properties'] if x['name']=='checked')
        assert state in ('true','false')
        return right['backendDOMNodeId'],state=='true'
    def deliver(self,binding):
        return self.page.evaluate('b=>window.propose(b)',binding)
    def fits(self):return self.page.evaluate('()=>window.measure()')
    def trace(self):return self.page.evaluate('()=>trace')
    def mutate(self,what):
        # Fault injector only. The caller does not have this interface.
        self.page.evaluate({'doc':"doc='other'",'revision':"revision='doc20'",
                            'swap':"original.replaceWith(original.cloneNode(true))",
                            'disabled':'original.disabled=true'}[what])
    def close(self):
        def cleanup():
            self.browser.close()
            self.pw.stop()
        self.run(cleanup)
        self.queue.shutdown()
