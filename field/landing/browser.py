"""Offline, sandboxed renderer on an owned page. No browser endpoint, profile or external site."""
from contextlib import closing,nullcontext
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import tempfile
from time import monotonic_ns

from playwright.sync_api import sync_playwright
from matrix import HERE,ROOT,INPUT,tasks,PHRASES,digest
sys.path[:0]=[str(ROOT/'journey'),str(INPUT)]
import navigation
from adapters import Tab
from listener import PageCorrection
from replay import Queue
import service
import decode


def line(row):
    return json.dumps(row,separators=(',',':'),sort_keys=True)


class OwnedTab(Tab):
    """The Playwright owner stays connected. Reacquire by the same target on history navigation."""
    def __init__(self,page):
        self.page=page
        self.id=self.name(page)

    def reattach_after_history(self):
        candidates=[p for p in self.page.context.pages if not p.is_closed() and self.name(p)==self.id]
        if len(candidates)!=1:raise RuntimeError('lost page')
        self.page=candidates[0]

    def close(self):
        self.page.close()


def page_number(url):
    name=url.rsplit('/',1)[-1]
    return int(name) if name in ('0','1','2','3') else -1


def window_key(p):
    c=p.context.new_cdp_session(p)
    try:return c.send('Browser.getWindowForTarget')['windowId']
    finally:c.detach()


class Pages:
    def __init__(self,context,base,result):
        self.context=context
        self.base=base
        self.out=result
        self.main=None
        self.other=None
        self.redirect=None
        self.during=None
        result.update(visits=[],peer_visits=[],documents=[],rejected=0)
        context.set_default_timeout(6500)
        context.set_offline(True)
        context.route('**/*',self.respond)

    def respond(self,route):
        req=route.request
        n=page_number(req.url)
        if n<0 or req.url!=self.base+str(n) or req.method!='GET' or req.resource_type!='document':
            self.out['rejected']+=1
            route.abort()
            return
        self.out['documents'].append(n)
        if self.redirect==n:
            route.fulfill(status=302,headers={'Location':self.base+'3'})
            return
        links='<a href="1">Azure</a> <a href="2">Gold</a>' if n==0 else ''
        body=(f'<!doctype html><title>Palette</title><meta http-equiv="Content-Security-Policy" '
              f'content="default-src \'none\'"><main data-swatch="{n}">{links}<p>Swatch {n}</p></main>')
        route.fulfill(content_type='text/html',body=body)

    def open(self,peer=False):
        p=self.context.new_page()
        visits=self.out['peer_visits' if peer else 'visits']
        def record(frame):
            if frame!=p.main_frame:return
            n=page_number(frame.url)
            visits.append(n)
            if not peer and n==0 and self.during:
                event=self.during
                self.during=None
                event()
        p.on('framenavigated',record)
        p.goto(self.base+('1' if peer else '0'),wait_until='domcontentloaded')
        if peer:
            self.other=p
            self.out.update(shared=window_key(self.main)==window_key(p),distinct=self.main!=p)
        else:self.main=p
        return p

    def read(self,p):
        if p is None or p.is_closed():return None
        url=page_number(p.url)
        try:
            label=p.evaluate("document.querySelector('main')?.dataset.swatch")
            return [url,int(label) if label is not None else None]
        except Exception:return [url,None]


def released(c,x,q,owner):
    # Scheduled host test. A separate check is still not an atomic remote release.
    row=c.execute('select owner,stop_epoch from voice_input where one=1').fetchone()
    try:
        navigation.selected(c,x['source'],q.runtime,row['stop_epoch'],q.turn_time())
    except ValueError:
        return False
    return (x['host']==q.runtime and row['owner']==owner and row['stop_epoch']==x['epoch']
            and navigation.recent(x,q.runtime,row['stop_epoch'],q.turn_time()))


def drain_one(q,tab,owner,policy,hook):
    with closing(service.record(q.db)) as c:
        with service.Tx(c):
            work=navigation.take(c,q.runtime,service.stop_epoch(c),q.turn_time())
        if not work:return None
        x,route=work
        step=json.loads(x['step'])
        if step[0] not in ('back','click'):raise ValueError('different task')
        hook(step[0])
        try:
            if route and policy=='release' and not released(c,x,q,owner):
                raise navigation.Hold('prior turn changed')
            if tab.page.is_closed():raise navigation.Hold('lost target')
            note=tab.do(step,route)
            state='done'
        except navigation.Hold as e:
            state,note='not done',str(e)
        except Exception as e:
            state,note='unknown',type(e).__name__
        with service.Tx(c):
            assert c.execute("update doing set state=?,note=? where id=? and state='running'",
                             (state,note,x['id'])).rowcount==1
        return step[0],state


