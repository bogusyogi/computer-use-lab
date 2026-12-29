"""Read only inert, hash-verified documents. No expected value is opened here."""
from collections import defaultdict
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
from time import perf_counter_ns
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
STATIC=HERE/'static'
READ="""() => {
  const answers = [], read = root => {
    for (const e of root.querySelectorAll('*')) {
      if (e.shadowRoot) read(e.shadowRoot);
      const id=e.getAttribute('data-ax-case');
      if (!id) continue;
      const text=e.innerText ?? e.textContent ?? '';
      const ids=(e.getAttribute('aria-labelledby') || '').trim().split(/\\s+/);
      const named=ids.filter(Boolean).map(i=>root.getElementById(i)).filter(Boolean);
      const attribute=e.getAttribute('aria-label');
      const direct=named.map(n=>n.textContent).join(' ').trim() || attribute?.trim() ||
          [...(e.labels || [])].map(n=>n.textContent).join(' ').trim() ||
          e.getAttribute('alt')?.trim() || text.trim() || e.title || '';
      const visible=e.checkVisibility ? e.checkVisibility({visibilityProperty:true,opacityProperty:true}):null;
      answers.push([id,{tag:e.localName,text,attribute,direct,visible,role:e.getAttribute('role')}]);
    }
  };
  read(document);
  return answers;
}"""


def walk(doc):
    yield doc
    for nested in ('children','shadowRoots'):
        for child in doc.get(nested,[]):yield from walk(child)


def ax_value(node):
    return dict(ignored=node.get('ignored',False),role=node.get('role',{}).get('value'),
                name=node.get('name',{}).get('value'),
                name_sources=[s['type'] for s in node.get('name',{}).get('sources',[]) if not s.get('superseded')])


def inspect(context,markup):
    p=context.new_page()
    tab=context.new_cdp_session(p)
    tab.send('DOM.enable')
    tab.send('Accessibility.enable')
    try:
        p.set_content(markup,wait_until='load',timeout=6000)
        p.evaluate("() => document.fonts.ready.then(()=>true)")
        start=perf_counter_ns()
        dom=p.evaluate(READ)
        after_dom=perf_counter_ns()
        raw=tab.send('DOM.getDocument',{'depth':-1,'pierce':True})['root']
        addr={}
        for node in walk(raw):
            attrs=node.get('attributes',[])
            key=dict(zip(attrs[::2],attrs[1::2])).get('data-ax-case')
            if key:
                if key in addr:raise ValueError('nonunique DOM reference')
                addr[key]=node['backendNodeId']
        after_keys=perf_counter_ns()
        nodes=tab.send('Accessibility.getFullAXTree')['nodes']
        elapsed=perf_counter_ns()
        reverse=defaultdict(list)
        for n in nodes:
            if 'backendDOMNodeId' in n:reverse[n['backendDOMNodeId']].append(ax_value(n))
        if len(dict(dom))!=len(dom):raise ValueError('nonunique visible reference')
        results=[]
        for key,entry in sorted(dom):
            options=reverse.get(addr.get(key),[])
            results.append([key,entry,options])
        return dict(visible_nodes=sum(not x.get('ignored') for x in nodes),ax_nodes=len(nodes),
                    dom_cases=len(dom),addr_only=sorted(set(addr)-set(dict(dom))),
                    ns=dict(dom=after_dom-start,ids=after_keys-after_dom,ax=elapsed-after_keys)),results
    finally:
        tab.detach()
        p.close()


def main(out):
    out.mkdir()
    files=json.loads((STATIC/'inventory.json').read_text())
    meta={}
    attempts=[]
    def block(route):
        attempts.append(route.request.resource_type)
        route.abort()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            context=browser.new_context(service_workers='block',viewport={'width':1024,'height':800},locale='en-US')
            context.set_offline(True)
            context.route('**/*',block)
            for ix,src in enumerate(files):
                key=src['file']
                markup=json.loads((STATIC/(key+'.json')).read_text())
                if sha256(markup.encode()).hexdigest()!=src['derived_sha256']:raise ValueError(key)
                if re.search(r'<(?:script|iframe|object|embed)\b|data-(?:testname|expected)|\son[a-z]+\s*=',markup,re.I):
                    raise ValueError('inert fixture required')
                meta[key],readings=inspect(context,markup)
                with (out/f'part{ix//5}.jsonl').open('a') as f:
                    for row in readings:
                        print(json.dumps(row,separators=(',',':'),sort_keys=True,ensure_ascii=False),file=f)
                print(key,len(readings),flush=True)
            data=dict(chromium=browser.version,attempts=attempts,files=meta)
            (out/'session.json').write_text(json.dumps(data,indent=1,sort_keys=True)+'\n')
            context.close()
        finally:browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    main(parser.parse_args().output)
