"""Frame-by-frame VAD with no audio output. Audits synthetic input identity against the decoder."""
import argparse
import json
from pathlib import Path
from decode import HERE, VOICES, digest, offline_library, render, scripts

PAIRS = [('a02','k01'),('n24','k01'),('a03','n01'),('n11','a01'),('n23','a06'),('a01','a12')]
GAPS = (0,100,300,700,1200)
SETTINGS = {'default':(.30,.90), 'ratio':(.30,.79), 'both':(.15,.79)}


def segments(ps, pcm, setting):
    window,ratio=SETTINGS[setting]
    ep=ps.Endpointer(window=window,ratio=ratio,sample_rate=16000)
    step=ep.frame_bytes
    assert step==960
    padded=pcm+bytes(-len(pcm)%step)
    changes=[]
    for i in range(0,len(padded),step):
        prev=ep.in_speech
        ep.process(padded[i:i+step])
        frame_end=(i+step)//2
        if not prev and ep.in_speech:
            start=round(ep.speech_start*16000)
            detect=frame_end
        if prev and not ep.in_speech:
            end=round(ep.speech_end*16000)
            assert 0<=start<end<=frame_end
            changes.append([start,end,detect,frame_end])
    assert not ep.in_speech
    return changes


def evaluate(ps, inp, voice):
    indexed={r['id']:r for r in map(json.loads,(inp/(voice+'.jsonl')).read_text().splitlines())}
    words={k:w for k,_,w in scripts()}
    clips={k:render(words[k],voice) for k in sorted(set(sum((list(g) for g in PAIRS),[])))}
    for k,v in clips.items():
        assert indexed[k]['pcm']==digest(v)
    for a,b in PAIRS:
        for gap in GAPS:
            lo=600*16
            hi=lo+len(clips[a])//2
            second=hi+gap*16
            regions=[[lo,hi],[second,second+len(clips[b])//2]]
            track=bytes(2*lo)+clips[a]+bytes(32*gap)+clips[b]+bytes(32*1200)
            yield dict(voice=voice,phrases=[a,b],gap=gap,source_samples=regions,pcm=digest(track),
                       spans={n:segments(ps,track,n) for n in SETTINGS})


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    with offline_library() as ps, args.output.open('x') as f:
        for v in VOICES:
            for row in evaluate(ps,args.source,v):
                print(json.dumps(row,separators=(',',':')),file=f,flush=True)
