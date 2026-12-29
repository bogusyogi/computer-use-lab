"""A fixed hypothetical holdback window under two decoder clocks. No dispatch."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import sys
from boundary import HERE,VOICES,planned,scripts
sys.path.insert(0,str(HERE.parents[1]/'journey'))
from callers import YES,clean

WAITS=(0,300,900,1800)


def allow(text):
    m=re.fullmatch(YES,clean(text))
    return bool(m and m.group('which') in (None,'finance'))


def policy(row,name,wait,timed,first):
    spans=row['segments']
    suffix=row['second_start']
    if name=='perfect_prefix':
        heard=first
        ready=row['first_end']
        next_at=suffix
    elif spans:
        words={k:clean(row[k]['text']) for k in ('broad','grammar')}
        heard=words[name] if name in words else (words['broad'] if len(set(words.values()))==1 else '')
        ready=spans[0][3]
        next_at=spans[1][2] if len(spans)>1 else None
        if timed:
            delays={k:row[k]['decode_ns'] for k in words}
            delay=delays.get(name,sum(delays.values()))
            ready+=(delay*16000+999999999)//1000000000
    else:return False,False,False
    release=ready+16*wait
    offered=allow(heard)
    stopped=offered and next_at is not None and next_at<=release
    return offered and not stopped,stopped,suffix is not None and release<suffix


def evaluate(folder):
    arms=defaultdict(Counter)
    gap_counts=defaultdict(Counter)
    observed=Counter()
    scripts_by_id={k:s for k,_,s in scripts()}
    logs=[]
    for voice in VOICES:
        head={r['key']:r for r in map(json.loads,(HERE/'heard'/(voice+'.jsonl')).read_text().splitlines())}
        tracks=list(map(json.loads,(folder/(voice+'.jsonl')).read_text().splitlines()))
        seen={}
        for i,(row,spec) in enumerate(zip(tracks,planned(),strict=True)):
            uid,end,yes,gap=spec
            assert [voice,i,uid,end,yes,gap]==[row[k] for k in ('voice','id','first','suffix','positive','gap')]
            h=head[uid]
            assert h['sha']==row['prefix_hash'] and h['samples']+9600==row['first_end']
            if end:assert row['second_start']==row['first_end']+16*gap
            spans=row['segments']
            assert all(a<b<=d and a<=c<=d for a,b,c,d in spans)
            if spans:
                codes=(row['broad'],row['grammar'])
                assert seen.setdefault(row['slice'],codes)==codes
            complete=' '.join([scripts_by_id[uid],end]).strip()
            observed.update(n=1,yes=yes,no=not yes,no_segment=not spans,split=len(spans)>1,
                          paired=bool(end),pair_split=bool(end) and len(spans)>1,
                          whole_exact=allow(complete)==yes,whole_wrong=allow(complete) and not yes)
            outcomes=[]
            for timed in (False,True):
                for name in ('perfect_prefix','broad','grammar','agree'):
                    if timed and name=='perfect_prefix':continue
                    for w in WAITS:
                        key=f'{"measured" if timed else "instant"}/{name}/{w}'
                        chosen,stopped,early=policy(row,name,w,timed,scripts_by_id[uid])
                        facts=Counter(n=1,accepted=yes and chosen,missed=yes and not chosen,wrong=not yes and chosen,
                                      right_hold=not yes and not chosen,cancelled=stopped,
                                      cancelled_positive=stopped and yes,cancelled_negative=stopped and not yes,
                                      early=chosen and not yes and early,late=chosen and not yes and not early)
                        arms[key].update(facts)
                        if not timed:
                            gap_counts[key+'/'+str(gap)].update(facts)
                        outcomes.append('yes' if chosen else 'withdrawn' if stopped else 'none')
            logs.append([voice,i,yes,outcomes])
        observed.update(slices=len(seen))
    for c in arms.values():
        assert c['accepted']+c['missed']==76 and c['wrong']+c['right_hold']==120 and c['early']+c['late']==c['wrong']
    return dict(observed=observed,arms=arms,policies=list(arms),by_gap=gap_counts),logs


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    result,logs=evaluate(Path(sys.argv[1]))
    if sys.argv[2:]==['--records']:
        for row in logs:print(json.dumps(row,separators=(',',':')))
    else:print(json.dumps(result,sort_keys=True,indent=1))
