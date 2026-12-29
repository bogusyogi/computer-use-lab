"""Read-only speech, early Stop and browser evidence grader. No audio assets required."""
from collections import Counter,defaultdict
from itertools import accumulate
from pathlib import Path
import json
from statistics import median
import sys

from render import (HERE,THRESHOLDS,VOICES,RAW,TEXT,EXPECT,lines,STEP,TAIL,LEAD)
MODES=['plain','fast','noise']


def normalize(s):return ' '.join(s.lower().split())


def result(hit,r,positive):
    false=hit is not None and (not positive or hit<r['start'])
    success=hit is not None and positive and hit>=r['start']
    return Counter(n=1,positive=positive,negative=not positive,detected=success,
                   false_on_negative=not positive and false,early=positive and false,
                   missed=positive and not success,after_source=success and hit>r['stop'])


def study(folder,actions,state):
    codes={s:(action,bool(ask)) for s,action,ask in lines(actions)}
    used=set()
    scores={}
    control=lines(state/'controls.jsonl')
    assert {(r['voice'],r['positive']) for r in control}=={(v,t) for v in VOICES for t in (True,False)}
    assert len(control)==8
    scores['weather']=dict(positive=sum(r['positive'] and r['found'][0]!=None for r in control),
                           false=sum(not r['positive'] and r['found'][0]!=None for r in control))
    flips=defaultdict(Counter)
    modes={}
    outputs=defaultdict(dict)
    plain={}
    total_cpu=Counter()
    for condition in [*MODES,'paired']:
        rows=[r for v in VOICES for r in lines(folder/(v+'-'+condition+'.jsonl'))]
        separate=condition!='paired'
        assert len(rows)==len({(r['voice'],r['id']) for r in rows})==(148 if separate else 120)
        new=lines(state/(condition+'.jsonl'))
        independent={(s['voice'],s['id']):s for s in new}
        assert len(new)==len(independent)==len(rows)
        assert all(r['index']==i for i,r in enumerate(new))
        data=defaultdict(Counter)
        offsets=defaultdict(list)
        false_alarms=defaultdict(list)
        intents=defaultdict(Counter)
        changes=Counter()
        transfer=Counter()
        for r in rows:
            key=r['voice'],r['id']
            fresh=independent[key]
            assert r['arm']==condition==fresh['arm'] and fresh['pcm']==r['pcm'] and fresh['start']==r['start']
            expected=EXPECT[r['id'] if separate else r['second']]
            positive=expected=='stop'
            got={}
            for idx,th in enumerate(THRESHOLDS):
                spot=r['spots'][idx]
                got['cold_'+str(th)]=spot['first']
                total_cpu[str(th)]+=spot['cpu_us']
                data['cold_'+str(th)]['flush']+=int(spot['flush'])
            inc=fresh['incremental']
            got.update(partial=inc['partial'],three=inc['first'],final=r['samples'] if inc['exact_final'] else None)
            total_cpu['grammar']+=inc['cpu_us']
            changes['partial_retracted']+=int(got['partial'] is not None and got['final'] is None)
            changes['three_retracted']+=int(got['three'] is not None and got['final'] is None)
            if separate:
                for arrangement in ['forward','reverse']:
                    hit,changed,flush=fresh[arrangement]
                    got[arrangement]=hit
                    data[arrangement]['cmn_changed']+=int(changed)
                    data[arrangement]['flush']+=int(flush)
                    changes[arrangement+'_vs_cold']+=int((hit is None)!=(got['cold_30'] is None))
                changes['different_order']+=int((got['forward'] is None)!=(got['reverse'] is None))
                grammar,broad=(normalize(r[m]) for m in ('grammar','broad'))
                used|={grammar,broad}
                g,ask=codes[grammar]
                b,_=codes[broad]
                if condition=='plain':plain[key]=r
                elif condition=='noise':transfer.update(clipped=r['clipped'],samples=r['samples']-LEAD-TAIL)
                assert plain[key]['original']==r['original']
                for route,permit in [('grammar',True),('exact',grammar==broad),('operation',b==g)]:
                    # The exact diagnostic Stop is independent of ordinary interpretation agreement.
                    answer=g if g=='stop' or permit else 'hold'
                    question=ask if g=='stop' or permit else True
                    intents[route].update(n=1,exact=answer==expected,
                         correct_selection=expected=='other' and answer==expected,
                         wrong_selection=expected!='other' and answer=='other',
                         missed_correction=expected=='other' and answer!='other',
                         detected_stop=positive and answer=='stop',false_stop=not positive and answer=='stop',
                         repeated_intent=expected!='hold' and question,question=question,
                         negative_question=expected=='hold' and question,
                         missed_stop=positive and answer!='stop')
                    baseline=outputs[key].get(route)
                    if condition=='plain':outputs[key][route]=answer
                    else:
                        flips[condition+'_'+route].update(lost=baseline==expected and answer!=expected,
                            gained=baseline!=expected and answer==expected,changed=baseline!=answer)
            for detector,hit in got.items():
                if hit is not None:assert 0<hit<=r['samples']
                result_row=result(hit,r,positive)
                data[detector].update(result_row)
                if result_row['detected'] and detector!='final':
                    offsets[detector].append([round((hit-r[k])/16,3) for k in ('start','stop')])
                if result_row['false_on_negative'] or result_row['early']:
                    false_alarms[detector].append('-'.join(key))
        d=dict(detector=data,changed=changes,true_ms_onset_end=offsets,alerts=false_alarms)
        if separate:d.update(decisions=intents,transfer=transfer)
        if condition=='noise':d['snr_range']=[min(r['snr'] for r in rows),max(r['snr'] for r in rows)]
        modes[condition]=d
    mixes=[]
    for v in VOICES:
        mix,=lines(folder/(v+'-mix.jsonl'))
        assert mix['first']=='a01' and mix['second']=='n05' and mix['voice']==v and mix['peer']!=v
        words=[normalize(mix[k]) for k in ('grammar','broad')]
        used.update(words)
        mixes.append([v,mix['peer'],*[codes[text][0] for text in words]])
    assert used|{''}==set(codes)
    scores.update(arms=modes,mixes=mixes,relative_to_plain=flips,process_cpu_us=total_cpu,
                  unique_transcripts=len(codes))
    return scores


