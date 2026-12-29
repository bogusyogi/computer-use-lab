"""Real lab service step on an owned offline Chromium context. Inputs are synthetic only."""
from contextlib import closing,nullcontext
import json
import sys
from pathlib import Path
import tempfile
from time import monotonic_ns

from browser import (OwnedTab,Pages,Queue,PageCorrection,decode,line,navigation,
                     read_queue,service,sync_playwright)
from matrix import HERE,PHRASES,lines,tasks,digest


def matrix(panel):
    if panel=='changes':
        flips={uid for uid,a,b,q,r in lines(HERE/'delta.jsonl') if a!=b or q!=r}
        return [t for t in tasks('finals') if t['uid'] in flips]
    if panel=='edge':
        rows=[]
        for phase in ('before-release','after-release'):
            for act in ('back','click'):
                for pick in (1,2):
                    rows.append(dict(uid=f'{phase}-{act}-{pick}',pick=pick,phase=phase,
                                     action=act,words='the other one',policy='edge',intent='other'))
        return rows
    return tasks(panel)


class ObservedTab(OwnedTab):
    """The two policies schedule Stop at claim or at the last local release call."""
    def __init__(self,page,hook):
        super().__init__(page)
        self.hook=hook

    def do(self,step,route=None,release=None):
        if release is None:return super().do(step,route)
        def watched():
            self.hook(step[0],'before-release')
            release()
            self.hook(step[0],'after-release')
        return super().do(step,route,watched)


def execute(q,env,t,panel,out,ps):
    def stop():
        out['stop_at']=len(out['visits'])
        answer=q.call(dict(call='halt',request='halt',final=False))
        assert answer['ok']
        out.update(cancelled=answer['stopped'],running=answer['running'])
    def expire():
        q.turn_time=lambda:monotonic_ns()+navigation.WINDOW_NS+1
    def observe(op,cut):
        if op==t.get('action') and phase==cut:stop()
        instant='claim' if t['policy']=='queue' else 'before-release'
        if cut==instant:
            if phase=='claim-'+op:stop()
            if phase=='deadline-click' and op=='click':expire()
    def next_step(tab):
        with closing(service.record(q.db)) as c:
            with service.Tx(c):
                work=navigation.take(c,q.runtime,service.stop_epoch(c),q.turn_time())
            if work is None:return None
            step=json.loads(work[0]['step'])[0]
            assert step in ('click','back')
            if work[1]:observe(step,'claim')
            state=service.execute_page_step(c,work,tab,q.runtime,lambda:q.turn_time())
            return step,state

    phase=t['phase']
    original=ObservedTab(env.open(),observe)
    first=t['pick']
    response=q.call(dict(call='do',request='first',steps=[['click',first]]))
    assert response['ok'] and next_step(original)==('click','done')
    out['first']=env.read(original.page)
    assert out['first']==[first,first]
    if panel in ('tabs','edge'):env.open(peer=True)
    ch=PageCorrection(q,response['selection'])
    turn=ch.onset()
    if not turn:raise ValueError('turn missing')
    start=monotonic_ns()
    words=t['words']
    if panel=='audio':
        pcm=decode.render(PHRASES[t['source']][1],t['voice'])
        assert decode.digest(pcm)==t['pcm']
        raw=decode.decoding(ps,pcm,True)
        words=' '.join(raw['text'].lower().split())
        out.update(archive_match=t['words']==words,decode_ns=raw['decode_ns'],init_ns=raw['ready_ns'])
    if phase=='owner-replaced':PageCorrection(q,response['selection'])
    if words=='zephyr stop':
        stop()
        reply={}
    elif not words:
        ch.abandon(turn)
        reply=dict(ask=True)
    else:reply=ch.final(turn,words)
    states,stops=read_queue(q)
    out.update(admitted=len(states)==3,asked=bool(reply.get('ask')),final=digest(words),
               onset_final_us=(monotonic_ns()-start)//1000)
    if phase=='before-back':stop()
    if phase=='during-back':env.during=stop
    if phase=='deadline-queued':expire()
    if phase=='history':original.page.goto(env.base+'3',wait_until='domcontentloaded')
    if phase=='closed':original.close()
    if phase=='sibling-active':env.other.bring_to_front()
    if phase=='redirected':env.redirect=3-first
    worker=ObservedTab(env.other,observe) if phase=='sibling-offered' else original
    for _ in range(3):
        result=next_step(worker)
        if not result:break
        if result==('back','done'):
            if phase=='reordered':original.page.evaluate("()=>{const m=document.querySelector('main');m.prepend(m.querySelectorAll('a')[1])}")
            if phase=='after-back':stop()
        if result[0]=='click' and phase=='after-click':stop()
    out['queue'],out['stops']=read_queue(q)
    out.update(last=env.read(original.page),peer=env.read(env.other),onset_end_us=(monotonic_ns()-start)//1000)
    with closing(service.record(q.db)) as c:
        out['released']=[b for (b,) in c.execute('select released is not null from correction_release order by id')]


def run(panel,out,chromium):
    items=matrix(panel)
    with (decode.offline_library() if panel=='audio' else nullcontext()) as ps,sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=chromium,headless=True,chromium_sandbox=True)
        with out.open('x') as f:
            for t in items:
                row={'id':t['uid'],'browser':b.version}
                try:
                    with tempfile.TemporaryDirectory(dir=HERE) as folder,b.new_context(service_workers='block') as c:
                        q=Queue(str(Path(folder)/'preview.sqlite'))
                        env=Pages(c,'https://palette.invalid/',row)
                        execute(q,env,t,panel,row,ps)
                except Exception as e:
                    print(t['uid'],type(e).__name__,flush=True)
                    row['error']=type(e).__name__
                print(line(row),file=f,flush=True)
        b.close()
    print(panel,len(items),'attempts')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('panel',choices=['tabs','edge','changes','audio'])
    p.add_argument('out',type=Path)
    p.add_argument('--chromium',default='/usr/bin/chromium')
    a=p.parse_args()
    run(a.panel,a.out,a.chromium)
