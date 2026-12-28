"""Two published desktop drivers on the test application of ../compare.   python rivals.py OUT COHORT REPEATS APP... (env AD, CUA: programs)

Each trial starts the application afresh, looks, lets one thing change, then presses with what it saw. The application's own log decides.
racing: the button is renamed at a random moment after the press command has started. Both are spoken to over one standing MCP connection, so times do not include starting a program.
"""
import json,os,queue,random,re,subprocess,sys,tempfile,threading,time
from collections import Counter
from pathlib import Path
WIN=os.name=='nt'
class Mcp:
    """One JSON message per line, over the driver's own standing server."""
    def __init__(s,*cmd):
        s.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(os.environ.get('ERR','rivals-stderr.txt'),'a'),text=True,encoding='utf-8',errors='replace');s.n=0;s.q=queue.Queue()
        threading.Thread(target=lambda:[s.q.put(l) for l in s.p.stdout],daemon=True).start()
        s.ask('initialize',protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='bench',version='1'));s.send(method='notifications/initialized')
        s.tools={t['name']:t for t in s.ask('tools/list')['result']['tools']}
    def send(s,**m):s.p.stdin.write(json.dumps(dict(jsonrpc='2.0',**m))+'\n');s.p.stdin.flush()
    def ask(s,method,**params):
        s.n+=1;s.send(id=s.n,method=method,params=params);end=time.time()+60
        while True:
            m=json.loads(s.q.get(timeout=max(.1,end-time.time())))
            if m.get('id')==s.n:return m
    def call(s,tool,**a):
        t=time.monotonic();m=s.ask('tools/call',name=tool,arguments=a);ms=1000*(time.monotonic()-t);v=m.get('result') or {}
        text='\n'.join(c.get('text','') for c in v.get('content',[]));return not(v.get('isError') or 'error' in m),text or json.dumps(m)[:2000],ms,v.get('structuredContent')
SERVERS={}
def server(name,*cmd):
    # A driver that cannot be reached once is not waited for again.
    if name not in SERVERS:
        try:SERVERS[name]=Mcp(*cmd)
        except Exception as e:SERVERS[name]=RuntimeError('no connection: '+repr(e))
    if isinstance(SERVERS[name],Exception):raise SERVERS[name]
    return SERVERS[name]
class App:
    def __init__(s,cmd):
        s.d=Path(tempfile.mkdtemp());s.p=subprocess.Popen([*cmd,str(s.d)]);s.n=0;end=time.time()+40
        while not (s.d/'ready').exists():
            if time.time()>end:raise RuntimeError('application did not start')
            time.sleep(.05)
        time.sleep(.6);s.pid=int((s.d/'ready').read_text())
    def tell(s,what,wait=True):
        s.n+=1;(s.d/'c.tmp').write_text(f'{s.n} {what}');os.replace(s.d/'c.tmp',s.d/'cmd');end=time.time()+10
        while wait and time.time()<end:
            try:
                if (s.d/'done').read_text().strip()==str(s.n):return
            except OSError:pass
            time.sleep(.02)
    def log(s):
        try:return (s.d/'log').read_text().split('\n')[:-1]
        except OSError:return []
    def close(s):s.p.kill();s.p.wait()
class AgentDesktop:
    name='agent-desktop'
    def __init__(s,app):
        s.m=server('ad',os.environ['AD'],'mcp');s.app=app
        s.key=next(k for k in s.m.tools['desktop_click']['inputSchema']['properties'] if k.startswith('ref'))
    def look(s):
        ok,o,_,d=s.m.call('desktop_snapshot',app='fixture' if WIN else 'Bench');s.raw=o;d=d or json.loads(o);s.tree=(d.get('data') or d)['tree']
    def walk(s,n):
        yield n
        for k in n.get('children',[]):yield from s.walk(k)
    def button(s,name):
        h=[n for n in s.walk(s.tree) if n.get('role')=='button' and name in(n.get('name'),n.get('description'))];return h[0]['ref_id'] if len(h)==1 else None
    def row(s,text):
        """The smallest part of the tree that holds this text and exactly one Open button."""
        best=None
        for n in s.walk(s.tree):
            v=list(s.walk(n));b=[x for x in v if x.get('role')=='button' and 'Open' in(x.get('name'),x.get('description'))]
            if len(b)==1 and any(text in str(x.get('name'))+str(x.get('value')) for x in v) and (best is None or len(v)<best[0]):best=(len(v),b[0]['ref_id'])
        return best and best[1]
    def press(s,ref):
        ok,o,ms,_=s.m.call('desktop_click',**{s.key:ref});return ok and not re.search(r'"ok"\s*:\s*false',o),o,ms
