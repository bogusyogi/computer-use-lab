"""Fresh synthetic slices. Detection and finality have distinct timestamps."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from render import (decode,VOICES,HERE,LEAD,TAIL,STEP,lines,original,alter,RAW)
from endpoints import SETTINGS

def activity(ps,track):
    delay,ratio=SETTINGS['both']
    ep=ps.Endpointer(window=delay,ratio=ratio,sample_rate=16000)
    assert ep.frame_bytes==2*STEP
    data=track+bytes(-len(track)%(2*STEP))
    parts=[]
    for offset in range(0,len(data),2*STEP):
        previous=ep.in_speech
        ep.process(data[offset:offset+2*STEP])
        at=offset//2+STEP
        if not previous and ep.in_speech:
            a,detected=round(ep.speech_start*16000),at
        if previous and not ep.in_speech:
            b=round(ep.speech_end*16000)
            assert a<b<=at and a<=detected<=at
            audio=data[2*a:2*b]
            part=dict(span=[a,b,detected,at],slice=decode.digest(audio))
            try:
                result=decode.decoding(ps,audio,True)
                part.update(words=result['text'],elapsed_ns=result['ready_ns']+result['decode_ns'],
                            cpu_ns=result['cpu_ns'])
            except Exception as exc:part['failure']=type(exc).__name__
            parts.append(part)
    if ep.in_speech:parts.append(dict(span=[a,None,detected,None],failure='open'))
    return parts


def paired(v):
    lookup={r['pcm']:r for r in lines(RAW/(v+'-slices.jsonl'))}
    links={r['pcm']:r['keys']['both'] for r in lines(RAW/(v+'-links.jsonl'))}
    for spec in lines(RAW/'segments.jsonl'):
        if spec['voice']!=v:continue
        spans=spec['spans']['both']
        parts=[]
        for span,key in zip(spans,links[spec['pcm']],strict=True):
            parts.append(dict(span=span,slice=key,words=lookup[key]['grammar']))
        first,last=spec['phrases']
        yield dict(voice=v,arm='paired',id=f"{first}-{last}-{spec['gap']}",pcm=spec['pcm'],parts=parts)


def run(voice,dest):
    assert voice in VOICES
    with decode.offline_library() as ps,dest.open('x') as out:
        sources,_=original(voice)
        for arm in ('plain','fast','noise'):
            lookup=lines(HERE/'raw'/(voice+'-'+arm+'.jsonl'))
            for row in lookup:
                k=row['id']
                pcm,_=alter(sources[k],arm,'cua-20261229-'+voice+k)
                track=bytes(2*LEAD)+pcm+bytes(2*TAIL)
                assert row['pcm']==decode.digest(track)
                item=dict(voice=voice,id=k,arm=arm,pcm=row['pcm'],parts=activity(ps,track))
                print(json.dumps(item,separators=(',',':')),file=out,flush=True)
        for item in paired(voice):print(json.dumps(item,separators=(',',':')),file=out,flush=True)
        print(voice,'completed',flush=True)


if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]))
