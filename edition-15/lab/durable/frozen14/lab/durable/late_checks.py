"""What can still go wrong between the click driver's wait and its click. Real Chromium, the driver called directly.

python3 -B late_checks.py OUTPUT COHORT REPEATS
busy   the page is busy for 1.5 s once the button is found ready, and a stop arrives while the last check waits on it
cover  another button covers the target after the last check, just before the click call. Its inputs are counted too
guarded must give no input anywhere. check_before_look and forced_click each undo one of the two fixes and must give one.
"""
import json,platform,sys,tempfile,threading,time
from pathlib import Path
import shards
from device import NotStarted
from drivers import Page
from harness import chromium,grant,Browser
ARMS=dict(busy=('guarded','check_before_look'),cover=('guarded','forced_click'))
COVER='''()=>{const t=document.getElementById('control').getBoundingClientRect(),b=document.createElement('button');b.id='other';b.textContent='other';window.otherClicks=0;
 b.onclick=()=>window.otherClicks++;b.style.cssText=`position:fixed;left:${t.left-5}px;top:${t.top-5}px;width:${t.width+10}px;height:${t.height+10}px;z-index:9`;document.body.appendChild(b)}'''
def main(out,cohort,repeats):
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-late-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version):
        host=Browser(page)
        d=Page(endpoint,False)
        for rep in range(int(repeats)):
            for case,arms in ARMS.items():
                for arm in arms:
                    n=len(rows)+1
                    item=f'item-{n:04d}'
                    page.evaluate("()=>{document.getElementById('other')?.remove();window.otherClicks=0}")
                    host.reset(item,False)
                    g=grant(item,'click')
                    g['write']=g['open']['requirements'][0]
                    before=d.observe(g)
                    wanted=[True]
                    def interfere():
                        d.before_click=d.at_click=lambda:None
                        if case=='busy':
                            d.page.evaluate('()=>{setTimeout(()=>{const e=Date.now()+1500;while(Date.now()<e){}},0)}')
                            time.sleep(.05)
                            threading.Timer(.3,lambda:wanted.__setitem__(0,False)).start()   # The stop.
                        else:d.page.evaluate(COVER)
                    d.before_click,d.at_click=(interfere,lambda:None) if case=='busy' else (lambda:None,interfere)
                    d.check_last,d.force=arm!='check_before_look',arm=='forced_click'
                    try:reply=d.deliver(f'op-{n}',g,before,6,allowed=lambda:wanted[0])['state']
                    except NotStarted:reply='not_started'
                    except Exception as e:reply=type(e).__name__
                    time.sleep(.3)
                    t=host.trace()
                    inputs,other=len(t['inputs']),page.evaluate('()=>window.otherClicks||0')
                    rows.append(dict(id=n,case=case,variant=arm,rep=rep,reply=reply,inputs=inputs,other_button=other,result='held' if not inputs and not other else 'failed'))
    data=dict(cohort=cohort,browser=version,platform=platform.platform(),sources=shards.sources('late_checks.py'),rows=rows)
    with Path(out).open('x') as f:json.dump(data,f)
    for r in rows:
        if r['rep']==0:print(r['case'],r['variant'],r['reply'],'inputs',r['inputs'],'other',r['other_button'],r['result'])
    from collections import Counter
    print(dict(Counter((r['case']+'/'+r['variant']+'/'+r['result']) for r in rows)))
if __name__=='__main__':main(*sys.argv[1:])
