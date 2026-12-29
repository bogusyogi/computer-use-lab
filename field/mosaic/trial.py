"""Compare first-view, enumerated semantic and structured/local-only routes."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter_ns

from freeze import LOOPS,INTERRUPTS,scenario
from surface import Surface,Hold,HEIGHT,WIDTH
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent


def source(folder=HERE):
    def read(path):return [json.loads(s) for s in path.read_text().splitlines()]
    samples=read(folder/'cases.jsonl')
    key={r['key']:r for r in read(folder/'answers.jsonl')}
    assert len(samples)==len(key)==128 and set(key)=={r['key'] for r in samples}
    return samples,key


def choose(env,query,arm):
    used_image=False
    if arm=='structured' and env.provider:
        cards=env.inventory()
        if len(cards)!=12 or sorted(x[1] for x in cards)!=list(range(1,13)):raise Hold('partial')
    else:
        cards=[]
        offset=0
        while True:
            if offset:env.move(offset)
            visible=env.view()
            if not visible:raise Hold('partial')
            counts={v[3] for v in visible}
            if len(counts)!=1:raise Hold('partial')
            size=counts.pop()
            if size>96 or len(cards)+len(visible)>size:raise Hold('partial')
            for slot,key,pos,_,backend,word in visible:
                if pos!=len(cards)+1:raise Hold('partial')
                if not word and arm=='structured':
                    word=env.caption(slot,key)
                    used_image=True
                cards.append([key,pos,word])
            if arm=='first_view' or len(cards)==size:break
            offset+=1
        if arm!='first_view' and any(not x[2] for x in cards):
            if used_image:raise Hold('ocr_uncertain')
            raise Hold('semantic_gap' if env.granted or env.provider else 'region_off')
    if len({x[0] for x in cards})!=len(cards):raise Hold('identity')
    matches=[x for x in cards if x[2] and x[2].casefold()==query.casefold()]
    env.trace['candidates']=[item[0] for item in matches]
    if not matches:
        if arm=='first_view':return 'no_visible_match'
        return 'no_negative_proof' if used_image else 'absent'
    if len(matches)>1:
        choice=env.question()
        matches=[x for x in matches if x[1]==choice]
        if len(matches)!=1:raise Hold('clarify')
    env.trace['proposed']=matches[0][0]
    return env.preview(matches[0])


def schedules(mode):
    if mode=='pilot':
        # Unscored names, positions and replies. Never read the frozen evaluation data here.
        words='Spring River Field Sand Lake Sky Bay Summer Winter Meadow Trill Hill'.split()
        for key,render,ink,grant in [('basic','buttons',[],False),('opaque','canvas',list(range(1,13)),True),
                                    ('block','covered',[],False),('hand','buttons',[],False)]:
            case=dict(key=key,mode=render,seed=-1,word='Meadow',ink=ink,covered=10 if key=='block' else None,
                      provider=False,pages=4,grant=grant,
                      cards=[dict(id='demo'+str(i),name=word,position=i+1) for i,word in enumerate(words)])
            yield case,dict(reply=None),'structured','peer' if key=='hand' else None
        return
    cases,answers=source()
    if mode=='main':
        for case,arm in scenario(cases):yield case,answers[case['key']],arm,None
    elif mode=='interrupts':
        for case in cases:
            if case['key'].endswith('.later'):
                if case['mode']=='buttons':
                    for event in INTERRUPTS:yield case,answers[case['key']],'structured',event
                if case['mode']=='mixed_on':yield case,answers[case['key']],'structured','image'


def run(folder,mode):
    folder.mkdir()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            counts=defaultdict(int)
            for i,(case,answer,arm,event) in enumerate(schedules(mode),1):
                started=perf_counter_ns()
                env=Surface(browser,case,answer,event)
                ready=perf_counter_ns()
                status=None
                try:status=choose(env,case['word'],arm)
                except Hold as e:status=str(e)
                except Exception as exc:status='error_'+type(exc).__name__
                elapsed=perf_counter_ns()
                trace=env.finish()
                row=trace|dict(index=i,case=case['key'],arm=arm,event=event,status=status,
                   setup_us=(ready-started)//1000,route_us=(elapsed-ready)//1000)
                with (folder/f'part{(i-1)//36:02}.jsonl').open('a') as f:
                    print(json.dumps(row,separators=(',',':'),sort_keys=True),file=f)
                counts[status]+=1
                if mode=='pilot' or i%12==0:print(i,dict(counts),flush=True)
            info=dict(chromium=browser.version,width=WIDTH,height=HEIGHT,mode=mode,counts=counts)
            (folder/'browser.json').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        finally:browser.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('mode',choices=['pilot','main','interrupts'])
    a=p.parse_args()
    run(a.out,a.mode)
