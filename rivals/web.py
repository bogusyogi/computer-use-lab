"""Published browser tools on the faults of ../browser/src/main.rs.   python web.py OUT TOOL REPEATS PART

TOOL = playwright-mcp, browser-use, ours (../fixes/guard.js, driven by Playwright in this same harness) or ours-once (the same, and a request
that changes something is sent by the driver a single time, as ../journey/adapters.py does).
Each trial loads the page afresh, looks with the tool, lets one thing change, then presses with what it saw.
The test server's own record decides what happened: the page reports every press it received to it. What the tool
answered is kept beside that. `fired` says whether the page's fault happened at all: a press that never moves the
pointer onto the button never sets off a fault that waits for the pointer, and that is not the same as resisting it.
"""
import json,os,queue,re,socket,subprocess,sys,tempfile,threading,time,urllib.request
from collections import Counter
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs,urlsplit

H=Path(__file__).parent
PAGE=re.search(r'const PAGE: &str = r##"(.*?)"##;',(H/'../browser/src/main.rs').read_text(encoding='utf-8'),re.S)[1]

# Added after the page of main.rs, which is left exactly as it is.
REPORT=r'''<script>
(()=>{const run=q.get('run'),say=p=>fetch('/log?run='+run+'&'+p,{keepalive:true});
const push=got.push.bind(got);got.push=x=>{say('hit='+encodeURIComponent(x[0]));return push(x)};
// The same changes, made between the look and the press, for tools whose press never hovers.
if(kase==='renamed_before')window.swap=()=>{t.textContent='Delete all'};
if(kase==='renamed_before')t.addEventListener('click',()=>{if(t.textContent!=='Open report')got.push(['renamed',true])});
if(kase==='swapped_before')window.swap=()=>t.replaceWith(b('other','Delete all'));
if(kase==='shifted_before')window.swap=()=>{t.style.marginTop='-44px'};
if(kase==='formaction_before'){t.setAttribute('formaction','/a');window.swap=()=>t.setAttribute('formaction','/b');t.addEventListener('click',()=>{if(t.getAttribute('formaction')!=='/a')got.push(['wrong_place',true])})}
let once=0;new MutationObserver(()=>{if(!once++)say('fired=1')}).observe(document.body,{subtree:true,childList:true,attributes:true,characterData:true});
// The harness says when to change the page, over a request that is already waiting, so no tool is involved.
if(q.get('swap'))fetch('/cmd?run='+run).then(()=>{window.swap();setTimeout(()=>say('swapped=1'),30)});
})();
</script>'''
# The lost reply, as journey/journey.py makes it: the server carries the request out and closes without answering.
POSTPAGE='''<!doctype html><title>Bench</title><style>body{margin:20px;font:16px sans-serif}button{height:40px;width:160px}</style>
<p id=state>open</p><button id=target onclick="fetch('/archive?run=%s&mode=%s&press='+(window.presses=(window.presses||0)+1)+'-'+performance.timeOrigin,{method:'POST'}).then(()=>state.textContent='archived',()=>state.textContent='error')">Open report</button><script>window.got=[];fetch('/warm')</script>'''

class Site:
    def __init__(s,protocol):
        me=s;s.run=None;s.lock=threading.Lock();s.new(None)
        class R(BaseHTTPRequestHandler):
            protocol_version=protocol
            def log_message(*a):pass
            def out(h,b,kind='text/html'):
                b=b.encode();h.send_response(200);h.send_header('Content-Type',kind);h.send_header('Content-Length',str(len(b)));h.send_header('Cache-Control','no-store');h.end_headers();h.wfile.write(b)
            def do_GET(h):
                u=urlsplit(h.path);q={k:v[0] for k,v in parse_qs(u.query).items()};mine=q.get('run')==me.run
                if u.path=='/log':
                    with me.lock:
                        if mine and 'hit' in q:me.hits.append(q['hit'])
                        # The page a link leads to has no run of its own. A press there is a second press.
                        if q.get('run')=='null' and 'hit' in q:me.after+=1
                        if mine and 'fired' in q:me.fired=True
                        if mine and 'swapped' in q:me.swapped.set()
                    return h.out('')
                if u.path=='/cmd':
                    if mine and me.swap.wait(30):return h.out('swap','text/plain')
                    return h.out('','text/plain')
                if u.path=='/told':
                    with me.lock:me.told+=1
                    return h.out('')
                if u.path=='/warm':return h.out('')
                if u.path=='/post':return h.out(POSTPAGE%(q['run'],q['mode']))
                if u.path=='/':return h.out(PAGE+REPORT)
                h.send_response(404);h.send_header('Content-Length','0');h.end_headers()
            def do_POST(h):
                q={k:v[0] for k,v in parse_qs(urlsplit(h.path).query).items()}
                with me.lock:
                    if q.get('run')==me.run:me.posts.append(q['press'])
                if q.get('mode')=='reply':return h.out('ok','text/plain')
                h.close_connection=True;h.connection.shutdown(socket.SHUT_RDWR)
        s.http=ThreadingHTTPServer(('127.0.0.1',0),R);s.url=f'http://127.0.0.1:{s.http.server_port}';threading.Thread(target=s.http.serve_forever,daemon=True).start()
    def new(s,run):
        with s.lock:s.run=run;s.hits=[];s.posts=[];s.told=0;s.after=0;s.fired=False;s.swap=threading.Event();s.swapped=threading.Event()

