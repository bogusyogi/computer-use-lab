"""Generate the approved synthetic audio inputs in memory. No personal audio or devices."""
from array import array
import json
import math
from pathlib import Path
import random
import subprocess
import sys
from time import perf_counter_ns,process_time_ns

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'field/spoken'))
import decode
from endpoints import GAPS,PAIRS

VOICES=decode.VOICES
TEXT={k:words for k,_,words in decode.scripts()}
EXPECT={k:intent for k,intent,_ in decode.scripts()}
RAW=ROOT/'field/spoken/raw'
THRESHOLDS=(30,20,40)
STEP=480
LEAD=9600
TAIL=19200
THRESHOLD=30


def lines(file):
    return [json.loads(text) for text in file.read_text().splitlines()]


def original(voice):
    source=lines(RAW/(voice+'.jsonl'))
    assert len(source)==len(TEXT) and all(r['voice']==voice for r in source)
    clips={}
    for r in source:
        k=r['id']
        audio=decode.render(TEXT[k],voice)
        assert decode.digest(audio)==r['pcm']
        clips[k]=audio
    return clips,{r['id']:r for r in source}


def alter(pcm,kind,seed):
    if kind=='plain':return pcm,{}
    if kind=='fast':
        data=subprocess.check_output(['ffmpeg','-nostdin','-loglevel','error','-f','s16le','-ar','16000','-ac','1',
                                      '-i','pipe:0','-af','atempo=1.22','-f','s16le','pipe:1'],input=pcm,timeout=20)
        return data,{}
    assert kind=='noise' and sys.byteorder=='little'
    rng=random.Random(seed)
    samples=array('h',pcm)
    def power(seq):return sum(v*v for v in seq)
    limit=math.sqrt(3*power(samples)/len(samples))*10**(-12/20)
    unbounded=[round(x+rng.uniform(-limit,limit)) for x in samples]
    clipped=array('h',(max(-32768,min(32767,x)) for x in unbounded))
    snr=10*math.log10(power(samples)/power(x-y for x,y in zip(samples,clipped)))
    return clipped.tobytes(),dict(snr=round(snr,3),clipped=sum(a!=b for a,b in zip(unbounded,clipped)))


def detector(ps,threshold):
    if ps.Config()['kws_threshold']!=1e-30:raise ValueError('different default')
    return ps.Decoder(hmm=str(decode.MODEL/'en-us'),dict=str(decode.MODEL/'cmudict-en-us.dict'),
                      lm=None,keyphrase='zephyr stop',kws_threshold=10.**(-threshold),
                      loglevel='ERROR',samprate=16000)


def scan(ps,pcm,threshold,hook=None):
    t=perf_counter_ns()
    cpu=process_time_ns()
    d=detector(ps,threshold)
    ready=perf_counter_ns()
    d.start_utt()
    found=None
    for i in range(0,len(pcm),STEP*2):
        frame=pcm[i:i+2*STEP]
        d.process_raw(frame,False,False)
        end=(i+len(frame))//2
        if found is None and d.hyp():found=end
        if hook:hook(end,found)
    d.end_utt()
    flush=False
    if found is None and d.hyp():
        found=len(pcm)//2
        flush=True
    end=perf_counter_ns()
    return dict(first=found,flush=flush,ready_us=(ready-t)//1000,scan_us=(end-ready)//1000,
                cpu_us=(process_time_ns()-cpu)//1000)


def probe(ps,pcm,start,stop):
    return dict(samples=len(pcm)//2,pcm=decode.digest(pcm),start=start,stop=stop,
                spots=[scan(ps,pcm,th) for th in THRESHOLDS])


def panel(ps,voice,kind,packs):
    source,stored=packs
    for k,pcm in source.items():
        audio,props=alter(pcm,kind,'cua-20261229-'+voice+k)
        whole=bytes(2*LEAD)+audio+bytes(2*TAIL)
        row=probe(ps,whole,LEAD,LEAD+len(audio)//2)
        row.update(id=k,voice=voice,arm=kind,original=stored[k]['pcm'],**props)
        for m in ('broad','grammar'):
            if kind=='plain':row[m]=stored[k][m]['text']
            else:
                result=decode.decoding(ps,audio,m=='grammar')
                row[m]=result['text']
                row[m+'_cpu_ns']=result['cpu_ns']
        yield row


def pairs(ps,voice,source):
    stored={(tuple(r['phrases']),r['gap']):r for r in lines(RAW/'segments.jsonl') if r['voice']==voice}
    for a,b in PAIRS:
        for gap in GAPS:
            r=stored[(a,b),gap]
            track=bytes(2*LEAD)+source[a]+bytes(32*gap)+source[b]+bytes(2*TAIL)
            assert decode.digest(track)==r['pcm']
            yield dict(id=a+'-'+b+'-'+str(gap),voice=voice,arm='paired',second=b,
                       **probe(ps,track,*r['source_samples'][1]))


def mixing(ps,voice,source):
    # The same signal supports two different assignments of the authorized owner.
    assert sys.byteorder=='little'
    peer=VOICES[(VOICES.index(voice)+1)%len(VOICES)]
    x=source['a01']
    y=decode.render(TEXT['n05'],peer)
    n=max(len(x),len(y))
    a=array('h',x.ljust(n,b'\0'))
    b=array('h',y.ljust(n,b'\0'))
    merged=array('h',((i+j)//2 for i,j in zip(a,b))).tobytes()
    assert merged==array('h',((j+i)//2 for i,j in zip(a,b))).tobytes()
    out=dict(arm='mix',id=voice,voice=voice,peer=peer,pcm=decode.digest(merged),
             first='a01',second='n05',samples=len(merged)//2)
    for m in ('broad','grammar'):out[m]=decode.decoding(ps,merged,m=='grammar')['text']
    return out


def run(voice,dest):
    if voice not in VOICES:raise ValueError(voice)
    with decode.offline_library() as ps:
        packs=original(voice)
        for kind in ('plain','fast','noise','paired','mix'):
            data=(pairs(ps,voice,packs[0]) if kind=='paired' else [mixing(ps,voice,packs[0])] if kind=='mix'
                  else panel(ps,voice,kind,packs))
            with (dest/(voice+'-'+kind+'.jsonl')).open('x') as f:
                for i,r in enumerate(data,1):
                    print(json.dumps(r,separators=(',',':')),file=f,flush=True)
            print(voice,kind,i,flush=True)


if __name__=='__main__':
    run(sys.argv[1],Path(sys.argv[2]))
