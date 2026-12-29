"""Cache invalidation on synthetic names and node identity. No upstream executable code."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
ARMS=('reuse','dom','event','either','always','dropped')
MODES=('css','text','aria','bounce','replace','unrelated')
BODY="""<!doctype html><title>Chapters</title>
<style>.section::before {counter-set: cnt 5051; content: "" / counter(cnt);}</style>
<button data-ax-case="button" class="section">Map</button>
<h3 data-ax-case="heading" class="section">Contents</h3>
<a data-ax-case="link" class="section" href="#contents">Read</a>
<p id="aside">Chapter 3</p>"""
INSTALL="""() => {
   window.deltas=[];
   const observer=new MutationObserver(list=>{
     for(const m of list) {
       const node=m.target.nodeType===1 ? m.target : m.target.parentNode;
       deltas.push([m.type,node?.getAttribute('data-ax-case')??null,m.attributeName]);
     }
   });
   observer.observe(document.documentElement,{subtree:true,attributes:true,childList:true,characterData:true});
}"""
CHANGE="""mode => {
  const btn=document.querySelector('button'), title=document.querySelector('h3'), link=document.querySelector('a[data-ax-case]');
  switch(mode){
    case 'css': {
       const rule=[...document.styleSheets[0].cssRules].find(x=>x.selectorText.includes('::before'));
       rule.style.setProperty('counter-set','cnt 228');
       break;
    }
    case 'text': btn.textContent='Route'; break;
    case 'aria': btn.setAttribute('aria-label','Choose a map'); break;
    case 'bounce': title.setAttribute('aria-label','New heading'); title.removeAttribute('aria-label'); break;
    case 'replace': link.replaceWith(link.cloneNode(true)); break;
    case 'unrelated': document.querySelector('#aside').textContent='Chapter 4'; break;
    default: throw new Error('unknown update');
  }
  return document.documentElement.getBoundingClientRect().width;
}"""


def state(session):
    from observe import walk
    doc=session.send('DOM.getDocument',{'depth':-1,'pierce':True})['root']
    addresses={}
    for element in walk(doc):
        pairs=element.get('attributes',[])
        key=dict(zip(pairs[::2],pairs[1::2])).get('data-ax-case')
        if key:addresses[element['backendNodeId']]=key
    nodes=session.send('Accessibility.getFullAXTree')['nodes']
    ans={}
    for n in nodes:
        backend=n.get('backendDOMNodeId')
        if backend in addresses and not n['ignored']:
            key=addresses[backend]
            if key in ans:raise ValueError(key)
            ans[key]=[backend,n['name']['value'],n['role']['value'],n['nodeId']]
    if len(ans)!=3:raise ValueError('three observed dependencies required')
    return ans


def trial(ctx,markup,scenario,repeat):
    p=ctx.new_page()
    session=ctx.new_cdp_session(p)
    try:
        session.send('DOM.enable')
        session.send('Accessibility.enable')
        events=[]
        session.on('Accessibility.nodesUpdated',lambda e:events.append(
           [perf_counter_ns(),[[n['nodeId'],n.get('backendDOMNodeId')] for n in e['nodes']]]))
        p.set_content(markup,wait_until='load')
        p.evaluate(INSTALL)
        before=state(session)
        p.wait_for_timeout(150)
        events.clear()
        t0=perf_counter_ns()
        p.evaluate(CHANGE,scenario)
        left=350-(perf_counter_ns()-t0)/1e6
        if left>0:p.wait_for_timeout(left)
        wall=(perf_counter_ns()-t0)/1e6
        observed=[[round((t-t0)/1e6,3),v] for t,v in events if 0<=t-t0<=350000000]
        dom=p.evaluate('deltas')
        after=state(session)
        return dict(scenario=scenario,repeat=repeat,elapsed_ms=round(wall,2),before=before,after=after,
                    ax_events=observed,dom=dom)
    finally:
        session.detach()
        p.close()


def render(output):
    from playwright.sync_api import sync_playwright
    from hashlib import sha256
    data=json.loads((HERE/'static/s08.json').read_text())
    inventory=json.loads((HERE/'static/inventory.json').read_text())
    if sha256(data.encode()).hexdigest()!=inventory[8]['derived_sha256']:raise ValueError('changed source')
    with output.open('x') as f,sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            ctx=b.new_context(service_workers='block')
            ctx.set_offline(True)
            ctx.route('**/*',lambda r:r.abort())
            def emit(row):
                print(json.dumps(row|dict(chromium=b.version),separators=(',',':'),sort_keys=True),file=f,flush=True)
            emit(trial(ctx,data,'css',0))
            for rep in (1,2,3,4):
                for scenario in MODES:emit(trial(ctx,BODY,scenario,rep))
        finally:b.close()


def analyze(output):
    original,*rows=[json.loads(s) for s in output.read_text().splitlines()]
    assert original['repeat']==0
    assert sorted((r['scenario'],r['repeat']) for r in rows)==sorted((k,i) for k in MODES for i in (1,2,3,4))
    counts=defaultdict(Counter)
    curves=defaultdict(Counter)
    for r in rows:
        a,b=r['before'],r['after']
        assert set(a)==set(b)=={'button','heading','link'}
        changed={k for k in a if a[k][:3]!=b[k][:3]}
        names={k for k in a if a[k][1]!=b[k][1]}
        ids={k for k in a if a[k][0]!=b[k][0]}
        def target(n):
            return any(n[0]==state[k][3] or n[1]==state[k][0] for state in (a,b) for k in state)
        direct=any(target(node) for _,batch in r['ax_events'] for node in batch)
        dom=bool(r['dom'])
        counts[r['scenario']].update(n=1,changed=bool(changed),changed_bindings=len(changed),
            changed_names=len(names),changed_identity=len(ids),dom=dom,ax=direct,page_ax=bool(r['ax_events']))
        for arm,refresh in zip(ARMS,[False,dom,direct,dom or direct,True,False],strict=True):
            curves[arm].update(n=1,changed=bool(changed),refresh=refresh,unnecessary_final=refresh and not changed,
                unobserved=not refresh and bool(changed),bindings_missed=0 if refresh else len(changed))
    return dict(chromium=original['chromium'],
                derived_before=[a[1] for a in original['before'].values()],
                derived_after=[a[1] for a in original['after'].values()],counts=counts,routes=curves)


if __name__=='__main__':
    path=Path(sys.argv[1])
    if len(sys.argv)==3 and sys.argv[2]=='--check':
        print(json.dumps(analyze(path),sort_keys=True,indent=1))
    else:render(path)