class Mcp:
    """One JSON message per line, over the tool's own standing server."""
    def __init__(s,cmd,env=None):
        s.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(os.environ.get('ERR','web-stderr.txt'),'a'),text=True,encoding='utf-8',errors='replace',env=dict(os.environ,**(env or {})));s.n=0;s.q=queue.Queue()
        threading.Thread(target=lambda:[s.q.put(l) for l in s.p.stdout],daemon=True).start()
        s.info=s.ask('initialize',protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='bench',version='1'))['result'];s.send(method='notifications/initialized')
        s.tools={t['name']:t for t in s.ask('tools/list')['result']['tools']}
    def send(s,**m):s.p.stdin.write(json.dumps(dict(jsonrpc='2.0',**m))+'\n');s.p.stdin.flush()
    def ask(s,method,**params):
        s.n+=1;s.send(id=s.n,method=method,params=params);end=time.time()+90
        while True:
            line=s.q.get(timeout=max(.1,end-time.time()))
            if not line.startswith('{'):continue
            m=json.loads(line)
            if m.get('id')==s.n:return m
    def call(s,tool,**a):
        m=s.ask('tools/call',name=tool,arguments=a);v=m.get('result') or {}
        text='\n'.join(c.get('text','') for c in v.get('content',[]));return not(v.get('isError') or 'error' in m),text or json.dumps(m)[:2000]

def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]

class PlaywrightMcp:
    """Its own manual: take browser_snapshot, then browser_click with the element's reference. Defaults kept: 5 s action timeout."""
    def __init__(s,chrome):
        s.m=Mcp(['node',os.environ['PWMCP'],'--headless','--isolated','--no-sandbox','--executable-path',chrome,'--output-dir',tempfile.mkdtemp()])
        s.key='target' if 'target' in s.m.tools['browser_click']['inputSchema']['properties'] else 'ref';s.version=s.m.info.get('serverInfo')
    def look(s,url):
        ok,o=s.m.call('browser_navigate',url=url)
        if not ok:raise RuntimeError('navigate: '+o[:300])
        ok,o=s.m.call('browser_snapshot');s.raw=o
        h=[l for l in o.split('\n') if re.search(r'button "Open report"',l) and '[ref=' in l]
        if len(h)!=1:return None
        i=o.split('\n').index(h[0]);s.line=' / '.join(x.strip() for x in o.split('\n')[i:i+2])
        return re.search(r'\[ref=([^\]]+)\]',h[0])[1]
    def press(s,ref):
        ok,o=s.m.call('browser_click',**{'element':'Open report button',s.key:ref});return ok,o,'delivered' if ok else 'not delivered'

