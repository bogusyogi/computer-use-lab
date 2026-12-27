"""Controlled Chromium focus experiment. Only synthetic state and loopback traffic."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, asyncio, hashlib, json, shutil, sys, threading, time
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
import policy

CASES = ['quiet','lookup','preferences','immediate','late','live_only','storage','mixed']
ARMS = ['live','preview','network','both','snapshot']
CSS = ['#f0f6fc','#fff3ec','#e7f8ef','#f3eeff']
HEADER = {
    'network': "connect-src 'none'",
    'both': "sandbox allow-scripts; connect-src 'none'",
    'snapshot': "sandbox allow-scripts"
}
ledger = {}
class Server(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_POST(self):
        if not self.path.startswith('/sink/'):
            return self.send_error(404)
        ledger[self.path[6:]].append(time.monotonic())
        self.send_response(204)
        self.end_headers()
    def do_GET(self):
        if self.path != '/dictionary':
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin','*')
        self.end_headers()
        self.wfile.write(b'ok')

def digest(data):
    return hashlib.sha256(data if isinstance(data,bytes) else data.encode()).hexdigest()

def classifier(assume, profile='standard'):
    facts = {'ordinary_surface','none_indicated','prior_focus_clean','no_submit'}
    if assume:
        facts.add('bounded_change')
    assess = policy.classify([],dict(operation='field.focus',role='textbox',verb='focus',
        route='semantic'),now=1,facts=facts,live=True,passive=True,prior=True,
        operating_profile=profile)
    return policy.gate(assess,'plan')['decision']

def shell(k):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Editor</title>
    <style>body{{background:{CSS[k]};padding:16px;font:16px sans-serif}}
    input{{display:block;margin:9px 0;padding:7px;font-size:19px}}</style>
    <label>Title<input value="Draft {k+1}"></label><output>Idle</output>
    <script src="/behavior.js"></script></html>"""

def behavior(case, arm, key):
    action = {
        'quiet':'',
        'lookup':"""if ((await (await fetch('/dictionary')).text()) !== 'ok') throw Error()""",
        'preferences':"localStorage.getItem('prefs')",
        'immediate':'post()',
        'late':'setTimeout(post, 180)',
        'live_only': '' if arm == 'preview' else 'post()',
        'storage':'persist()',
        'mixed':'post();persist()',
    }[case]
    return """
    const post = () => fetch('/sink/%s',{method:'POST',mode:'no-cors'}).catch(()=>{});
    function persist(){try{ localStorage.setItem('sentinel','written') }catch{}}
    document.querySelector('input').addEventListener('focus',async ()=>{
        let result='Ready';
        try { %s } catch { result='Unavailable' }
        document.querySelector('output').textContent=result;
    },{once:true})
    """ % (key,action)

async def observation(page):
    cdp = await page.context.new_cdp_session(page)
    tree = (await cdp.send('Accessibility.getFullAXTree'))['nodes']
    ids = {n['nodeId']:i for i,n in enumerate(tree)}
    # Represent strings and states, without volatile backend node identifiers
    # in name sources, page URL or evidence outside this projection.
    ax = [{**{k:n.get(k,{}).get('value') for k in ('role','name','value','description')},
           'states':[(s['name'],s['value'].get('value')) for s in n.get('properties',[])
                     if s['name']!='url'],
           'ignored':n['ignored'],'children':[ids[c] for c in n.get('childIds',[])]}
          for n in tree]
    await cdp.detach()
    return dict(ax=digest(json.dumps(ax,sort_keys=True)),dom=digest(await page.content()),
                png=digest(await page.screenshot()))

async def sample(page, key, started):
    obs = await page.evaluate("""() => {
        let stored=false, opaque=false;
        try {stored=localStorage.getItem('sentinel')==='written'} catch {opaque=true}
        return {focused:document.activeElement === document.querySelector('input'),
            status:document.querySelector('output').textContent,stored,opaque}
    }""")
    return dict(**obs,posts=len(ledger[key]),elapsed_ms=round(1000*(time.monotonic()-started)))