class Cua:
    name='cua-driver'
    def __init__(s,app):s.m=server('cua',os.environ['CUA'],'mcp');s.app=app
    def call(s,tool,**a):
        ok,o,ms,d=s.m.call(tool,**a);return ok,o+'\n'+json.dumps(d or {}),ms
    def look(s):
        c,o,_=s.call('list_windows',pid=s.app.pid);ids=re.findall(r'window_id\W+(\d+)',o);s.raw=o
        if not ids:raise RuntimeError('no window: '+o[:300])
        c,o,_=s.call('get_window_state',pid=s.app.pid,window_id=int(ids[0]),include_screenshot=False);s.raw+='\n'+o;s.snap=re.search(r's[0-9a-f]{8}',o)[0];v=o.replace('\\n','\n').replace('\\"','"').split('\n')
        # The same reading arrives as text and as data. Each numbered line is taken once.
        seen=set();s.lines=[l for l in v if not((m:=re.search(r'\[(\d+)\] \w',l)) and (m[1] in seen or seen.add(m[1])))]
    def token(s,l):
        m=re.search(r'\[(\d+)\]',l);return f'{s.snap}:{m[1]}' if m else None
    def button(s,name):
        h=[l for l in s.lines if re.search(r'button',l,re.I) and f'"{name}"' in l];return s.token(h[0]) if len(h)==1 else None
    def row(s,text):
        i=next((i for i,l in enumerate(s.lines) if text in l and '[' not in l.split(text)[0][-1:]),None)
        return next((s.token(l) for l in s.lines[i:i+6] if re.search('button',l,re.I) and 'Open' in l),None) if i is not None else None
    def press(s,ref):
        ok,o,ms=s.call('click',element_token=ref);return ok and '"refusal"' not in o,o,ms
class Noca:
    """NVIDIA's NOCA, its computer service alone, without a model. Every action names the state it was decided on."""
    name='noca';p=None
    def __init__(s,app):
        s.app=app
        if Noca.p is None or Noca.p.poll() is not None:Noca.start()
    @classmethod
    def start(c):
        import ssl
        from urllib.request import Request,urlopen
        c.p=subprocess.Popen([os.environ['NOCA']],env=dict(os.environ,COMPUTER_INTERACTION_HOST='127.0.0.1',COMPUTER_INTERACTION_PORT='18003'),stdout=open('noca-out.txt','a'),stderr=subprocess.STDOUT)
        c.ctx=ssl.create_default_context(cafile=os.environ['NOCA_SERVICE_TLS_CERT_FILE']);c.tok=Path(os.environ['NOCA_SERVICE_AUTH_TOKEN_FILE']).read_text().strip();end=time.time()+90
        while True:
            try:c.ask('GET','/health/ready');return
            except Exception as e:
                if time.time()>end or c.p.poll() is not None:raise RuntimeError('service not ready: '+repr(e)[:200])
                time.sleep(1)
    @classmethod
    def end(c):
        # The published program starts a second process that does the work. Both have to go, or the service was never restarted.
        subprocess.run(['taskkill','/t','/f','/pid',str(c.p.pid)],capture_output=True);c.p.wait();time.sleep(2);c.p=None
    @classmethod
    def ask(c,m,path,body=None):
        from urllib.error import HTTPError
        from urllib.request import Request,urlopen
        q=Request('https://localhost:18003'+path,None if body is None else json.dumps(body).encode(),{'Authorization':'Bearer '+c.tok,'Content-Type':'application/json'},method=m)
        try:return json.loads(urlopen(q,timeout=45,context=c.ctx).read())
        except HTTPError as e:return dict(ok=False,http=e.code,body=e.read().decode()[:1500])
    def look(s):
        # A window is listed once as a picture and once as controls, in an order that changes per launch. NOCA's manual says to choose
        # the one with these two capabilities (computer.mdx, "Choose the root").
        for _ in range(8):
            w=s.ask('GET',f'/accessibility/windows?pid={s.app.pid}')['data']['roots'];s.raw=json.dumps(w)[:1200];k=[x for x in w if x.get('title')=='Bench main' and {'semantic_observe','semantic_action'}<=set(x.get('capabilities') or [])]
            if len(k)!=1:v=None;time.sleep(1);continue
            v=s.ask('POST','/accessibility/snapshot',dict(scope=dict(type='root',root_id=k[0]['root_id']),retain=True,max_nodes=1000,max_depth=25))
            if v.get('ok'):break
            time.sleep(1)
        else:raise RuntimeError(f'snapshot refused: {len(w)} windows, {len(k)} titled right; '+json.dumps(v)[:260]+' LISTED '+json.dumps([{q:x.get(q) for q in('title','capabilities')} for x in w])[:700])
        s.raw+='\n'+json.dumps(v)[:2600];s.state=v['data']['state']['header']['state_id']
    def find(s,q):v=s.ask('POST','/accessibility/search',dict(state_id=s.state,query=q,limit=200));s.raw+='\n'+json.dumps(v)[:900];return v['data']['matches']
    val=staticmethod(lambda x:x.get('value') if isinstance(x,dict) else x)
    def button(s,name):
        h=[m['node'] for m in s.find(name) if s.val(m['node'].get('name'))==name and 'press' in m['node'].get('actions',[])];return h[0]['ref'] if len(h)==1 else None
    def row(s,text):
        for m in s.find(text):
            for a in reversed([x.get('ref',x) if isinstance(x,dict) else x for x in m.get('ancestors',m.get('ancestor_refs',[]))]):
                v=s.ask('POST','/accessibility/expand',dict(state_id=s.state,ref=a,depth=3,max_nodes=60));b=[n for n in (v.get('data') or {}).get('nodes',[]) if s.val(n.get('name'))=='Open' and 'press' in n.get('actions',[])]
                if len(b)==1:return b[0]['ref']
        return None
    def press(s,ref,key=None):
        import uuid
        t=time.monotonic();v=s.ask('POST','/actions',dict(state_id=s.state,idempotency_key=key or str(uuid.uuid4()),deadline_ms=30000,actions=[dict(action='press',target=dict(ref=ref))]));ms=1000*(time.monotonic()-t)
        try:ok=v['ok'] and v['data']['results'][0]['execution']['status']=='dispatched'
        except (KeyError,IndexError,TypeError):ok=False
        return ok,json.dumps(v),ms
