"""How long after the last "still wanted?" question can an input still take effect? Measured for each driver.

python3 -B window.py OUTPUT COHORT PART [REPEATS]     PART is browser, gtk, neovim or geany. Unprivileged user.
normal  milliseconds from the last check until the driver call returned with the input applied. An upper bound on the window.
busy    the target is busy for BUSY seconds when the input is sent, and the answer to the check turns false right after it was
        asked. Records whether the input still took effect, and how long after the check.
"""
import json,platform,sys,tempfile,time,threading
from pathlib import Path
import shards
from harness import chromium,grant,Browser
BUSY=1.5
def spread(x):
    s=sorted(x)
    return dict(n=len(x),median_ms=round(s[len(s)//2],2),p95_ms=round(s[max(0,int(len(s)*.95)-1)],2),max_ms=round(s[-1],2),samples_ms=[round(v,3) for v in x])
def one(d,op,g,effects,busy=None,limit=6):
    """Returns (ms from last check to return, or to the effect when busy; whether the effect happened after the flip)."""
    before=d.observe(g)
    checked,wanted=[0.0],[True]
    def allowed():
        answer=wanted[0]
        checked[0]=time.monotonic()
        if answer and busy:wanted[0]=False   # The stop arrives just after the question was answered.
        return answer
    n=effects()   # Read before the target is made busy, or this read would wait the busy time out.
    if busy:busy()
    try:d.deliver(op,g,before,8,allowed=allowed)
    except Exception:pass
    if not busy:
        assert effects()==n+1,'not applied'
        return (time.monotonic()-checked[0])*1000,True
    end=time.monotonic()+limit
    while time.monotonic()<end and effects()==n:time.sleep(.01)
    return (time.monotonic()-checked[0])*1000,effects()==n+1
def study(d,reset,effects,busy,repeats,busy_repeats=3):
    normal=[]
    for i in range(repeats):
        g=reset(i)
        normal.append(one(d,f'op-{i}',g,effects)[0])
    late=[]
    for i in range(busy_repeats):
        g=reset(9000+i)
        ms,happened=one(d,f'busy-{i}',g,effects,busy)
        late.append(dict(took_effect_after_the_stop=happened,ms=round(ms,1)))
    return dict(normal=spread(normal),busy=late)
def main(out,cohort,part,repeats=100):
    repeats=int(repeats)
    rows={}
    with tempfile.TemporaryDirectory(prefix='cu-window-',ignore_cleanup_errors=True) as tmp:
        def g(driver,item,**k):
            x=grant(item,driver,**k)
            x['write']=x['open']['requirements'][0]
            return x
        if part=='browser':
            from drivers import Page
            with chromium(tmp) as (endpoint,page,version):
                host=Browser(page)
                for name,keyed in (('click',False),('keyed',True)):
                    d=Page(endpoint,keyed)
                    def reset(i,name=name,keyed=keyed):
                        host.reset(f'item-{i:04d}',False)
                        return g(name,f'item-{i:04d}',**(dict(verb='select') if keyed else {}))
                    def busy():
                        page.evaluate(f'()=>setTimeout(()=>{{const e=Date.now()+{int(BUSY*1000)};while(Date.now()<e){{}}}},30)')
                        time.sleep(.1)
                    rows[name]=study(d,reset,lambda:page.evaluate('()=>trace().commits.length'),busy if keyed else None,repeats,3 if keyed else 0)
        elif part=='gtk':
            import os,signal
            from drivers import Counter
            from gtk_host import Gtk
            host=Gtk(tmp)
            d=Counter(host.path)
            def reset(i):
                host.reset(f'item-{i:04d}',False)
                return g('gtk',f'item-{i:04d}')
            count=[0]
            def effects():
                if host.p.poll() is None and not frozen[0]:count[0]=host.trace()['count']
                return count[0]
            frozen=[False]
            def busy():
                # Only the bridge that performs the press stops answering, then carries on.
                frozen[0]=True
                pids=[p for p in children(host.p.pid) if b'inner' in Path(f'/proc/{p}/cmdline').read_bytes().split(b'\0')]
                assert pids
                for p in pids:os.kill(p,signal.SIGSTOP)
                def wake():
                    for p in pids:os.kill(p,signal.SIGCONT)
                    frozen[0]=False
                threading.Timer(BUSY,wake).start()
            rows['gtk']=study(d,reset,effects,busy,repeats)
            host.close()
        else:
            os_=__import__('os')
            if part=='neovim':
                import save_study
                from editor import Editor as Driver_
                folder=Path(tmp)/'n'
                folder.mkdir()
                ed=save_study.Nvim(folder,'alpha')
                sock,path=ed.sock,ed.dir/'a/same.txt'
                bind=lambda:ed.bind('A')
                edit=lambda i:ed.lua("vim.api.nvim_buf_set_lines(A,0,-1,true,{...})",f'draft {i}')
                busy=lambda:(ed.lua(f"vim.defer_fn(function()vim.uv.sleep({int(BUSY*1000)})end,10)"),time.sleep(.1))
                run=lambda:body()
                x=None
            else:
                import geany_study,desktop
                from geany import Geany as Driver_
                x=desktop.display()
                env=x.__enter__()
                folder=Path(tmp)/'g'
                folder.mkdir()
                ed=geany_study.Editor(folder,env,geany_study.build(tmp),'alpha\n')
                sock,path=ed.sock,ed.dir/'a/same.txt'
                bind=lambda:ed.ask('bind',ed.A)
                edit=lambda i:ed.ask('edit',ed.A,f'draft {i}\n')
                busy=lambda:(ed.ask('busy',int(BUSY*1000)),time.sleep(.1))
            d=Driver_(sock)
            def reset(i):
                edit(i)
                time.sleep(.01)
                return dict(g('editor' if part=='neovim' else 'geany',f'item-{i:04d}',verb='overwrite'),record=bind())
            seen=[path.read_bytes(),0]
            def effects():
                now=path.read_bytes()
                if now!=seen[0]:seen[0],seen[1]=now,seen[1]+1
                return seen[1]
            rows[part]=study(d,reset,effects,busy,repeats)
            ed.close()
            if x:x.__exit__(None,None,None)
    data=dict(cohort=cohort,part=part,busy_seconds=BUSY,platform=platform.platform(),python=platform.python_version(),sources=shards.sources('window.py'),rows=rows)
    with Path(out).open('x') as f:json.dump(data,f)
    for k,v in rows.items():print(k,{a:b for a,b in v['normal'].items() if a!='samples_ms'},v['busy'])
def children(pid):
    out=[]
    for line in Path(f'/proc/{pid}/task/{pid}/children').read_text().split():
        out+=[int(line),*children(int(line))]
    return out
if __name__=='__main__':main(*sys.argv[1:])
