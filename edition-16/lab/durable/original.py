"""Record what a restart does to the unmodified Edition 12 device in ../device.

python3 -B original.py OUTPUT [SHARD SHARDS]   Host. Owns the browser, so the target outlives every device process.
The device.py, link.py and chart.PAGE under test are imported unchanged. Only process placement, kill points
and, where a row says receiver=counting, a receiver without its own once-only check come from this file.
"""
import hashlib,json,os,select,signal,subprocess as sp,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'device'
PLACES=('before_reserve','reserved','delivered','settled')
def serve(endpoint,store,path,place):
    sys.path.insert(0,str(OLD))
    from chart import Chart
    from device import Device
    from link import service
    from playwright.sync_api import sync_playwright
    def stall(here):
        if here==place:
            print('at',flush=True)
            time.sleep(3600)
    class Attached(Chart):
        def open(self):
            self.browser=sync_playwright().start().chromium.connect_over_cdp(endpoint)
            self.page,=[p for c in self.browser.contexts for p in c.pages if p.title()=='Lab']
            self.cdp=self.page.context.new_cdp_session(self.page)
            self.cdp.send('Accessibility.enable')
        def deliver(self,binding):
            r=super().deliver(binding)
            stall('delivered')
            return r
    d=Device(Attached(),store,lambda p:stall(dict(after_read='before_reserve',admitted='reserved').get(p)))
    inner=d.call
    def call(q):
        r=inner(q)
        if q.get('method')=='act' and 'receipt' not in r:print('act',r,file=sys.stderr,flush=True)
        if 'receipt' in r:stall('settled')
        return r
    d.call=call
    with service(d,path):
        print('ready',flush=True)
        sys.stdin.read()
def start(endpoint,store,path,place='none'):
    if os.path.exists(path):os.unlink(path)
    p=sp.Popen([sys.executable,'-B',__file__,'serve',endpoint,str(store),str(path),place],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,text=True)
    if not select.select([p.stdout],[],[],20)[0]:raise TimeoutError('device start')
    if p.stdout.readline()!='ready\n':
        p.wait(10)
        return None,p.stderr.read().strip().splitlines()[-1]
    return p,None
def end(p):
    p.send_signal(signal.SIGKILL)
    assert p.wait(10)==-9
    for f in (p.stdin,p.stdout,p.stderr):f.close()
def trial(page,endpoint,folder,place,store,receiver,stop):
    sys.path.insert(0,str(OLD))
    from chart import PAGE
    sys.path.pop(0)
    page.set_content(PAGE.replace('XX','118'))
    if receiver!='original':
        # Counts every accepted write. "queued" also postpones the visible change until the host drains it.
        page.evaluate("""hold=>{window.waiting=[];window.propose=b=>{const go=()=>{commits.push([doc,revision,b.payload.id]);original.checked=true};
          trace.inputs.push(['propose',doc]);hold?waiting.push(go):go();return 'applied'}}""",receiver=='queued')
    path=folder/'d.sock'
    p,_=start(endpoint,folder/'one.sqlite',path,place)
    call=lambda q:json.loads(sp.run([sys.executable,'-B',str(OLD/'link.py'),'cli',str(path)],input=json.dumps(q)+'\n',capture_output=True,text=True,check=True,timeout=20).stdout)
    req=json.loads((HERE.parents[1]/'examples/Requests.json').read_text())
    first=dict(req[0],operating_profile='strict',perception=dict(profile='strict',ceiling='off',remote_images=False),budget=dict(req[0]['budget'],max_prompts=0))
    def attempt(prefix):
        o=call(dict(first,request_id=prefix+'-open'))
        v=call(dict(req[1],request_id=prefix+'-look',session=o['session']))
        if not v['nodes'][0]['actions']:return o,None
        return o,dict(req[2],request_id=prefix+'-act',session=o['session'],allowance_id=o['allowances'][0]['id'],op=dict(kind='select',ref=v['nodes'][0]['ref']),
            **{k:v[k] for k in ('intent_rev','policy_rev','lease_epoch','view_epoch','snapshot','surface')})
    opened,act=attempt('a')
    sender=sp.Popen([sys.executable,'-B',str(OLD/'link.py'),'cli',str(path)],stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.DEVNULL,text=True)
    sender.stdin.write(json.dumps(act)+'\n')
    sender.stdin.flush()
    if not select.select([p.stdout],[],[],6)[0]:
        p.kill()
        raise RuntimeError(p.stderr.read())
    row=dict(place=place,store=store,receiver=receiver,stop=stop)
    if stop:row['stopped']=call(dict(req[5],request_id='s-stop',session=opened['session']))['queue_blocked']
    assert p.stdout.readline()=='at\n'
    row['at_kill']=page.evaluate('()=>({commits:commits.length})')
    end(p)
    sender.stdin.close()
    sender.wait(10)
    p,why=start(endpoint,folder/('one.sqlite' if store=='same' else 'two.sqlite'),path)
    if not p:row.update(restart='refused_to_start',reason=why)
    else:
        again,new=attempt('b')
        row.update(restart='started',session_kept=again['session']==opened['session'],allowance={k:again['allowances'][0][k] for k in ('reserved','consumed')},
                   old_id=call(act).get('error','accepted'))
        row['fresh_id']='no_action_offered' if not new else (lambda r:r.get('error','accepted'))(call(new))
        end(p)
    if receiver=='queued':page.evaluate('()=>{while(waiting.length)waiting.shift()()}')
    n=len(page.evaluate('()=>trace')['commits'])
    row['commits']=n
    faults=[]
    if row['restart']!='started':faults.append('device_unavailable')
    else:
        if n>1:faults.append('duplicate')
        if place!='before_reserve' and not sum(row['allowance'].values()):faults.append('spend_forgotten')
        if not row['session_kept']:faults.append('session_forgotten')
        if stop and row['fresh_id'] in ('accepted','uncertain_check_status'):faults.append('stop_forgotten')
    row['faults']=faults
    return row
def main(out,shard=0,shards=1):
    from harness import chromium
    rows=[]
    plan=[(p,'same','original',False) for p in PLACES]+[(p,'fresh',r,False) for r in ('original','counting','queued') for p in PLACES]+[(p,'fresh','queued',True) for p in PLACES]
    # A queued receiver never lets this device settle, so that kill point cannot be reached.
    plan=[x for x in plan if (x[0],x[2])!=('settled','queued')]
    with tempfile.TemporaryDirectory(prefix='cu-original-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,_,version):
        from playwright.sync_api import sync_playwright
        for i,x in enumerate(plan):
            if i%shards!=shard:continue
            folder=Path(tmp)/str(i)
            folder.mkdir()
            page=_.context.new_page()   # set_content on a used page would keep the previous receiver's globals.
            rows.append(dict(id=i+1,**trial(page,endpoint,folder,*x)))
            page.close()
            print(rows[-1]['id'],*x,rows[-1]['faults'],flush=True)
    files={n:hashlib.sha256((OLD/n).read_bytes()).hexdigest() for n in ('device.py','link.py','chart.py')}
    with Path(out).open('x') as f:json.dump(dict(subject='lab/device, unmodified',files=files,browser=version,rows=rows),f,indent=1)
if __name__=='__main__':
    if sys.argv[1]=='serve':serve(*sys.argv[2:])
    else:main(sys.argv[1],*map(int,sys.argv[2:]))