def strokes(cold,online,state,folder):
    fresh=lines(online)
    previous=lines(cold)
    detections={(r['voice'],r['id']):r['incremental']['first'] for r in lines(state/'plain.jsonl')}
    keys={(r['voice'],r['id']):r['spots'][0]['first'] for v in VOICES for r in lines(folder/(v+'-plain.jsonl'))}
    tick=2*STEP
    data=defaultdict(Counter)
    clips=defaultdict(list)
    seen=set()
    for r in previous+fresh:
        spec=r['voice'],r['id'],r['mode'],r['batch']
        assert spec not in seen
        seen.add(spec)
        name=r['mode']+'-'+str(r['batch'])
        c=data[name]
        c['attempts']+=1
        if 'error' in r:
            c['errors']+=1
            continue
        assert r['prefix'] and r['rejected']==0
        assert r['events']==list(accumulate(n for _,n in r['issued']))
        assert r['typed']==sum(n for _,n in r['issued'])
        stop=r['stopped']
        assert r['requested']==r['epochs']==int(stop is not None)
        if r['mode']!='ideal':
            reference=keys if r['mode']=='default' else detections
            c['disagree_offline']+=int(stop!=reference[spec[:2]])
        else:assert r['end']<=stop<r['end']+STEP
        expected=[[i*tick,min(r['batch'],r['ticks']-i+1)] for i in range(1,r['ticks']+1,r['batch'])
                  if stop is None or i*tick<stop]
        c['timing_mismatch']+=int(r['issued']!=expected)
        wanted=r['id']=='k01'
        c['positive']+=int(wanted)
        c['hit']+=int(wanted and stop is not None and stop>=r['onset'])
        c['miss']+=int(wanted and (stop is None or stop<r['onset']))
        c['false']+=int(not wanted and stop is not None)
        c['post_stop_chars']+=sum(n for at,n in r['issued'] if stop and at>=stop)
        if wanted:
            delta=sum(n for at,n in r['issued'] if at>=r['onset'])
            late=sum(n for at,n in r['issued'] if at>=r['end'])
            c.update(typed=r['typed'],from_onset=delta,from_end=late)
            clips[name].append([r['voice'],r['typed'],delta,late,
                                None if stop is None else round((stop-r['onset'])/16,3)])
    assert len(seen)==72 and len(previous)==40 and len(fresh)==32
    assert seen=={(v,k,m,b) for v in VOICES for m in ('ideal','default','incremental')
                  for b in (1,8) for k in (['k01'] if m=='ideal' else ['k01','n16','n17','n18'])}
    return dict(results=data,positives=clips)


if __name__=='__main__':
    path=Path(sys.argv[1])
    summary=study(path/'raw',path/'actions.jsonl',path/'state')
    summary['typing']=strokes(path/'strokes.jsonl',path/'state/typing.jsonl',path/'state',path/'raw')
    print(json.dumps(summary,sort_keys=True,indent=1))
