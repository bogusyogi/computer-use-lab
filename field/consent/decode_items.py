"""No recordings. Synthesize each frozen utterance in memory with Flite."""
from pathlib import Path
from collections import Counter
import json
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spoken'))
from decode import offline_library,render,VOICES,digest,decoding,MODEL


def scripts():
    cases=[s.split('\t') for s in (HERE/'scripts.tsv').read_text().splitlines()]
    assert len({k for k,w,t in cases})==40 and Counter(w for k,w,t in cases)==dict(allow=8,hold=24,cancel=4,sales=4)
    return cases


def restricted(ps,pcm):
    t=time.perf_counter_ns()
    cpu=time.process_time_ns()
    d=ps.Decoder(hmm=str(MODEL/'en-us'),dict=str(MODEL/'cmudict-en-us.dict'),lm=None,loglevel='ERROR',samprate=16000)
    d.add_jsgf_string('speech',(HERE/'grammar.tsv').read_text())
    d.activate_search('speech')
    ready=time.perf_counter_ns()
    d.start_utt()
    d.process_raw(pcm,False,True)
    d.end_utt()
    answer=d.hyp()
    return dict(text=answer.hypstr if answer else '',ready_ns=ready-t,decode_ns=time.perf_counter_ns()-ready,
                cpu_ns=time.process_time_ns()-cpu)


if __name__=='__main__':
    voice=sys.argv[1]
    if voice not in VOICES:raise ValueError('use a declared source voice')
    with offline_library() as ps,Path(sys.argv[2]).open('x') as f:
        for i,(uid,want,text) in enumerate(scripts()):
            pcm=render(text,voice)
            phases=['broad','grammar'][::1 if (i+VOICES.index(voice))%2==0 else -1]
            receipt=dict(key=uid,voice=voice,sha=digest(pcm),samples=len(pcm)//2,first=phases[0])
            for method in phases:
                receipt[method]=decoding(ps,pcm,False) if method=='broad' else restricted(ps,pcm)
            print(json.dumps(receipt,separators=(',',':'),sort_keys=True),file=f,flush=True)