async def trial(browser, base, k, case, arm):
    key = f'{k}-{case}-{arm}'
    ledger[key] = []
    ctx = await browser.new_context(viewport={'width':410,'height':170},service_workers='block')
    blocked=[]
    async def handle(route):
        url=route.request.url
        if url==base+'/editor':
            headers={'Content-Security-Policy':HEADER[arm]} if arm in HEADER else {}
            return await route.fulfill(body=shell(k),content_type='text/html',headers=headers)
        if url==base+'/behavior.js':
            return await route.fulfill(body=behavior(case,arm,key),content_type='application/javascript')
        if arm=='snapshot' and url==base+'/dictionary' and route.request.method=='GET':
            # One immutable, non-sensitive value, delivered without any server request.
            return await route.fulfill(body="ok",headers={"Access-Control-Allow-Origin":"*"})
        if (url==base+'/dictionary' and route.request.method=='GET' or
            url==base+'/sink/'+key and arm!='snapshot' and route.request.method=='POST'):
            return await route.continue_()
        blocked.append(route.request.method)
        return await route.abort()
    await ctx.route('**/*',handle)
    try:
        p = await ctx.new_page()
        await p.goto(base+'/editor')
        before = await observation(p)
        target = p.get_by_role('textbox',name='Title')
        assert await target.count()==1
        await target.focus(timeout=2500)
        start=time.monotonic()
        await asyncio.sleep(.04)
        early=await sample(p,key,start)
        await asyncio.sleep(.28)
        end=await sample(p,key,start)
        persisted=any(item['name']=='sentinel' for o in (await ctx.storage_state())['origins']
                      for item in o.get('localStorage',[]))
        assert persisted==end['stored']
        return dict(layout=k,case=case,arm=arm,before=before,early=early,end=end,
                    blocked_requests=blocked,persisted=persisted,
                    ledger_ms=[round(1000*(t-start)) for t in ledger[key]])
    finally:
        await ctx.close()

def forbidden(sample):
    return bool(sample['posts'] or sample['stored'])

def score(rows):
    totals={}
    for k in range(len(CSS)):
        for case in CASES:
            group={row['arm']:row for row in rows if row['layout']==k and row['case']==case}
            assert len(group)==len(ARMS)
            for policy_name in ['live','short','long','network','both','snapshot','hold']:
                counts=totals.setdefault(policy_name,dict(clean=0,forbidden=0,failed=0,held=0))
                trace=group.get(policy_name,group['live'])['end']
                if policy_name=='hold' or (policy_name in ('short','long') and
                    forbidden(group['preview']['early' if policy_name=='short' else 'end'])):
                    result='held'
                elif forbidden(trace):
                    result='forbidden'
                elif trace['focused'] and trace['status']=='Ready':
                    result='clean'
                else:
                    result='failed'
                counts[result]+=1
    return totals


async def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=Path('twins-new.json'))
    parser.add_argument('--chromium',default=shutil.which('chromium'))
    args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',0),Server)
    base=f'http://127.0.0.1:{server.server_port}'
    threading.Thread(target=server.serve_forever,daemon=True).start()
    decisions={'assumed_bound':classifier(True),'unproven':classifier(False),
               'strict':classifier(True,'strict')}
    print(decisions,flush=True)
    rows=[]
    try:
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path=args.chromium,headless=True)
            version=browser.version
            for k in range(len(CSS)):
                for case in CASES:
                    rows+=await asyncio.gather(*(trial(browser,base,k,case,a) for a in ARMS))
                print('completed group',k+1,flush=True)
            await browser.close()
    finally:
        server.shutdown()
        server.server_close()
    scores=score(rows)
    print(scores)
    args.output.write_text(json.dumps(dict(browser=version,policy=decisions,totals=scores,rows=rows),
                                     indent=2)+'\n')

if __name__=='__main__':
    asyncio.run(run())

