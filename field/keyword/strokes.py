"""Spot a phrase while issuing benign scratch input to an offline browser textarea."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys
import tempfile
from time import monotonic_ns

from playwright.sync_api import sync_playwright
from render import decode,HERE,ROOT,VOICES,RAW,lines,scan,LEAD,TAIL,STEP,THRESHOLD,TEXT
sys.path.insert(0,str(ROOT/'journey'))
from replay import Queue
from callers import Stream
import service

KEYS=('k01','n16','n17','n18')
TICK=960
SCRATCH='blue amber rose pine coral sky '*8


def trial(ps,browser,clip,voice,k,batch,ideal,scanner=scan):
    audio=bytes(LEAD*2)+clip+bytes(TAIL*2)
    end=LEAD+len(clip)//2
    samples=len(audio)//2
    total=samples//TICK
    assert total<=len(SCRATCH)
    record=dict(voice=voice,id=k,mode='ideal' if ideal else 'default',batch=batch,
                onset=LEAD,end=end,samples=samples,pcm=decode.digest(audio),ticks=total,
                browser=browser.version,issued=[],stopped=None,requested=0)
    with tempfile.TemporaryDirectory(dir=HERE) as folder,browser.new_context(service_workers='block') as c:
        q=Queue(str(Path(folder)/'typing.sqlite'))
        def event(call,**extra):
            if call!='halt':raise ValueError(call)
            record['requested']+=1
            return q.call(dict(call=call,request='keyword',**extra))
        stream=Stream(event,dict(document='scratch',site='palette'))
        c.set_offline(True)
        unexpected=[]
        def refuse(route):
            unexpected.append(1)
            route.abort()
        c.route('**/*',refuse)
        p=c.new_page()
        p.set_content("""<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'">
                       <textarea aria-label="Scratch"></textarea>""")
        field=p.get_by_role('textbox',name='Scratch')
        field.focus()
        p.evaluate("""()=>{window.sizes=[];document.querySelector('textarea').addEventListener(
                      'input', e=>sizes.push(e.target.value.length))}""")
        with closing(service.record(q.db)) as guard:
            first=service.stop_epoch(guard)
            def stop(at):
                if record['stopped'] is not None:return
                before=monotonic_ns()
                result=stream.event(dict(kind='kws',word='ZEPHYR_STOP'))
                assert result['ok'] and service.stop_epoch(guard)==first+1
                record.update(stopped=at,ack_us=(monotonic_ns()-before)//1000)
            def frame(at,recognized):
                if (at>=end if ideal else recognized is not None):stop(at)
                if at%TICK or (at//TICK-1)%batch:return
                if service.stop_epoch(guard)!=first:return
                index=at//TICK-1
                chunk=SCRATCH[index:min(index+batch,total)]
                if chunk:
                    p.keyboard.insert_text(chunk)
                    record['issued'].append([at,len(chunk)])
            if ideal:
                for i in range(0,samples,STEP):frame(min(i+STEP,samples),None)
            else:
                result=scanner(ps,audio,THRESHOLD,frame)
                record.update(first=result['first'],flush=result['flush'])
                if result['flush']:stop(samples)
            record['epochs']=service.stop_epoch(guard)-first
        record['events']=p.evaluate('sizes')
        final=field.input_value()
        record.update(typed=len(final),prefix=final==SCRATCH[:len(final)],rejected=len(unexpected))
    return record


def run(dest,chromium):
    with decode.offline_library() as ps,sync_playwright() as pw,dest.open('x') as f:
        b=pw.chromium.launch(executable_path=chromium,headless=True,chromium_sandbox=True)
        for v in VOICES:
            hashes={r['id']:r['pcm'] for r in lines(RAW/(v+'.jsonl'))}
            for k in KEYS:
                clip=decode.render(TEXT[k],v)
                assert decode.digest(clip)==hashes[k]
                for ideal in ([False,True] if k=='k01' else [False]):
                    for batch in (1,8):
                        try:r=trial(ps,b,clip,v,k,batch,ideal)
                        except Exception as e:
                            r=dict(voice=v,id=k,mode='ideal' if ideal else 'default',
                                   batch=batch,error=type(e).__name__)
                        print(json.dumps(r,separators=(',',':')),file=f,flush=True)
            print(v,'complete',flush=True)
        b.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('--chromium',default='/usr/bin/chromium')
    a=p.parse_args()
    run(a.path,a.chromium)
