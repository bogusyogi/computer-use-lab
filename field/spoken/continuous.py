"""Decode unique PCM slices once. No dispatcher is imported or called."""
from collections import Counter
import json
from pathlib import Path
import sys
from decode import VOICES,decoding,digest,offline_library,render,scripts
from endpoints import PAIRS


def rows(path):
    return list(map(json.loads,path.read_text().splitlines()))


def segments(source, voice):
    raw={r['id']:r for r in rows(source/(voice+'.jsonl'))}
    phrases={k:w for k,_,w in scripts()}
    pcm={k:render(phrases[k],voice) for k in sorted(set(sum((list(z) for z in PAIRS),[])))}
    for k,clip in pcm.items():
        assert digest(clip)==raw[k]['pcm']
    spans=[r for r in rows(source/'segments.jsonl') if r['voice']==voice]
    assert len(spans)==30
    store={}
    links=[]
    for row in spans:
        a,b=row['phrases']
        data=bytes(32*600)+pcm[a]+bytes(32*row['gap'])+pcm[b]+bytes(32*1200)
        assert digest(data)==row['pcm']
        data+=bytes(-len(data)%960)
        decoded={}
        for mode, seq in row['spans'].items():
            keys=[]
            for start,end,_,_ in seq:
                sub=data[start*2:end*2]
                assert len(sub)==2*(end-start)>0
                key=digest(sub)
                assert store.setdefault(key,sub)==sub
                keys.append(key)
            decoded[mode]=keys
        links.append(dict(pcm=row['pcm'],keys=decoded))
    return links,store


def run(source,out,voice):
    links,store=segments(source,voice)
    with (out/(voice+'-links.jsonl')).open('x') as f:
        for row in links:
            print(json.dumps(row,separators=(',',':')),file=f)
    with (out/(voice+'-slices.jsonl')).open('x') as f, offline_library() as ps:
        for n,(sha,pcm) in enumerate(store.items()):
            r=dict(pcm=sha,samples=len(pcm)//2)
            for mode in (('grammar','broad') if n%2 else ('broad','grammar')):
                try:
                    result=decoding(ps,pcm,mode=='grammar')
                    r[mode]=result['text']
                except Exception as e:
                    r[mode+'_failed']=type(e).__name__
            print(json.dumps(r,separators=(',',':')),file=f,flush=True)
    print(voice,len(store),'unique slices')


if __name__=='__main__':
    assert sys.argv[3] in VOICES
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
