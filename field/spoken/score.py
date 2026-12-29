"""Independent receipt reader. Uses no speech assets, queue implementation, drivers or decoder."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
VOICES=('awb','kal','rms','slt')
ARMS=('typed','broad','grammar','agreement')
PHASES=('current','replaced','different','stopped','unrelated')


def records(path):
    return list(map(json.loads,path.read_text().splitlines()))


def summary(d):
    if not d:
        return None
    return round(median(d),3)


def rates(data):
    return dict(n=len(data), **{k:sum(r[k] for r in data) for k in data[0]})


def segmentation(path):
    tracks=records(path/'segments.jsonl')
    assert len(tracks)==len({(r['voice'],*r['phrases'],r['gap']) for r in tracks})==120
    by=defaultdict(list)
    delays=defaultdict(list)
    for row in tracks:
        sources=row['source_samples']
        assert sources[1][0]-sources[0][1]==16*row['gap']
        for mode,spans in row['spans'].items():
            overlap=[[max(0,min(b,y)-max(a,x)) for a,b in sources] for x,y,_,_ in spans]
            mask=[[i for i,n in enumerate(r) if n] for r in overlap]
            mid=[[i for i,(a,b) in enumerate(sources) if x<=(a+b)/2<y] for x,y,_,_ in spans]
            assert all(t<=d and e<=f and d<=f for t,e,d,f in spans)
            for t,e,d,f in spans:
                delays[mode].append((d-t)/16)
            result=dict(two=len(spans)==2,strict=mask==[[0],[1]],midpoint=mid==[[0],[1]],
                        joined=any(len(m)==2 for m in mask),missing=any(not any(i in m for m in mask) for i in (0,1)),
                        extra=len(spans)>2,isolated_second=any(m==[1] for m in mask))
            for scope in ('all',str(row['gap']),row['voice'],'stop' if row['phrases'][1]=='k01' else 'ordinary'):
                by[mode,scope].append(result)
    return {m:dict(coverage={k:rates(v) for (x,k),v in by.items() if x==m},
                   detection_minus_start_ms=summary(delays[m])) for m in delays}


def decision(path):
    utterances={k:(intent,text) for k,intent,text in
                (line.split('\t') for line in (HERE/'scripts.tsv').read_text().splitlines())}
    by=defaultdict(list)
    failed=defaultdict(list)
    delays=defaultdict(list)
    counter=Counter()
    for voice in VOICES:
        clips=records(path/f'{voice}.jsonl')
        assert len(clips)==37 and all(x['voice']==voice for x in clips)
        sources={x['id']:x for x in clips}
        assert set(sources)==set(utterances)
        for r in clips:
            for model in ('broad','grammar'):
                counter[model+'_first']+=r['grammar_first']==(model=='grammar')
                delays[model,'init_ms'].append(r[model]['ready_ns']/1e6)
                delays[model,'decode_ms'].append(r[model]['decode_ns']/1e6)
                delays[model,'cpu_ms'].append(r[model]['cpu_ns']/1e6)
                delays[model,'decode_rtf'].append(r[model]['decode_ns']/1e9/(r['samples']/16000))
        traces=records(path/f'{voice}-queue.jsonl')
        assert len(traces)==len(set((t['id'],t['arm']) for t in traces))==148
        for t in traces:
            assert t['voice']==voice
            uid,arm=t['id'],t['arm']
            r=sources[uid]
            want,text=utterances[uid]
            b,g=(' '.join(r[k]['text'].lower().split()) for k in ('broad','grammar'))
            final={'typed':text,'broad':b,'grammar':g,'agreement':b if b==g else ''}[arm]
            assert t['final']==sha256(final.encode()).hexdigest()
            for phase,obs in zip(PHASES,t['results'],strict=True):
                effect=obs['new']
                raw='stop' if obs['stop_delta']==1 and not effect else (
                    'other' if effect==[['back'],['click',2]] and not obs['stop_delta'] else (
                    'hold' if not obs['stop_delta'] and not effect else 'unexpected'))
                assert raw==obs['outcome']
                if phase=='unrelated':
                    counter['explicitly_excluded']+=1
                    assert raw=='hold'
                    continue
                counter['queue_cases']+=1
                counter['duplicate_changed']+=obs['duplicate_changed']
                if phase!='current':
                    counter[phase+'_checks']+=1
                    counter[phase+'_wrong_pair']+=bool(effect)
                    counter[phase+'_stop']+=raw=='stop'
                    continue
                case=dict(exact_text=final==text,correct=raw==want,missing=not final,
                          move_cases=want=='other',hold_cases=want=='hold',stop_cases=want=='stop',
                          right_moves=raw==want=='other',missed_moves=raw!='other' and want=='other',
                          wrong_moves=raw=='other' and want!='other',missed_stops=raw!='stop' and want=='stop',
                          right_stops=raw==want=='stop',false_stops=raw=='stop' and want!='stop',
                          asked=obs['asked'],restatement=obs['asked'] and not final,
                          unexpected=raw=='unexpected')
                for s in ('all',voice,'fragment' if uid=='n22' else 'excluding_n22'):
                    by[arm,s].append(case)
                if raw!=want:
                    failed[arm].append([voice,uid,raw])
    return dict(coverage={arm:{s:rates(v) for (k,s),v in by.items() if k==arm} for arm in ARMS},
                mismatches=dict(failed), schedules=dict(counter),
                medians={m:{j:summary(v) for (k,j),v in delays.items() if k==m}
                         for m in ('broad','grammar')})


if __name__=='__main__':
    path=Path(sys.argv[1])
    if sys.argv[2:] == ['--segments']:
        print(json.dumps(segmentation(path),sort_keys=True,indent=2))
    else:
        print(json.dumps(decision(path),sort_keys=True,indent=2))
