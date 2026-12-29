"""Control when focus emulation is changed. Private headless twins only, no actions."""
import json
from pathlib import Path
import select
import subprocess
import sys
import time
from diagnostic import HERE,require_private,isolated
from provider import Twin,URL,SITE,PAGE

VARIANTS=('default','early','loaded','each')
PHASES=('start','peer','counter','back','field','one','swap','restore','both','last')


def produce():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,
                              args=['--force-renderer-accessibility'])
        try:
            for pos in [0,1]:
                for content in [False,True]:
                    for variant in VARIANTS:
                        t=Twin(br,'standard',pos)
                        def off():
                            for c in t.connections:
                                c.send('Emulation.setFocusEmulationEnabled',dict(enabled=False))
                        def load(pg,url):
                            if content:pg.set_content(PAGE,timeout=4500)
                            else:pg.goto(url,wait_until='load',timeout=4500)
                            pg.locator('#editor').focus(timeout=1500)
                        def record(phase):
                            data=t.snapshot()
                            print(json.dumps(dict(phase=phase,setting=variant,order=pos,method='content' if content else 'navigate',
                                  shared=t.shared(),focus=[a[1] for a in data],visible=[a[0] for a in data],
                                  version=br.version,other=t.stray)),flush=True)
                            if sys.stdin.readline().strip()!='observed':raise RuntimeError('observer')
                        try:
                            if variant=='early':off()
                            load(t.q,SITE+'right')
                            load(t.p,URL)
                            t.p.bring_to_front()
                            if variant in ('loaded','each'):off()
                            record('start')
                            t.q.bring_to_front()
                            record('peer')
                            t.q.evaluate("document.getElementById('count').textContent='Updated'")
                            record('counter')
                            t.p.bring_to_front()
                            record('back')
                            t.p.locator('#aside').focus(timeout=1500)
                            record('field')
                            load(t.p,URL)
                            if variant=='each':off()
                            record('one')
                            t.q.bring_to_front()
                            record('swap')
                            t.p.bring_to_front()
                            record('restore')
                            load(t.q,SITE+'right')
                            load(t.p,URL)
                            t.p.bring_to_front()
                            if variant=='each':off()
                            record('both')
                            t.q.bring_to_front()
                            record('last')
                        finally:t.close()
        finally:br.close()


def observe(python,output):
    from system import Observer,GLib,Incomplete,has,SELECTED
    observer=Observer()
    with subprocess.Popen([python,'-B',__file__,'produce'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        try:
            with output.open('x') as f:
                while select.select([p.stdout],[],[],25)[0]:
                    msg=p.stdout.readline()
                    if not msg:break
                    data=json.loads(msg)
                    if data['phase']=='start':observer.path=None
                    deadline=time.monotonic()+3
                    time.sleep(.05)
                    data['selected']=None
                    while time.monotonic()<deadline:
                        try:
                            _,_,bar,_=observer.locate()
                            tabs=[i for i in observer.children(bar) if observer.role(i)=='page tab']
                            ids=[j for j,x in enumerate(tabs) if has(observer.state(x),SELECTED)]
                            if len(ids)==1 and len(tabs)==2:
                                data['selected']=int(ids[0]!=data['order'])
                                break
                        except (GLib.Error,Incomplete):pass
                        time.sleep(.03)
                    observer.flush()
                    print(json.dumps(data,separators=(',',':'),sort_keys=True),file=f,flush=True)
                    p.stdin.write('observed\n')
                    p.stdin.flush()
            if p.wait(timeout=8):raise RuntimeError('producer exited')
        finally:
            if p.poll() is None:p.terminate();p.wait()


def score(path):
    from collections import Counter,defaultdict
    variants=defaultdict(Counter)
    phases=defaultdict(list)
    rows=[json.loads(l) for l in path.read_text().splitlines()]
    plan=[(o,m,v,p) for o in (0,1) for m in ('navigate','content') for v in VARIANTS for p in PHASES]
    for row,(o,m,v,p) in zip(rows,plan,strict=True):
        assert [o,m,v,p]==[row[x] for x in ('order','method','setting','phase')]
        assert row['shared'] and not row['other']
        sel=row['selected']
        right=sel is not None and row['focus']==[sel==0,sel==1]
        label='?' if sel is None else '=' if right else '2' if all(row['focus']) else '0' if not any(row['focus']) else '!'
        variants[m+'/'+v].update(n=1,observed=sel is not None,both=all(row['focus']),match=right,
            both_visible=row['visible']==['visible','visible'],order_kept=sel==int(p in ('peer','counter','swap','last')))
        phases[f'{m}/{v}/{o}'].append(label)
    return dict(total=len(rows),rates=variants,phases={k:''.join(v) for k,v in phases.items()})


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1]=='produce':
        require_private()
        produce()
    elif sys.argv[1]=='observe':
        require_private()
        observe(sys.argv[2],Path(sys.argv[3]))
    elif sys.argv[1]=='--check':
        print(json.dumps(score(Path(sys.argv[2])),sort_keys=True,indent=1))
    else:
        dest=Path(sys.argv[1]).resolve()
        if HERE.parents[1] not in dest.parents or dest.exists():raise ValueError('fresh lab destination')
        isolated(['/usr/bin/python3','-B',__file__,'observe',sys.executable,str(dest)],seconds=360)
