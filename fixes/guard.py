"""Does holding a button notice that the same button now means something else?   python3 -B guard.py OUTPUT COHORT REPEATS

old = the guard published in browser/rules.patch. new = guard.js. The page records everything that receives any part of the press, not
only a click. invisible = the program behind the button changes and the page shows nothing. No check in the page can see that.
"""
import json,os,re,sys
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright
H=Path(__file__).parent;patch=(H/'../browser/rules.patch').read_text()
HOLD=re.search('const HOLD: &str = r#"(.*?)"#;',patch,re.S)[1].replace('\n+','\n').replace('__SEL__','"#target"');FREE=re.search('const FREE: &str = "(.*?)";',patch)[1]
CASES=('plain','colour_changes','replaced','renamed','link_changes','row_changes','earlier_listener','acts_on_press','covered','invisible')
PAGE='''<ul><li><span id=who>Anna</span> <a id=target href="#a" style="display:inline-block;width:180px;height:50px">Open</a></li></ul><script>
const kase='%s',t=document.getElementById('target');window.got=[];let id='A';
const now=()=>[t.textContent,who.textContent,t.getAttribute('href'),id].join('/');
document.addEventListener('click',e=>e.preventDefault());
t.addEventListener(kase==='acts_on_press'?'pointerdown':'click',()=>got.push(now()));
if(kase==='earlier_listener')window.addEventListener('pointerdown',e=>{if(e.target.id!=='target')got.push('early '+e.target.id)},true);
let once=0;t.addEventListener('pointermove',()=>{if(once++)return;
 if(kase==='colour_changes')t.style.background='#def';if(kase==='renamed')t.textContent='Delete';if(kase==='link_changes')t.setAttribute('href','#b');if(kase==='row_changes'||kase==='acts_on_press')who.textContent='Ben';if(kase==='invisible')id='B';
 if(kase==='replaced'||kase==='earlier_listener'){const v=t.cloneNode(true);v.id='other';v.addEventListener('click',()=>got.push('other'));t.replaceWith(v)}
 if(kase==='covered'){const r=t.getBoundingClientRect(),l=document.createElement('button');l.id='lid';l.style.cssText=`position:absolute;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px`;l.onclick=()=>got.push('lid');document.body.append(l)}});
</script>'''
def one(b,arm,case):
    p=b.new_page()
    try:
        if arm=='new':p.add_init_script(path=str(H/'guard.js'))
        p.route('http://page.test/',lambda r:r.fulfill(body=PAGE%case,content_type='text/html'));p.goto('http://page.test/')
        seen=p.evaluate("__guard.mean('#target')") if arm=='new' else None;c=p.locator('#target').bounding_box()
        a=p.evaluate("m=>__guard.arm('#target',m)",seen) if arm=='new' else p.evaluate(HOLD)
        if a not in('armed','held'):return 'held',a
        p.mouse.move(c['x']+20,c['y']+20);p.mouse.down();p.mouse.up();p.wait_for_timeout(20)
        said=p.evaluate('__guard.free()') if arm=='new' else p.evaluate(FREE);got=p.evaluate('got');good=['Open/Anna/#a/A']
        return ('once' if got==good else 'held' if not got else 'wrong_effect'),json.dumps([said,got])
    finally:p.close()
def main(out,cohort,n):
    rows=[]
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.environ['CU_CHROMIUM'])
        for i in range(int(n)):
            for c in CASES:
                for a in('old','new'):r=one(b,a,c);rows.append(dict(case=c,arm=a,rep=i,result=r[0],note=r[1]))
        v=b.version;b.close()
    Path(out).write_text(json.dumps(dict(cohort=cohort,browser=v,rows=rows)))
    for c in CASES:print(c,' | '.join(f"{a}: {dict(Counter(r['result'] for r in rows if r['case']==c and r['arm']==a))}" for a in('old','new')),[r['note'] for r in rows if r['case']==c and r['arm']=='new'][0][:150])
if __name__=='__main__':main(*sys.argv[1:])
