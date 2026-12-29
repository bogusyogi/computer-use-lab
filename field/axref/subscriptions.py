"""Compare four CDP read patterns against an independent reread after the notification window."""
from collections import Counter,defaultdict
from pathlib import Path
from time import perf_counter_ns
import json
import sys
from updates import MODES,BODY,INSTALL,CHANGE,state

PATTERNS=('full','partial','ancestors','children')


def attach(s,pattern,snapshot):
    seen=set()
    calls=0
    def request(op,**params):
        nonlocal calls
        calls+=1
        r=s.send('Accessibility.'+op,params)
        nodes=r.get('nodes') or ([r['node']] if 'node' in r else [])
        seen.update(x['nodeId'] for x in nodes)
        return nodes
    if pattern=='children':
        initial=request('getRootAXNode')
        todo=list(initial)
        visited=set()
        while todo:
            n=todo.pop()
            if n['nodeId'] in visited or not n.get('childIds'):continue
            visited.add(n['nodeId'])
            if len(visited)>50:raise RuntimeError('unexpected fixture size')
            todo.extend(request('getChildAXNodes',id=n['nodeId']))
    elif pattern in ('partial','ancestors'):
        for ref in snapshot.values():
            request('getPartialAXTree' if pattern=='partial' else 'getAXNodeAndAncestors',
                    backendNodeId=ref[0])
    elif pattern!='full':
        raise ValueError(pattern)
    return calls,sum(x[3] in seen for x in snapshot.values())


def trial(ctx,pattern,mode,rep):
    p=ctx.new_page()
    s=ctx.new_cdp_session(p)
    info=dict(pattern=pattern,mode=mode,rep=rep)
    try:
        for op in ('DOM.enable','Accessibility.enable','CSS.enable'):s.send(op)
        p.set_content(BODY)
        p.evaluate(INSTALL)
        notes=[]
        s.on('Accessibility.nodesUpdated',lambda e:notes.append(
            [perf_counter_ns(),'ax',[[n['nodeId'],n.get('backendDOMNodeId')] for n in e['nodes']]]))
        s.on('CSS.styleSheetChanged',lambda e:notes.append([perf_counter_ns(),'css',[]]))
        before=state(s)
        info['before']=before
        t=perf_counter_ns()
        try:info['setup_calls'],info['target_count']=attach(s,pattern,before)
        except Exception as err:
            info['unsupported']=type(err).__name__
            return info
        info['setup_us']=(perf_counter_ns()-t)//1000
        p.wait_for_timeout(150)
        notes.clear()
        t=perf_counter_ns()
        p.evaluate(CHANGE,mode)
        for threshold in (350,1000):
            remaining=threshold-(perf_counter_ns()-t)/1e6
            if remaining>0:p.wait_for_timeout(remaining)
        info['window_ms']=round((perf_counter_ns()-t)/1e6,2)
        info['notifications']=[[round((start-t)/1e6,3),kind,data] for start,kind,data in notes
                               if 0<=start-t<=1000000000]
        info['dom']=p.evaluate('deltas')
        info['after']=state(s)
        return info
    finally:
        s.detach()
        p.close()


def run(out):
    from playwright.sync_api import sync_playwright
    out.mkdir()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            ctx=b.new_context(service_workers='block')
            ctx.set_offline(True)
            ctx.route('**/*',lambda r:r.abort())
            for rep in range(3):
                with (out/f'pass{rep}.jsonl').open('x') as f:
                    for i,mode in enumerate(MODES):
                        off=(rep+i)%len(PATTERNS)
                        for pattern in PATTERNS[off:]+PATTERNS[:off]:
                            row=trial(ctx,pattern,mode,rep)
                            row['chromium']=b.version
                            print(json.dumps(row,separators=(',',':'),sort_keys=True),file=f,flush=True)
                        print(rep,mode,'complete',flush=True)
        finally:b.close()


def analyze(out):
    rows=[json.loads(r) for p in sorted(out.glob('pass*.jsonl')) for r in p.read_text().splitlines()]
    assert sorted((r['pattern'],r['mode'],r['rep']) for r in rows)==sorted(
           (a,b,c) for a in PATTERNS for b in MODES for c in range(3))
    route=defaultdict(lambda:defaultdict(Counter))
    stats=defaultdict(Counter)
    details=defaultdict(Counter)
    signatures=defaultdict(set)
    for r in rows:
        p=r['pattern']
        stats[p]['runs']+=1
        if r.get('unsupported'):
            stats[p]['unsupported']+=1
            continue
        a,b=r['before'],r['after']
        changes={k for k in a if a[k][:3]!=b[k][:3]}
        signatures[r['mode']].add(tuple((k,b[k][1],b[k][2],a[k][0]==b[k][0]) for k in sorted(b)))
        stats[p].update(calls=r['setup_calls'],requested=r['target_count'],changed=bool(changes),
                        elapsed_us=r['setup_us'])
        for limit in (350,1000):
            events=[(kind,nodes) for t,kind,nodes in r['notifications'] if t<=limit]
            css=any(kind=='css' for kind,_ in events)
            direct=any(n[0]==state[k][3] or n[1]==state[k][0]
                       for kind,nodes in events if kind=='ax' for n in nodes for state in (a,b) for k in state)
            dom=bool(r['dom'])
            page=any(kind=='ax' for kind,_ in events)
            details[f"{p}/{limit}/{r['mode']}"].update(n=1,ax=direct,page=page,css=css,dom=dom,changed=bool(changes))
            for name,do in {'ax':direct,'page':page,'dom':dom,'dom_ax':dom or direct,'dom_css':dom or css,
                            'all_signals':dom or direct or css,'dropped':False,'verify':True}.items():
                route[f'{p}/{limit}'][name].update(n=1,refresh=do,stale=bool(changes) and not do,
                      missed_objects=len(changes) if not do else 0,unchanged_read=do and not changes)
    return dict(stats=stats,details=details,routes=route,signatures={k:len(v) for k,v in signatures.items()})


if __name__=='__main__':
    path=Path(sys.argv[1])
    if len(sys.argv)==3 and sys.argv[2]=='--check':
        print(json.dumps(analyze(path),indent=1,sort_keys=True))
    else:run(path)