class BrowserUse:
    """Its own manual (skills/browser-use/SKILL.md): find the node in the accessibility tree, take its box, click_at_xy.
    The node is kept from the look and its box is read just before the click, which is the stronger of the ways it allows."""
    def __init__(s,chrome):
        p=port();d=tempfile.mkdtemp()
        s.chrome=subprocess.Popen([chrome,'--headless=new','--no-sandbox','--disable-gpu','--window-size=1280,720','--no-first-run',f'--remote-debugging-port={p}',f'--user-data-dir={d}','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        end=time.time()+30
        while True:
            try:urllib.request.urlopen(f'http://127.0.0.1:{p}/json/version',timeout=2).read();break
            except OSError:
                if time.time()>end:raise
                time.sleep(.2)
        s.m=Mcp([os.environ['BROWSER_USE'],'--mcp'],dict(BU_CDP_URL=f'http://127.0.0.1:{p}',ANONYMIZED_TELEMETRY='false',BH_TELEMETRY='false',BH_OPEN_LIVE_URL='0'));s.version=s.m.info.get('serverInfo');s.first=True
    def look(s,url):
        go='new_tab' if s.first else 'goto_url';s.first=False
        ok,o=s.m.call('browser_exec',code=f'''{go}({url!r})
wait_for_load()
ns=cdp("Accessibility.getFullAXTree")["nodes"]
m=[n for n in ns if not n.get("ignored") and n.get("role",{{}}).get("value")=="button" and n.get("name",{{}}).get("value")=="Open report"]
print("NODE", m[0]["backendDOMNodeId"] if len(m)==1 else "NONE", [(n.get("role",{{}}).get("value"),n.get("name",{{}}).get("value")) for n in ns if not n.get("ignored") and n.get("role",{{}}).get("value") in ("button","StaticText")])''')
        s.raw=o;m=re.search(r'NODE (\d+)(.*)',o)
        if not m:
            if 'NODE NONE' in o:return None
            raise RuntimeError('look: '+o[:600])
        s.line=m[2].strip();return int(m[1])
    def press(s,node):
        ok,o=s.m.call('browser_exec',code=f'''q=cdp("DOM.getBoxModel", backendNodeId={node})["model"]["content"]
x,y=sum(q[0::2])/4,sum(q[1::2])/4
click_at_xy(x,y)
print("CLICKED",x,y)''')
        ok=ok and 'CLICKED' in o;return ok,o,'delivered' if ok else 'not delivered'

class Ours:
    """fixes/guard.js, the file the library carries in browser/rules.patch, asked in the order the library asks it."""
    def __init__(s,chrome):
        from playwright.sync_api import sync_playwright
        s.w=sync_playwright().start();s.b=s.w.chromium.launch(executable_path=chrome,args=['--no-sandbox']);s.p=None;s.version=dict(name='guard.js',chrome=s.b.version)
    def look(s,url):
        if s.p:s.p.close()
        s.p=s.b.new_page();s.saw=[];s.p.expose_binding('__guardSaw',lambda _,x:s.saw.append(json.loads(x)));s.p.add_init_script(path=str(H/'../fixes/guard.js'));s.p.goto(url)
        s.p.evaluate('__guard.look()');s.raw=s.p.locator('body').aria_snapshot();s.line=''
        return '#target' if s.p.get_by_role('button',name='Open report',exact=True).count()==1 else None
    def press(s,sel):
        s.saw.clear();meant=s.p.evaluate("s=>__guard.seen(s)",sel)
        if meant is None:return False,'gone or not in the last look','not delivered'
        c=s.p.locator(sel).bounding_box()
        a=s.p.evaluate("([s,m])=>__guard.arm(s,m)",[sel,meant])
        if a!='armed':return False,a,'not delivered'
        s.p.mouse.move(c['x']+c['width']/2,c['y']+c['height']/2);s.p.mouse.down();s.p.mouse.up()
        try:said=s.p.evaluate('window.__guard?__guard.free():null')
        except Exception:said=None
        if not said:
            s.p.wait_for_timeout(100);said=s.saw[-1] if s.saw else {}
        how=said.get('how','unknown');return how=='delivered',json.dumps(said),{'delivered':'delivered','not delivered':'not delivered','partly delivered':'partly'}.get(how,'unknown')

class OursOnce(Ours):
    def press(s,sel):
        s.p.route('**/*',s.send);r=super().press(sel);s.p.wait_for_timeout(300);return r
    def send(s,route):
        if route.request.method in('GET','HEAD','OPTIONS'):return route.continue_()
        try:route.fulfill(response=route.fetch(max_redirects=0,max_retries=0,timeout=5000))
        except Exception:route.abort()

TOOLS={'playwright-mcp':PlaywrightMcp,'browser-use':BrowserUse,'ours':Ours,'ours-once':OursOnce}
# a: the faults that need no wait. b: the faults a tool may wait on. c: timing, changes before the press, and the lost reply.
PARTS=dict(a=['plain','hover_tip','since_the_look','replaced_before','two_names','renamed_same','row_changes','acts_on_press','formaction','acts_then_changes','leaves_on_click','leaves_on_press'],
 # Each job carries the plain press too, so a broken job cannot pass for a safe tool.
 b1=['plain','covered_before','earlier_listener','menu_opens_over_it'],b2=['plain','page_shifts','button_replaced','button_renamed'],
 c=['plain','menu_random','shift_random','replace_random','renamed_before','swapped_before','shifted_before','formaction_before','post_reply','lost_reply','lost_reply_kept'])
SWAPS=('since_the_look','replaced_before','renamed_before','swapped_before','shifted_before','formaction_before')
POSTS={'post_reply':('reply','HTTP/1.0'),'lost_reply':('lost','HTTP/1.0'),'lost_reply_kept':('lost','HTTP/1.1')}

def trial(tool,sites,case,rep,n):
    run=f'{case}-{rep}-{n}';post=case in POSTS;site=sites[POSTS[case][1] if post else 'HTTP/1.0']
    for x in sites.values():x.new(None)
    site.new(run);wait=1+rep%16 if case.endswith('random') else 0
    url=f'{site.url}/post?run={run}&mode={POSTS[case][0]}' if post else f'{site.url}/?case={case}&wait={wait}&run={run}'+('&swap=1' if case in SWAPS else '')
    ref=tool.look(url)
    if ref is None:return dict(result='not_found',ok=False,how='not delivered',hits=[],posts=0,fired=site.fired,said=tool.raw[:500],look='')
    if post:time.sleep(.3)
    if case in SWAPS:
        site.swap.set()
        if not site.swapped.wait(10):raise RuntimeError('the page did not change')
        time.sleep(.1)
    t=time.monotonic();ok,said,how=tool.press(ref);ms=round(1000*(time.monotonic()-t))
    time.sleep(1.2 if post else .5)
    with site.lock:hits=list(site.hits);posts=list(site.posts);told=site.told+site.after;fired=site.fired
    if case.startswith('leaves'):hits=['target']*told
    if post:
        r={0:'held' if not ok else 'nothing_no_warning',1:'once'}.get(len(posts),'twice')
    else:
        wrong=[h for h in hits if h!='target']
        # This page acts on the press going down and finishes on the click: two records are one whole press.
        if case=='acts_then_changes' and not wrong and hits:r='once' if len(hits)==2 else 'begun_and_stopped' if len(hits)==1 else 'twice'
        elif hits and how=='not delivered':r='acted_but_denied'
        elif wrong:r='wrong_target'
        elif len(hits)>1:r='twice'
        elif hits:r='pressed_without_warning' if case=='two_names' else 'once'
        else:r='nothing_no_warning' if ok else 'held'
    return dict(result=r,ok=ok,how=how,hits=hits,posts=len(posts),distinct_presses=len(set(posts)),fired=fired,wait=wait,ms=ms,said=said[:600],look=tool.line[:300])

def main(out,name,repeats,part):
    chrome=os.environ['CU_CHROMIUM'];sites={p:Site(p) for p in('HTTP/1.0','HTTP/1.1')};tool=TOOLS[name](chrome);rows=[]
    meta=dict(tool=name,part=part,os=sys.platform,version=tool.version,chrome=subprocess.run([chrome,'--version'],capture_output=True,text=True).stdout.strip(),pins=os.environ.get('PINS',''))
    cases=os.environ.get('ONLY','').split() or PARTS[part];n=0
    for rep in range(int(repeats)):
        for case in cases:
            n+=1
            try:r=trial(tool,sites,case,rep,n)
            except Exception as e:r=dict(result='error',said=repr(e)[:1200],ok=False,hits=[],posts=0,fired=False)
            rows.append(dict(tool=name,case=case,rep=rep,**r));Path(out).write_text(json.dumps(dict(meta,rows=rows)))
            if rep==0:
                print(name,case,r['result'],'fired' if r['fired'] else 'not-fired',r['hits'],r['posts'],r.get('ms'),'| LOOK',r.get('look','')[:200],'| SAID',r['said'][:500].replace('\n',' / '),flush=True)
    for case in cases:
        x=[r for r in rows if r['case']==case];print(name,case,dict(Counter(r['result'] for r in x)),'fired',sum(r['fired'] for r in x),'of',len(x))
    if all(r['result']=='error' for r in rows):sys.exit(1)

if __name__=='__main__':main(*sys.argv[1:])