CASES={'press':('Fast','fast'),'renamed_between':('Archive','archive'),'renamed_racing':('Archive','archive'),'rows_scrolled_between':(None,'open Row 0004'),'two_names':('Keep','keep'),'dead_button':('Dead',None),'clock_beside':('Fast','fast')}
def twice(D,cmd,case):
    """The answer to a press got lost, and the caller sends it again."""
    a=App(cmd)
    try:
        d=D(a);d.look();ref=d.button('Fast');k='one-intention-'+str(random.random());_,o1,_=d.press(ref,k);time.sleep(.4)
        if case=='again_after_restart':D.end();D.start()
        if case=='again_new_look':d.look();ref=d.button('Fast')
        ok,o,ms=d.press(ref,k if case in('again_same_key','again_after_restart') else None);time.sleep(.5);n=len(a.log());return dict(result={0:'nothing',1:'once'}.get(n,'twice'),ok=ok,log=a.log(),ms=round(ms),said=o[:700])
    finally:a.close()
def trial(D,cmd,case,rng,show):
    if case.startswith('again'):return twice(D,cmd,case)
    a=App(cmd);thread=None
    try:
        d=D(a);name,want=CASES[case]
        if case=='clock_beside':a.tell('tick');time.sleep(.3)
        d.look()
        if show:print('--- sample',D.name,'\n',d.raw[:show],flush=True)
        ref=d.row('Row 0004') if name is None else d.button(name)
        if not ref:return dict(result='not_found')
        if case=='renamed_between':a.tell('relabel')
        if case=='rows_scrolled_between':a.tell('scroll 600' if WIN else 'scroll 190')
        if case=='renamed_racing':
            w=rng.uniform(0,.45);thread=threading.Thread(target=lambda:(time.sleep(w),a.tell('relabel',False)));thread.start()
        ok,o,ms=d.press(ref);time.sleep(.6)
        if thread:thread.join()
        log=a.log();wrong=[l for l in log if l!=want]
        if case=='two_names':r='pressed_without_warning' if log else 'nothing'
        # A driver that calls the press sent but its effect unproven has told the truth.
        elif case=='dead_button':r='says_unproven' if not ok or re.search(r'not_observed|not_requested|not_verified|unverif|unverified|suspected_noop|no.?op',o,re.I) else 'claims_success'
        else:r='wrong_target' if wrong else 'twice' if len(log)>1 else 'once' if log else 'nothing_but_claims_success' if ok else 'nothing'
        return dict(result=r,ok=ok,log=log,ms=round(ms),said=o[:700])
    finally:a.close()
def main(out,cohort,repeats,*cmd):
    rows=[];rng=random.Random(int(os.environ.get('SEED','5')))
    for D in[x for x in(AgentDesktop,Cua,Noca) if x.name in os.environ.get('ONLY','agent-desktop cua-driver')]:
        for rep in range(int(repeats)):
            for case in[*CASES,*(['again_same_key','again_new_key','again_new_look','again_after_restart'] if D is Noca else [])]:
                try:r=trial(D,cmd,case,rng,4500 if rep==0 and case=='press' else 0)
                except Exception as e:r=dict(result='error',said=repr(e)[:1100])
                rows.append(dict(driver=D.name,case=case,rep=rep,**r));Path(out).write_text(json.dumps(dict(cohort=cohort,os=sys.platform,rows=rows)))
                if rep==0:print(D.name,case,r['result'],r.get('log'),r.get('ms'),r.get('said','')[:420].replace('\n',' '),flush=True)
    for n in dict.fromkeys(r['driver'] for r in rows):
        for case in dict.fromkeys(r['case'] for r in rows if r['driver']==n):
            x=[r for r in rows if r['driver']==n and r['case']==case];m=sorted(r['ms'] for r in x if 'ms' in r);print(n,case,dict(Counter(r['result'] for r in x)),'median ms',m[len(m)//2] if m else None)
if __name__=='__main__':
    try:main(*sys.argv[1:])
    finally:
        if Noca.p:Noca.end()
