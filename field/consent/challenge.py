"""Render fixed extra replies, without an audio device, channel or inference service."""
from pathlib import Path
import json
import sys
import time
from decode_items import HERE,VOICES,offline_library,render,digest,decoding,MODEL


def cases():
    rows=[s.split('\t') for s in (HERE/'challenge.tsv').read_text().splitlines()]
    assert len(rows)==16 and len(set(r[0] for r in rows))==16 and sum(w=='yes' for k,w,t in rows)==1
    return rows


def decode(ps,pcm):
    started=time.perf_counter_ns()
    cpu=time.process_time_ns()
    d=ps.Decoder(hmm=str(MODEL/'en-us'),dict=str(MODEL/'cmudict-en-us.dict'),lm=None,loglevel='ERROR',samprate=16000)
    d.add_jsgf_string('response',(HERE/'challenge-grammar.tsv').read_text())
    d.activate_search('response')
    ready=time.perf_counter_ns()
    d.start_utt()
    d.process_raw(pcm,False,True)
    d.end_utt()
    ans=d.hyp()
    return dict(text=ans.hypstr if ans else '',ready_ns=ready-started,decode_ns=time.perf_counter_ns()-ready,
                cpu_ns=time.process_time_ns()-cpu)


def generate(voice,target):
    assert voice in VOICES
    with offline_library() as ps,target.open('x') as out:
        for i,(uid,approval,words) in enumerate(cases()):
            audio=render(words,voice)
            row=dict(id=uid,voice=voice,pcm=digest(audio),samples=len(audio)//2)
            for mode in ['broad','grammar'][::1 if (i+VOICES.index(voice))%2 else -1]:
                row[mode]=decoding(ps,audio,False) if mode=='broad' else decode(ps,audio)
            print(json.dumps(row,separators=(',',':'),sort_keys=True),file=out,flush=True)


if __name__=='__main__':generate(sys.argv[1],Path(sys.argv[2]))
