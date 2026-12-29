"""The same initial reply followed by different suffixes. Synthetic fixtures only."""
import json
from pathlib import Path
import sys
from decode_items import HERE,VOICES,digest,render,offline_library,scripts,restricted,decoding
from endpoints import segments

PAIRS=(('y01','no wait',False),('y05','tomorrow',False),('y03','and tell me more',False),
       ('y02','no',False),('y01','archive the sales one',False),('y01','i mean no',False),
       ('y01','archive the finance one',True),('y02','archive the finance one',True),('y01','please',True))
GAPS=(0,300,750,1500,3000)
CONTROL=('y01','y05','y03','y02')


def planned():
    for uid,end,want in PAIRS:
        for gap in GAPS:yield uid,end,want,gap
    for uid in CONTROL:yield uid,'',True,None


def synthesize(voice,ps,path):
    words={k:x for k,_,x in scripts()}
    hashes={r['key']:r['sha'] for r in map(json.loads,(HERE/'heard'/(voice+'.jsonl')).read_text().splitlines())}
    first={k:render(words[k],voice) for k in CONTROL}
    assert all(digest(a)==hashes[k] for k,a in first.items())
    extra={end:render(end,voice) for end in sorted({r[1] for r in PAIRS})}
    lead=600*16
    memo={}
    with (path/(voice+'.jsonl')).open('x') as f:
        for j,(uid,suffix,want,gap) in enumerate(planned()):
            head=first[uid]
            tail=extra.get(suffix,b'')
            track=bytes(lead*2)+head+bytes(32*(gap or 0))+tail+bytes(32*1200)
            finish=lead+len(head)//2
            start=finish+16*gap if gap is not None else None
            spans=segments(ps,track,'ratio')
            item=dict(id=j,voice=voice,first=uid,first_end=finish,second_start=start,
                      second_samples=len(tail)//2,suffix=suffix,positive=want,gap=gap,
                      prefix_hash=digest(head),track=digest(track),segments=spans)
            if spans:
                a,b=spans[0][:2]
                part=track[2*a:2*b]
                key=digest(part)
                if key not in memo:
                    out={}
                    for name in ['broad','grammar'][::1 if (j+VOICES.index(voice))%2==0 else -1]:
                        out[name]=restricted(ps,part) if name=='grammar' else decoding(ps,part,False)
                    memo[key]=out
                item.update(slice=key,**memo[key])
            print(json.dumps(item,sort_keys=True,separators=(',',':')),file=f,flush=True)


if __name__=='__main__':
    if sys.argv[1] not in VOICES:raise ValueError('unknown voice')
    with offline_library() as engine:synthesize(sys.argv[1],engine,Path(sys.argv[2]))
