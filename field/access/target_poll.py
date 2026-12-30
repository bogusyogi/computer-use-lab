"""Read active-tab metadata from an isolated browser, including short excursions."""
import asyncio,sys,time,json
from collections import Counter,defaultdict
from pathlib import Path
from diagnostic import isolated,require_private
from provider import PAGE

async def run(path,phase=False):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        ctx=await b.new_context(offline=True,service_workers='block')
        await ctx.route('**/*',lambda r:r.abort())
        tabs=[await ctx.new_page(),await ctx.new_page()]
        for t in tabs:await t.set_content(PAGE)
        assert len({(await (await ctx.new_cdp_session(t)).send('Browser.getWindowForTarget'))['windowId'] for t in tabs})==1
        c=await b.new_browser_cdp_session()
        opts={'filter':[{'type':'tab'}]}
        changes=[]
        c.on('Target.targetInfoChanged',lambda e:changes.append(e['targetInfo'].get('embedderData',{}).get('tabActive')))
        await c.send('Target.setDiscoverTargets',dict(discover=True,**opts))
        async def sample():
            rows=(await c.send('Target.getTargets',opts))['targetInfos']
            active=[r for r in rows if r['embedderData']['tabActive']]
            assert len(rows)==2 and len(active)==1
            return active[0]['targetId']
        with path.open('x') as out:
            for pos in range(2):
                a,other=tabs[::1 if pos==0 else -1]
                for rate in (10,100):
                    for n in range(8 if phase else 3):
                        for ms in ((-1,0,30) if phase else (-1,0,30,180)):
                            await a.bring_to_front()
                            original=await sample()
                            changes.clear()
                            start=time.monotonic_ns()
                            cpu=time.process_time_ns()
                            def stamp():return (time.monotonic_ns()-start)//1000
                            points=[]
                            async def poll():
                                while True:
                                    t=stamp()
                                    away=(await sample())!=original
                                    points.append([t,stamp(),away])
                                    await asyncio.sleep(rate/1000)
                            task=asyncio.create_task(poll())
                            while not points:await asyncio.sleep(.002)
                            await asyncio.sleep(rate*n/8000 if phase else (n+1)*.008)
                            before=stamp()
                            if ms>=0:await other.bring_to_front()
                            reached=stamp()
                            await asyncio.sleep(max(ms,0)/1000)
                            back=stamp()
                            if ms>=0:await a.bring_to_front()
                            after=stamp()
                            await asyncio.sleep(.115)
                            task.cancel()
                            try:await task
                            except asyncio.CancelledError:pass
                            final=(await sample())==original
                            print(json.dumps(dict(pos=pos,rate=rate,n=n,ms=ms,points=points,final=final,version=b.version,
                                events=changes,cuts=[before,reached,back,after],cpu=time.process_time_ns()-cpu),separators=(',',':')),file=out,flush=True)
        await b.close()
def score(path,phase=False):
    seen=set()
    stats=defaultdict(Counter)
    for line in path.read_text().splitlines():
        x=json.loads(line)
        key=tuple(x[k] for k in ('pos','rate','n','ms'))
        assert key not in seen and x['final']
        seen.add(key)
        stats[str(x['rate'])+'/'+str(x['ms'])].update(n=1,detected=any(r[2] for r in x['points']),
           signalled=bool(x['events']),samples=len(x['points']),cpu=x['cpu'])
    assert seen=={(p,r,n,m) for p in range(2) for r in (10,100) for n in range(8 if phase else 3) for m in ((-1,0,30) if phase else (-1,0,30,180))}
    print(json.dumps(stats,indent=1,sort_keys=True))
if __name__=='__main__':
    if not __debug__:raise ValueError()
    if sys.argv[1]=='child':require_private();asyncio.run(run(Path(sys.argv[2]),len(sys.argv)>3))
    elif sys.argv[1]=='--check':score(Path(sys.argv[2]),len(sys.argv)>3)
    else:isolated([sys.executable,'-B',__file__,'child',str(Path(sys.argv[1]).resolve()),*sys.argv[2:]],seconds=360)
