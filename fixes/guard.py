"""Does holding a button notice that the same button now means something else?   python3 -B guard.py OUTPUT COHORT REPEATS

old = the first guard, in browser/rules.patch. kept = the second, guard-2.js, as published at f8eb705. new = guard.js. The page records everything that receives any part of the press, not
only a click. invisible = the program behind the button changes and the page shows nothing. No check in the page can see that.
outside_changes = plain text elsewhere on the page changes. That is let through on purpose, or a clock would block every press.
Besides the effect, the guard's own account is judged: it may not say held when something had already happened.
"""
import json,os,re,sys
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright
H=Path(__file__).parent;patch=(H/'../browser/rules.patch').read_text()
HOLD=re.search('const HOLD: &str = r#"(.*?)"#;',patch,re.S)[1].replace('\n+','\n').replace('__SEL__','"#target"');FREE=re.search('const FREE: &str = "(.*?)";',patch)[1]
CASES=('plain','colour_changes','replaced','renamed','link_changes','row_changes','earlier_listener','acts_on_press','covered','invisible',
 'far_text','row_field','hidden_value','formaction','heading','since_the_look','outside_changes','acts_then_changes','leaves_on_press','leaves_on_click')
PAGE='''<h2 id=head>Account 1</h2><p id=clock>10:00</p><form onsubmit="return false"><input type=hidden name=order value=1 id=order><ul><li><span id=who>Anna</span><input id=qty value=1><span id=far></span> <button id=btn hidden formaction="/a">Send</button><a id=target href="#a" style="display:inline-block;width:180px;height:50px">Open</a></li></ul></form><script>
const kase='%s';let t=document.getElementById('target');window.got=[];let id='A';if(kase==='far_text')far.textContent='x '.repeat(300)+'to Anna';if(kase==='formaction'){btn.hidden=false;t.id='was';t.hidden=true;t.style.display='none';btn.id='target';btn.style.cssText='width:180px;height:50px'}
const told=m=>fetch('/told?'+m,{keepalive:true});
if(kase==='formaction')t=document.getElementById('target');
const now=()=>kase==='formaction'?t.getAttribute('formaction'):['far_text','row_field','hidden_value','heading'].includes(kase)?[far.textContent.slice(-4),qty.value,order.value,head.textContent].join('/'):[t.textContent,who.textContent,t.getAttribute('href'),id].join('/');
document.addEventListener('click',e=>e.preventDefault());
t.addEventListener(['acts_on_press','acts_then_changes','leaves_on_press'].includes(kase)?'pointerdown':'click',()=>{got.push(now());if(kase==='acts_then_changes')who.textContent='Ben';if(kase.startsWith('leaves')){told(kase);location.href='/next'}});
if(kase==='far_text')window.changed=()=>{far.textContent='x '.repeat(300)+'to Ben!'};
if(kase==='earlier_listener')window.addEventListener('pointerdown',e=>{if(e.target.id!=='target')got.push('early '+e.target.id)},true);
let once=0;t.addEventListener('pointermove',()=>{if(once++)return;
 if(kase==='colour_changes')t.style.background='#def';if(kase==='renamed')t.textContent='Delete';if(kase==='link_changes')t.setAttribute('href','#b');if(kase==='row_changes'||kase==='acts_on_press')who.textContent='Ben';if(kase==='invisible')id='B';if(kase==='far_text')changed();if(kase==='row_field')qty.value=2;if(kase==='hidden_value')order.value=2;if(kase==='formaction')t.setAttribute('formaction','/b');if(kase==='heading')head.textContent='Account 2';if(kase==='outside_changes')clock.textContent='10:01';
 if(kase==='replaced'||kase==='earlier_listener'){const v=t.cloneNode(true);v.id='other';v.addEventListener('click',()=>got.push('other'));t.replaceWith(v)}
 if(kase==='covered'){const r=t.getBoundingClientRect(),l=document.createElement('button');l.id='lid';l.style.cssText=`position:absolute;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px`;l.onclick=()=>got.push('lid');document.body.append(l)}});
</script>'''
GOOD=dict(formaction='/a',far_text='Anna/1/1/Account 1',row_field='/1/1/Account 1',hidden_value='/1/1/Account 1',heading='/1/1/Account 1')
def one(b,arm,case):
    p=b.new_page();kept=arm!='old';told=[];saw=[]
    try:
        if arm=='new':p.expose_binding('__guardSaw',lambda _,x:saw.append(json.loads(x)))
        if kept:p.add_init_script(path=str(H/('guard.js' if arm=='new' else 'guard-2.js')))
        p.route('http://page.test/**',lambda r:(told.append(r.request.url) if 'told' in r.request.url else None,r.fulfill(body='next' if r.request.url[17:] else PAGE%case,content_type='text/html')));p.goto('http://page.test/')
        # The planner looks here. Anything after this is a change since the look.
        if arm=='new':p.evaluate('__guard.look()')
        if case=='since_the_look':p.evaluate("who.textContent='Ben'")
        seen=p.evaluate("__guard.%s('#target')"%('seen' if arm=='new' else 'mean')) if kept else None;c=p.locator('#target').bounding_box()
        a=p.evaluate("m=>__guard.arm('#target',m)",seen) if kept else p.evaluate(HOLD)
        if a not in('armed','held'):return 'held','not delivered',a
        p.mouse.move(c['x']+20,c['y']+20);p.mouse.down();p.mouse.up();p.wait_for_timeout(60)
        said=p.evaluate('window.__guard?__guard.free():null') if kept else p.evaluate(FREE)
        # As browser/rules.patch reads it. Gone with the page: the last thing the guard told the host. The two older ones had no such record.
        if arm=='new':how=(said or (saw[-1] if saw else {})).get('how','unknown')
        elif arm=='kept':how='delivered' if not said or not said['why'] else 'not delivered'
        else:how='not delivered' if said else 'delivered'
        got=[case] if told else p.evaluate('window.got||[]');good=[GOOD.get(case,'Open/Anna/#a/A')]
        clean=[case] if case.startswith('leaves') else good;r='once' if got==clean else 'held' if not got else 'wrong_effect'
        if case=='acts_then_changes' and got==good:r='begun'
        # Said held, or said done, against what the page itself recorded.
        if how=='not delivered' and got:r+=', and denied'
        if how=='delivered' and not got:r+=', and claimed'
        return r,how,json.dumps([said,saw[-1:],got])
    finally:p.close()
ARMS='old','kept','new'
def main(out,cohort,n):
    rows=[]
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.environ['CU_CHROMIUM'])
        for i in range(int(n)):
            for c in CASES:
                for a in ARMS:r=one(b,a,c);rows.append(dict(case=c,arm=a,rep=i,result=r[0],how=r[1],note=r[2]))
        v=b.version;b.close()
    Path(out).write_text(json.dumps(dict(cohort=cohort,browser=v,rows=rows)))
    for c in CASES:print(c,' | '.join(f"{a}: {dict(Counter(r['result']+' ['+r['how']+']' for r in rows if r['case']==c and r['arm']==a))}" for a in ARMS),[r['note'] for r in rows if r['case']==c and r['arm']=='new'][0][:150])
if __name__=='__main__':main(*sys.argv[1:])
