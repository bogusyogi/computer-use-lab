"""Real clients, target changes inside the last gap, and a stop path independent of the controller."""
import subprocess as sp,json,sys,tempfile,threading,time,asyncio,os
from pathlib import Path
from copy import deepcopy
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from device import Device,OPEN,REQUESTS,FENCES,VALIDATORS
from link import rpc,service
from chart import Chart
import importlib.metadata
HERE=Path(__file__).resolve().parent

@contextmanager
def task(chart,fault=None,clip=False):
    chart.run(chart.reset,clip)
    with tempfile.TemporaryDirectory(prefix='cu-protocol-') as temp:
        path=Path(temp)/'device.sock'
        d=Device(chart,Path(temp)/'journal.sqlite',fault)
        try:
            with service(d,path):yield path
        finally:d.db.close()

def step(i,log):
    if not i:return deepcopy(OPEN)
    q=deepcopy(REQUESTS[i])
    q['session']=log[0][1]['session']
    if i==2:
        view=log[1][1]
        q.update({k:view[k] for k in FENCES})
        n,=[x for x in view['nodes'] if x['name']['value']=='Right' and 'select' in x['actions']]
        q['op']['ref']=n['ref']
        q['allowance_id']=log[0][1]['allowances'][0]['id']
    return q

def sequence(call):
    log=[]
    for i in range(6):
        req=step(i,log)
        rep=call(req)
        assert 'error' not in rep,rep
        log.append([req,rep])
    return log

def cli(path):
    with sp.Popen([sys.executable,'-B',str(HERE/'link.py'),'cli',str(path)],text=True,stdin=sp.PIPE,stdout=sp.PIPE) as p:
        def call(q):
            p.stdin.write(json.dumps(q)+'\n')
            p.stdin.flush()
            return json.loads(p.stdout.readline())
        try:return sequence(call)
        finally:p.stdin.close()

async def mcp(path,prev=None):
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    conf=StdioServerParameters(command=sys.executable,args=['-B',str(HERE/'link.py'),'mcp',str(path)])
    async with stdio_client(conf) as (rd,wr):
        async with ClientSession(rd,wr) as client:
            init=await client.initialize()
            assert init.protocolVersion=='2025-06-18'
            tools=await client.list_tools()
            assert [t.name for t in tools.tools]==['device']
            log=prev or []
            for i in (range(6) if not prev else [4,3,5]):
                q=step(i,log)
                msg=await client.call_tool('device',{'call':q})
                assert not msg.isError
                reply=json.loads(msg.content[0].text)
                if prev and i==4:
                    assert reply['receipt']['request_id']=='r81' and reply['allowances'][0]['consumed']==1
                log.append([q,reply])
            return log

def normalized(log):
    sid=log[0][1]['session']
    return json.loads(json.dumps(log).replace('"'+sid+'"','"session"'))

def javascript(path):
    return json.loads(sp.check_output(['node',str(HERE/'radio.mjs'),str(path)],text=True,input=json.dumps(OPEN)))
def bridge_loss(path):
    # First host is a CLI process. The test broker consumes and discards its complete response.
    with sp.Popen([sys.executable,'-B',str(HERE/'link.py'),'cli',str(path)],text=True,stdin=sp.PIPE,stdout=sp.PIPE) as p:
        before=[]
        for i in range(3):
            req=step(i,before)
            p.stdin.write(json.dumps(req)+'\n')
            p.stdin.flush()
            answer=json.loads(p.stdout.readline())
            if i<2:before.append([req,answer])
            else:assert answer['receipt']['effect']=='confirmed'
        p.stdin.close()
    return asyncio.run(mcp(path,before))

def hazard(chart,case):
    ready,release=threading.Event(),threading.Event()
    def hook(place):
        if case in ('doc','revision','swap','disabled') and place=='after_read':
            chart.run(chart.mutate,case)
        if (case=='stop_before' and place=='after_read') or (case=='stop_after' and place=='admitted'):
            ready.set()
            assert release.wait(8)
    with task(chart,hook) as path:
        log=[]
        def query(i,**kw):
            q=dict(step(i,log),**kw)
            r=rpc(path,q)
            log.append([q,r])
            return r
        query(0)
        query(1)
        result={}
        if case.startswith('stop_'):
            act=step(2,log)
            with ThreadPoolExecutor(1) as pool:
                fut=pool.submit(rpc,path,act)
                assert ready.wait(8)
                t=time.monotonic_ns()
                s=query(5)
                result.update(stop_us=(time.monotonic_ns()-t)//1000,stop_while_waiting=not fut.done())
                assert not fut.done()
                release.set()
                log.append([act,fut.result(timeout=8)])
                assert len(s['in_flight'])==(case=='stop_after')
        elif case=='compete':
            act=step(2,log)
            calls=[dict(act,request_id='c'+str(i)) for i in range(8)]
            with ThreadPoolExecutor(8) as pool:
                answers=list(pool.map(lambda q:rpc(path,q),calls))
            log.extend([q,r] for q,r in zip(calls,answers))
            assert sum('receipt' in r for r in answers)==1
        elif case=='frames':
            result['bad']=[rpc(path,raw) for raw in (b'{"x":1,"x":2}\n',b'{"v":3}',b'{}\n',b'{"n":NaN}\n')]
            assert all('error' in r for r in result['bad'])
            assert query(2,op={'kind':'select','ref':'foreign'})['error']=='binding_mismatch'
            assert query(2,request_id='retry')['error']=='observe_first'
        elif case=='budget':
            assert query(2,policy_rev='past')['error']=='binding_mismatch'
            assert query(0,request_id='again')['error']=='unsupported_profile'
        else:
            assert query(2)['error']=='receiver_refused'
        phase=query(4,original_request_id='r81') if case!='compete' else rpc(path,dict(step(4,log),original_request_id=next(q['request_id'] for q,r in log if 'receipt' in r)))
        if case=='compete':log.append([dict(step(4,log),original_request_id=phase['receipt']['request_id']),phase])
        again=query(2,request_id='repeat')
        assert 'error' in again
        if not case.startswith('stop_'):query(5)
        result['trace']=chart.run(chart.trace)
        expected=int(case in ('stop_after','compete'))
        assert len(result['trace']['commits'])==expected==phase['allowances'][0]['consumed']
        result['messages']=normalized(log)
        return result

def run(dest):
    chart=Chart()
    try:
        data=dict(browser=chart.browser.version,node=sp.check_output(['node','--version'],text=True).strip(),
                sdk=importlib.metadata.version('mcp'),clients={},challenges={})
        for k,f in [('python',lambda path:sequence(lambda q:rpc(path,q))),('cli',cli),
                    ('node',javascript),('mcp',lambda path:asyncio.run(mcp(path))),('transfer',bridge_loss)]:
            with task(chart) as path:
                log=f(path)
                data['clients'][k]=dict(messages=normalized(log),observer=chart.run(chart.trace))
                if k!='transfer':assert data['clients'][k]==data['clients']['python']
                print(k,'ok',flush=True)
        with task(chart,clip=True) as path:
            log=sequence(lambda q:rpc(path,q))
            assert log[3][1]['results'][0]['result']=='contradicted' and log[4][1]['goal']['open']==['R3']
            data['clipped']=normalized(log)
        for case in ('doc','revision','swap','disabled','compete','frames','budget','stop_before','stop_after'):
            data['challenges'][case]=hazard(chart,case)
            print(case,'ok',flush=True)
        with dest.open('x') as f:json.dump(data,f,indent=2)
    finally:chart.close()
if __name__=='__main__':run(Path(sys.argv[1]))
