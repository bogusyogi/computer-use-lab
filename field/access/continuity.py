"""Observe document-local interruption history in private, offline twin tabs."""
import json,sys
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
from provider import Twin
from diagnostic import isolated, require_private

CASES=('steady','counter','reorder','other_tab_edit','switch','return','other_focus','focus_return','typing','caret','navigate')
def plan():
    return product(('standard','calibrated'),range(2),CASES)
ARM="""() => {
  window.changes=[];
  for(const k of ['blur','focusout','visibilitychange','keydown','beforeinput','pointerdown'])
    window.addEventListener(k,()=>changes.push(k),true);
}"""
READ="""() => {
 const current=document.hasFocus() && document.activeElement.id==='editor';
 const e=window.changes;
 const scope=!!e && current;
 const quiet=scope && !e.some(k=>['blur','focusout','visibilitychange'].includes(k));
 const untouched=quiet && e.length===0;
 return [current,e||null,scope,quiet,untouched];
}"""
def run():
    require_private()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        for mode,pos in product(('standard','calibrated'),range(2)):
            t=Twin(browser,'standard',pos)
            try:
                for case in CASES:
                    def calibrate():
                        if mode=='calibrated':
                            for s in t.connections:s.send('Emulation.setFocusEmulationEnabled',dict(enabled=False))
                    assert t.start()['shared']
                    calibrate()
                    t.p.evaluate(ARM)
                    start=t.p.evaluate(READ)
                    assert start==[True,[],True,True,True]
                    if case in ('typing','caret'):
                        t.p.keyboard.press('x' if case=='typing' else 'End')
                    elif case=='navigate':
                        t.p.reload()
                        t.p.locator('#editor').focus()
                        calibrate()
                    else:t.edit(case)
                    immediate=t.p.evaluate(READ)
                    t.p.wait_for_timeout(100)
                    later=t.p.evaluate(READ)
                    assert t.shared() and t.stray==0
                    print(json.dumps([mode,pos,case,browser.version,immediate,later]),flush=True)
            finally:t.close()
        browser.close()

def score(file):
    result=defaultdict(Counter)
    for k,line in zip(plan(),file.read_text().splitlines(),strict=True):
        mode,pos,case,version,now,late=json.loads(line)
        assert (mode,pos,case)==k
        for at,data in [('now',now),('later',late)]:
            for i,name in [(0,'current'),(2,'document'),(3,'focus'),(4,'input')]:
                valid=case in CASES[:4]
                r=result[mode+'/'+at+'/'+name]
                r['valid']+=int(valid and data[i])
                r['false_allow']+=int(not valid and data[i])
                if not valid and data[i]:r[case]+=1
    print(json.dumps(result,indent=1,sort_keys=True))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    if sys.argv[1]=='--check':score(Path(sys.argv[2]))
    elif sys.argv[1]=='--child':
        with Path(sys.argv[2]).open('x') as out:
            sys.stdout=out
            run()
    else:
        isolated([sys.executable,'-B',__file__,'--child',str(Path(sys.argv[1]).resolve())],seconds=240)
