"""Simultaneous page and AT-SPI histories in one isolated headless browser."""
import sys,json,subprocess,time
from pathlib import Path
from collections import Counter,defaultdict
from diagnostic import isolated,require_private
from continuity import ARM,READ,plan,Twin

def pages():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,args=['--force-renderer-accessibility'])
        prior=None
        for mode,pos,k in plan():
            if prior!=(mode,pos):
                if prior:t.close()
                t=Twin(b,'standard',pos)
                prior=mode,pos
            def calibrate():
                if mode=='calibrated':
                    for c in t.connections:c.send('Emulation.setFocusEmulationEnabled',dict(enabled=False))
            assert t.start()['shared']
            calibrate()
            print('ready',flush=True)
            assert input()=='arm'
            t.p.evaluate(ARM)
            assert t.p.evaluate(READ)==[True,[],True,True,True]
            if k in ('typing','caret'):t.p.keyboard.press('x' if k=='typing' else 'End')
            elif k=='navigate':
                t.p.reload()
                t.p.locator('#editor').focus()
                calibrate()
            else:t.edit(k)
            assert t.shared() and not t.stray
            print(json.dumps([b.version,t.p.evaluate(READ)]),flush=True)
            assert input()=='next'
        t.close()
        b.close()

def observe(py,out):
    from system import Observer,compare,Incomplete,GLib
    r=Observer()
    with subprocess.Popen([py,'-B',__file__,'pages'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p,out.open('x') as f:
        for mode,pos,k in plan():
            assert p.stdout.readline().strip()=='ready'
            deadline=time.monotonic()+6
            while True:
                try:
                    a=r.read(require_titles=False)
                    v=a.observed
                    if v['selected']==pos and v['doc']=='left' and v['focus']==['editor']:break
                except (Incomplete,GLib.Error):pass
                if time.monotonic()>deadline:raise RuntimeError('unbound start')
                time.sleep(.05)
            r.flush()
            print('arm',file=p.stdin,flush=True)
            version,page=json.loads(p.stdout.readline())
            early=r.flush()
            time.sleep(.1)
            now=r.read(require_titles=False)
            poll,events=compare(a,now,early+r.flush())
            _,initial=compare(a,now,early)
            print(json.dumps([mode,pos,k,version,page,poll,initial,events]),file=f,flush=True)
            print('next',file=p.stdin,flush=True)
        assert p.wait(timeout=20)==0

def score(path):
    groups=defaultdict(Counter)
    for key,line in zip(plan(),path.read_text().splitlines(),strict=True):
        mode,pos,k,version,page,poll,early,all_events=json.loads(line)
        assert key==(mode,pos,k)
        valid=k in ('steady','counter','reorder','other_tab_edit')
        for label,e in [('missing',{}),('early',early),('full',all_events)]:
            allowed=poll is None and not(e.get('lost_tab') or e.get('lost_field'))
            for route,decision in [('outside',allowed),('both',allowed and page[-1]),('page',page[-1])]:
                g=groups['/'.join([mode,label,route])]
                g['valid']+=int(valid and decision)
                g['false']+=int(not valid and decision)
                if not valid and decision:g[k]+=1
    print(json.dumps(groups,sort_keys=True,indent=1))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1]=='pages':require_private();pages()
    elif sys.argv[1]=='observe':require_private();observe(sys.argv[2],Path(sys.argv[3]))
    elif sys.argv[1]=='--check':score(Path(sys.argv[2]))
    else:isolated(['/usr/bin/python3','-B',__file__,'observe',sys.executable,str(Path(sys.argv[1]).resolve())],seconds=600)
