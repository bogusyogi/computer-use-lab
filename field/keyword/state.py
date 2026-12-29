"""Stateful phrase and continuous grammar diagnostics. Synthetic PCM only."""
import argparse
import json
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from time import process_time_ns
from render import (HERE,STEP,TEXT,LEAD,TAIL,VOICES,THRESHOLD,RAW,PAIRS,GAPS,
                    original,lines,decode,alter,detector)

KINDS=('plain','fast','noise')
WORD='zephyr stop'


def feed(d,audio,hook=None):
    before=d.get_cmn()
    d.start_utt()
    first=None
    for i in range(0,len(audio),2*STEP):
        signal=audio[i:i+2*STEP]
        d.process_raw(signal,False,False)
        tick=(i+len(signal))//2
        if first is None and d.hyp():first=tick
        if hook:hook(tick,first)
    d.end_utt()
    changed=before!=d.get_cmn()
    flush=first is None and bool(d.hyp())
    if flush:first=len(audio)//2
    return [first,changed,flush]


def incremental(ps,audio,threshold=30,hook=None):
    assert threshold==30
    t=process_time_ns()
    d=ps.Decoder(hmm=str(decode.MODEL/'en-us'),dict=str(decode.MODEL/'cmudict-en-us.dict'),
                 lm=None,loglevel='ERROR',samprate=16000)
    d.add_jsgf_string('preview',(HERE.parent/'spoken/grammar.tsv').read_text())
    d.activate_search('preview')
    d.start_utt()
    first=stable=None
    count=0
    for i in range(0,len(audio),2*STEP):
        signal=audio[i:i+2*STEP]
        d.process_raw(signal,False,False)
        tick=(i+len(signal))//2
        h=d.hyp()
        count=count+1 if h and h.hypstr.strip()==WORD else 0
        if count and first is None:first=tick
        if count>=3 and stable is None:stable=tick
        if hook:hook(tick,stable)
    d.end_utt()
    h=d.hyp()
    return dict(partial=first,first=stable,flush=False,exact_final=bool(h and h.hypstr.strip()==WORD),
                cpu_us=(process_time_ns()-t)//1000)


def condition(ps,kind,bank):
    order=[(v,k) for v in VOICES for k in TEXT]
    random.Random(395680).shuffle(order)
    signals={}
    start={}
    if kind=='paired':
        order=[]
        for v in VOICES:
            for a,b in PAIRS:
                for gap in GAPS:
                    k=a+'-'+b+'-'+str(gap)
                    order.append((v,k))
                    signals[v,k]=bytes(2*LEAD)+bank[v][a]+bytes(32*gap)+bank[v][b]+bytes(2*TAIL)
                    start[v,k]=LEAD+len(bank[v][a])//2+gap*16
    else:
        for v,k in order:
            pcm,info=alter(bank[v][k],kind,'cua-20261229-'+v+k)
            signals[v,k]=bytes(2*LEAD)+pcm+bytes(2*TAIL)
            start[v,k]=LEAD
    results={}
    for index,(v,k) in enumerate(order):
        data=signals[v,k]
        results[v,k]=dict(index=index,voice=v,id=k,arm=kind,pcm=decode.digest(data),start=start[v,k])
    if kind!='paired':
        for key,seq in (('forward',order),('reverse',order[::-1])):
            d=detector(ps,THRESHOLD)
            for idx in seq:results[idx][key]=feed(d,signals[idx])
    for idx in order:
        results[idx]['incremental']=incremental(ps,signals[idx])
        yield results[idx]


def controls(ps):
    for v in VOICES:
        for word in ('weather','violet and gold'):
            audio=bytes(2*LEAD)+decode.render(word,v)+bytes(2*TAIL)
            d=ps.Decoder(hmm=str(decode.MODEL/'en-us'),dict=str(decode.MODEL/'cmudict-en-us.dict'),
                         lm=None,keyphrase='weather',kws_threshold=1e-30,loglevel='ERROR',samprate=16000)
            yield dict(voice=v,positive=word=='weather',pcm=decode.digest(audio),found=feed(d,audio))


def run(kind,dest):
    with decode.offline_library() as ps,dest.open('x') as f:
        if kind=='controls':rows=controls(ps)
        else:rows=condition(ps,kind,{v:original(v)[0] for v in VOICES})
        for i,r in enumerate(rows,1):
            print(json.dumps(r,separators=(',',':')),file=f,flush=True)
        print(kind,i)


def typing(dest,path):
    from strokes import trial,sync_playwright,KEYS
    with decode.offline_library() as ps,sync_playwright() as pw,dest.open('x') as f:
        b=pw.chromium.launch(executable_path=path,headless=True,chromium_sandbox=True)
        for v in VOICES:
            hashes={r['id']:r['pcm'] for r in lines(RAW/(v+'.jsonl'))}
            for k in KEYS:
                clip=decode.render(TEXT[k],v)
                assert decode.digest(clip)==hashes[k]
                for batch in (1,8):
                    try:r=trial(ps,b,clip,v,k,batch,False,scanner=incremental)
                    except Exception as e:r=dict(voice=v,id=k,batch=batch,error=type(e).__name__)
                    r['mode']='incremental'
                    print(json.dumps(r,separators=(',',':')),file=f,flush=True)
        b.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('kind',choices=[*KINDS,'paired','controls','typing'])
    p.add_argument('dest',type=Path)
    p.add_argument('--chromium',default='/usr/bin/chromium')
    a=p.parse_args()
    if a.kind=='typing':typing(a.dest,a.chromium)
    else:run(a.kind,a.dest)
