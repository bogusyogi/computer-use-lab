"""Time course for public views of an isolated synthetic row. No dispatch."""
from pathlib import Path
import json
import select
import subprocess
import sys
import time
from diagnostic import HERE,require_private,isolated
from provider import Twin,EDIT

SCENES={**{k:EDIT[k] for k in ('steady','name','row','disabled','reorder','remount','remove')},
        'both':"document.querySelector('#north').textContent='Details';document.querySelector('#north').id='west'",
        'aria':"document.querySelector('#north').setAttribute('aria-label','Details')"}
TIMES=(0,50,150,500,1500)


def web(t):
    c=t.connections[t.pos]
    dom=t.p.evaluate("""() => {
      const node=document.querySelector("button:not(#east)");
      return node?[node.id,node.textContent,node.getAttribute('aria-label'),!node.disabled]:null;
    }""")
    root=c.send('DOM.getDocument',{'depth':0})['root']['nodeId']
    item=c.send('DOM.querySelector',{'nodeId':root,'selector':'button:not(#east)'})['nodeId']
    if item==0:return dict(dom=dom,ax=None)
    backend=c.send('DOM.describeNode',dict(nodeId=item))['node']['backendNodeId']
    tree=c.send('Accessibility.getPartialAXTree',dict(backendNodeId=backend,fetchRelatives=False))['nodes']
    target=[r for r in tree if r.get('backendDOMNodeId')==backend and not r['ignored']]
    ax=None
    if len(target)==1:
        node=target[0]
        disabled=any(m['name']=='disabled' and m['value']['value'] for m in node.get('properties',[]))
        ax=[node['role']['value'],node['name']['value'],not disabled,backend]
    return dict(dom=dom,ax=ax)


def producer(pos):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,
                              args=['--force-renderer-accessibility'])
        twin=Twin(br,'standard',pos)
        try:
            for line in sys.stdin:
                kind,value=json.loads(line)
                if kind=='fresh':
                    x=twin.start()
                    assert x['shared']
                    x.update(version=br.version,**web(twin))
                elif kind=='edit':
                    twin.p.evaluate('() => {'+SCENES[value]+'}')
                    x=time.monotonic_ns()
                elif kind=='web':x=web(twin)
                elif kind=='done':return
                else:raise ValueError('unknown operation')
                print(json.dumps(x),flush=True)
        finally:
            twin.close()
            br.close()


def observer(python,pos,out):
    from system import Observer,has,ENABLED,SENSITIVE,GLib,Incomplete
    r=Observer()
    def current():
        f=r.read()
        if f.observed['selected']!=pos or f.observed['doc']!='left':raise Incomplete('tab selection')
        active=[]
        stack=r.children(f.doc)
        while stack:
            n=stack.pop()
            if r.role(n)=='button':
                x=r.data(n).get('id')
                if x!='east':active.append((n,[x,r.name(n),has(r.state(n),ENABLED,SENSITIVE)]))
            else:stack.extend(r.children(n))
        if not active:return None,None
        if len(active)>1:raise Incomplete('ambiguous row')
        return active[0]
    with subprocess.Popen([python,'-B',__file__,'producer',str(pos)],stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,text=True) as p:
        def ask(name,arg=None):
            p.stdin.write(json.dumps([name,arg])+'\n')
            p.stdin.flush()
            if name=='done':return
            if not select.select([p.stdout],[],[],18)[0]:raise TimeoutError('browser reader')
            return json.loads(p.stdout.readline())
        try:
            with out.open('x') as f:
                for case in SCENES:
                    first=ask('fresh')
                    deadline=time.monotonic()+4
                    while True:
                        try:
                            origin,seen=current()
                            if seen==['north','Preview',True]:break
                        except (Incomplete,GLib.Error):pass
                        if time.monotonic()>=deadline:raise ValueError('initial reading')
                        time.sleep(.03)
                    r.flush()
                    base=ask('edit',case)
                    def elapsed():return (time.monotonic_ns()-base)//1000
                    for nominal in TIMES:
                        gap=nominal*1000-elapsed()
                        if gap>0:time.sleep(gap/1000000)
                        data=dict(order=pos,case=case,ms=nominal,version=first['version'])
                        for route in ['system','web'][::1 if pos==0 else -1]:
                            start=elapsed()
                            if route=='system':
                                try:
                                    node,value=current()
                                    data.update(system=value,same_object=origin==node)
                                except (Incomplete,GLib.Error):
                                    data.update(system='unknown',same_object=None)
                            else:
                                data.update(ask('web'))
                                ax=data['ax']
                                if ax:
                                    data.update(same_backend=ax[3]==first['ax'][3])
                                    data['ax']=ax[:3]
                            data[route+'_us']=[start,elapsed()]
                        data.update(signals=len(r.flush()))
                        print(json.dumps(data,sort_keys=True,separators=(',',':')),file=f,flush=True)
            ask('done')
            if p.wait(timeout=8):raise RuntimeError('observer closed')
        finally:
            if p.poll() is None:p.terminate();p.wait()


def count(folder):
    from collections import Counter,defaultdict
    matched=defaultdict(Counter)
    phases=defaultdict(list)
    latencies=defaultdict(list)
    for pos in range(2):
        data=[json.loads(x) for x in (folder/f'watch{pos}.jsonl').read_text().splitlines()]
        for row,(case,ms) in zip(data,[(c,t) for c in SCENES for t in TIMES],strict=True):
            assert (row['case'],row['ms'],row['order'])==(case,ms,pos)
            hidden=case=='remove'
            key='west' if case in ('row','both') else 'north'
            text='Details' if case in ('name','both') else 'Preview'
            aria='Details' if case=='aria' else None
            enabled=case!='disabled'
            dom=row['dom']==(None if hidden else [key,text,aria,enabled])
            ax=row['ax']==(None if hidden else ['button',aria or text,enabled])
            sysok=row['system']==(None if hidden else [key,aria or text,enabled])
            if case=='remount':
                ax=ax and row.get('same_backend') is False
                sysok=sysok and row['same_object'] is False
            for k in (case,str(ms),'overall'):
                matched[k].update(n=1,dom=dom,browser_ax=ax,system=sysok,no_read=row['system']=='unknown')
            phases[case+str(pos)].append('+' if sysok else '-')
            for s in ('web','system'):
                t0,t1=row[s+'_us']
                assert t0>=0 and t1>=t0
                latencies[s+str(ms)].append(round(t1/1000,2))
    return dict(matched=matched,reading={k:''.join(v) for k,v in phases.items()},
                ended_ms={k:[min(v),max(v)] for k,v in latencies.items()})


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    if sys.argv[1]=='producer':
        require_private()
        producer(int(sys.argv[2]))
    elif sys.argv[1]=='observer':
        require_private()
        observer(sys.argv[2],int(sys.argv[3]),Path(sys.argv[4]))
    elif sys.argv[1]=='--check':
        print(json.dumps(count(Path(sys.argv[2])),sort_keys=True,indent=1))
    else:
        folder=Path(sys.argv[1]).resolve()
        if HERE.parents[1] not in folder.parents:raise ValueError('lab destination required')
        folder.mkdir()
        for pos in range(2):
            isolated(['/usr/bin/python3','-B',__file__,'observer',sys.executable,str(pos),
                      str(folder/f'watch{pos}.jsonl')],seconds=150)
