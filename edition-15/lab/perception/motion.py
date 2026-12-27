"""Test the same area rule on a moving surface. Each frame has the same winner."""
import argparse
import json
import random
import sys

from playwright.sync_api import sync_playwright
from sense import COLORS, W, H, fixture, observe, measure, summarize


def run(path):
    trials=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True, executable_path=path, args=["--disable-dev-shm-usage"])
        context=browser.new_context(offline=True, viewport=dict(width=W,height=H),device_scale_factor=1)
        page=context.new_page()
        cdp=context.new_cdp_session(page)
        cdp.send("Accessibility.enable")
        cdp.send("DOM.enable")
        for seed in range(930211,930219):
            html,_,question,_,box=fixture("bands", seed, 0)
            n=box[2]
            winner,other=random.Random(seed).sample(["red","blue"],2)
            page.set_content(html)
            page.evaluate("""() => {
                window.changes=0;
                new MutationObserver(m=>window.changes+=m.length).observe(document.body,
                    {attributes:true, childList:true, subtree:true, characterData:true});
            }""")
            def draw(top):
                page.evaluate("""async ([base,ink,top])=>{
                    const c=document.querySelector('canvas'),ctx=c.getContext('2d'),n=c.width;
                    ctx.fillStyle=base;
                    ctx.fillRect(0,0,n,n);
                    ctx.fillStyle=ink;
                    ctx.fillRect(0,top,n,2*n/5);
                    await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                }""",[COLORS[winner],COLORS[other],top])
                assert observe(cdp,question)==(None,None,box)

            # The paint clock advances between the first two reads only.
            class Clock:
                reads=0
                def send(self,command,args):
                    assert command=="Page.captureScreenshot"
                    if self.reads==1:
                        draw(0)
                    self.reads+=1
                    return cdp.send(command,args)

            draw(n//5)
            a=measure(cdp,box,"target",seed)
            stable=measure(cdp,box,"certified",seed)
            clock=Clock()
            moving=measure(clock,box,"certified",seed)
            b=measure(cdp,box,"target",seed)
            assert clock.reads==2
            assert winner==a["answer"]==b["answer"]==stable["answer"]
            assert moving["answer"]==other
            changes=page.evaluate("window.changes")
            assert changes==0
            trials.append(dict(seed=seed,truth=winner,target=box,mutations=changes,
                               results=dict(before=a,after=b,stable=stable,moving=moving)))
        out=dict(seed=930211,chromium=browser.version,trials=trials,
                 summary={k:summarize(trials,k) for k in trials[0]["results"]})
        browser.close()
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    args=parser.parse_args()
    json.dump(run(args.chromium),sys.stdout,separators=(",",":"))
    print()