def read_queue(q):
    with closing(service.record(q.db)) as c:
        return [r['state'] for r in c.execute('select state from doing order by id')],service.stop_epoch(c)


def deliver(q,env,task,out,ps,panel):
    policy,phase=task['policy'],task['phase']
    primary=OwnedTab(env.open())
    pick=task['pick']
    receipt=q.call(dict(call='do',request='first',steps=[['click',pick]]))
    assert receipt['ok'] and drain_one(q,primary,None,'queue',lambda _:None)==('click','done')
    out['first']=env.read(primary.page)
    assert out['first']==[pick,pick]
    if panel=='tabs':env.open(peer=True)
    listener=PageCorrection(q,receipt['selection'])
    turn=listener.onset()
    if not turn:raise ValueError('onset unavailable')
    start=monotonic_ns()
    words=task['words']
    if panel=='audio':
        pcm=decode.render(PHRASES[task['source']][1],task['voice'])
        assert decode.digest(pcm)==task['pcm']
        result=decode.decoding(ps,pcm,True)
        fresh=' '.join(result['text'].lower().split())
        out.update(archive_match=fresh==words,init_ns=result['ready_ns'],decode_ns=result['decode_ns'],
                   audio_samples=len(pcm)//2)
        words=fresh
    if phase=='owner-replaced':PageCorrection(q,receipt['selection'])

    def stop():
        out['stop_at']=len(out['visits'])
        res=q.call(dict(call='halt',request='pause',final=False))
        assert res['ok']
        out['cancelled']=res['stopped']

    def expire():
        q.turn_time=lambda:monotonic_ns()+navigation.WINDOW_NS+1

    if words=='zephyr stop':
        stop()
        response=dict(ok=True)
    elif not words:
        listener.abandon(turn)
        response=dict(ask=True)
    else:response=listener.final(turn,words)
    steps,stops=read_queue(q)
    out.update(final=digest(words),asked=bool(response.get('ask')),admitted=len(steps)==3,
               onset_final_us=(monotonic_ns()-start)//1000)
    if phase=='before-back':stop()
    if phase=='during-back':env.during=stop
    if phase=='deadline-queued':expire()
    if phase=='history':primary.page.goto(env.base+'3',wait_until='domcontentloaded')
    if phase=='closed':primary.close()
    if phase=='sibling-active':env.other.bring_to_front()
    if phase=='redirected':env.redirect=3-pick
    worker=OwnedTab(env.other) if phase=='sibling-offered' else primary

    def claimed(op):
        if phase=='claim-'+op:stop()
        if phase=='deadline-click' and op=='click':expire()

    for _ in range(3):
        step=drain_one(q,worker,listener.owner,policy,claimed)
        if not step:break
        if step[0]=='back' and step[1]=='done':
            if phase=='reordered':primary.page.evaluate("()=>{const m=document.querySelector('main');m.prepend(m.querySelectorAll('a')[1])}")
            if phase=='after-back':stop()
        if step[0]=='click' and phase=='after-click':stop()
    out['queue'],out['stops']=read_queue(q)
    out.update(last=env.read(primary.page),peer=env.read(env.other),onset_end_us=(monotonic_ns()-start)//1000)



def run():
    p=argparse.ArgumentParser()
    p.add_argument('panel',choices=['pilot','tabs','audio','finals'])
    p.add_argument('directory',type=Path)
    p.add_argument('--chromium',default='/usr/bin/chromium')
    a=p.parse_args()
    panel=a.panel
    dest=a.directory
    dest.mkdir()
    origin='https://practice.invalid/' if panel=='pilot' else 'https://palette.invalid/'
    with (decode.offline_library() if panel=='audio' else nullcontext()) as ps, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.chromium,headless=True,chromium_sandbox=True)
        records=tasks(panel)
        meta=dict(panel=panel,browser=browser.version,python=platform.python_version(),
                  playwright=importlib.metadata.version('playwright'),units=len(records))
        (dest/'meta.json').write_text(line(meta)+'\n')
        for i,task in enumerate(records):
            out=dict(id=task['uid'])
            try:
                with tempfile.TemporaryDirectory(dir=HERE) as folder, browser.new_context(service_workers='block') as c:
                    q=Queue(str(Path(folder)/'run.sqlite'))
                    env=Pages(c,origin,out)
                    deliver(q,env,task,out,ps,panel)
            except Exception as exc:
                out['error']=type(exc).__name__
                print(i,task['uid'],out['error'],flush=True)
            part=task['voice']+'-'+task['arm'] if panel=='finals' else panel
            with (dest/(part+'.jsonl')).open('a') as f:print(line(out),file=f)
            if (i+1)%50==0:print(i+1,'of',len(records),flush=True)
        browser.close()


if __name__=='__main__':run()
