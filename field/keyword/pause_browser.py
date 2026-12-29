"""Replay timestamped synthetic voice activity into a real, inert browser field and lab Stop bus."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import tempfile

from strokes import (service,Queue,Stream,sync_playwright,HERE,VOICES,KEYS,TICK,STEP,lines,SCRATCH)


def trial(browser,r,trace,change):
    out=dict(voice=r['voice'],id=r['id'],pcm=r['pcm'],change=change,issued=[],events=[],
             stop=None,held=False,edit=None,paused=0,version=browser.version,requests=0)
    assert trace['pcm']==r['pcm']
    schedule=[]
    for part in trace['parts']:
        _,_,begin,final=part['span']
        schedule.append((begin,'pause'))
        if final is not None:schedule.append((final,'stop' if part.get('words')=='zephyr stop' else
                                               'resume' if part.get('words') else 'unknown'))
    with tempfile.TemporaryDirectory(dir=HERE) as folder,browser.new_context(service_workers='block') as c:
        q=Queue(str(Path(folder)/'typing.sqlite'))
        def event(call,**extras):
            assert call=='halt'
            return q.call(dict(call=call,request='keyphrase',**extras))
        stream=Stream(event,dict(document='scratch',site='palette'))
        def deny(route):
            out['requests']+=1
            route.abort()
        c.route('**/*',deny)
        c.set_offline(True)
        p=c.new_page()
        p.set_content("""<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'">
                      <textarea aria-label="Scratch"></textarea>""")
        box=p.get_by_role('textbox',name='Scratch')
        box.focus()
        target=box.element_handle()
        target.evaluate("""el=>{window.historyOfInput=[];
            el.addEventListener('input',()=>historyOfInput.push(el.value.length))}""")
        def identity(db):
            return tuple(db.execute('select stop_epoch,host,owner,job from voice_input where one=1').fetchone())
        with closing(service.record(q.db)) as db:
            owner=identity(db)
            n=0
            paused=False
            def current():
                return (identity(db)==owner and not p.is_closed() and target.evaluate(
                    '(el,text)=>el.isConnected && document.activeElement===el && el.value===text',SCRATCH[:n]))
            for at in range(STEP,r['samples']+1,STEP):
                while schedule and schedule[0][0]<=at:
                    _,event_type=schedule.pop(0)
                    if event_type=='pause':
                        paused=True
                        if change and out['edit'] is None and not out['held'] and out['stop'] is None:
                            box.fill('Replacement')
                            out['edit']=at
                    elif event_type=='unknown':out['held']=True
                    elif event_type=='stop' and out['stop'] is None:
                        reply=stream.event(dict(kind='kws',word='ZEPHYR_STOP'))
                        assert reply['ok']
                        out['stop']=at
                    elif event_type=='resume' and out['stop'] is None:
                        if current():paused=False
                        else:out['held']=True
                if at%TICK or out['held'] or out['stop'] is not None:continue
                if paused:
                    out['paused']+=1
                    continue
                if not current():
                    out['held']=True
                    continue
                p.keyboard.insert_text(SCRATCH[n])
                n+=1
                out['issued'].append(at)
            out['open']=paused and out['stop'] is None and not out['held']
            out['epochs']=identity(db)[0]-owner[0]
        out['exact_text']=box.input_value()==('Replacement' if out['edit'] is not None else SCRATCH[:n])
        out['events']=p.evaluate('historyOfInput')
    return out


def main(source,dest,chromium):
    with sync_playwright() as pw,dest.open('x') as f:
        browser=pw.chromium.launch(executable_path=chromium,headless=True,chromium_sandbox=True)
        for v in VOICES:
            records={t['id']:t for t in lines(HERE/'raw'/(v+'-plain.jsonl'))}
            slices={t['id']:t for t in lines(source/(v+'.jsonl')) if t['arm']=='plain'}
            for k in KEYS:
                for edit in ([False] if k=='k01' else [False,True]):
                    try:row=trial(browser,records[k],slices[k],edit)
                    except Exception as exc:row=dict(voice=v,id=k,change=edit,error=type(exc).__name__)
                    print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            print(v,'complete',flush=True)
        browser.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--chromium',default='/usr/bin/chromium')
    a=p.parse_args()
    main(a.source,a.dest,a.chromium)
