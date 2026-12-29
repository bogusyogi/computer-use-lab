"""Recount stale status separately from effect outcomes. No browser needed."""
from collections import Counter,defaultdict
import json
from math import ceil
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'reportflow'))
from score import grade

CASES=('ordinary','meaning_changed','peer_front','lost_reply','cancel_post','cancel_save',
       'withdraw_late','exit_after_archive','exit_after_save','replace','append_edit','restore')
MODES=('handle','notice','check')


def summary(view):
    host,seq,gen,stop,phase,archive,note,recommend,_,permission,stamp=view
    uncertain={archive,note}&{'unknown','partial','prompt'}
    if phase=='cancelled':want='cancelled'
    elif uncertain:want='reconcile'
    elif archive==note=='verified':want='complete'
    elif permission=='review':want='review_note'
    elif phase in ('working','ready'):want='observe'
    elif phase=='choose':want='select'
    elif phase=='confirm':want='confirm'
    else:want='held'
    if phase=='done' and uncertain:phase='unconfirmed'
    assert want==recommend and len(stamp)==64
    return [phase,archive,note,want]


def check(path):
    assert sorted(p.stem for p in path.glob('*.json'))==sorted(CASES)
    per=defaultdict(Counter)
    core=Counter()
    jobs=Counter()
    readings=[]
    changes=[]
    for case in CASES:
        d=json.loads((path/(case+'.json')).read_text())
        assert d['case']==case==d['record']['case']
        g=grade(d['record'])
        assert g==d['grade']
        jobs.update(g)
        readings+=d['read_ns']
        events=[r['event'] for r in d['observations']]
        assert events.count('switch_transport')==events.count('service_replaced')==events.count('sibling_job')==1
        assert events.count('after_the_last_check')==int(case=='ordinary')
        assert len(d['read_ns'])==2+4*len(events)
        previous=None
        for r in d['observations']:
            old,proof,now=[r[k] for k in ('old','check','now')]
            if previous is not None:assert previous==old
            previous=now
            for x,y in ((old,proof),(proof,now)):
                if x[0]==y[0]:assert y[1]-x[1]==int(x[-1]!=y[-1])
                else:assert r['connection']=='restart' and y[1]==1
            reset=bool(r['connection'])
            moved=old[-1]!=proof[-1]
            later=proof[-1]!=now[-1]
            assert later==(r['event']=='after_the_last_check')
            current=summary(now)
            confirmed=summary(proof)
            start=summary(old)
            witness=r['observed']
            independent=bool(witness['log']==witness['visible']==['r18'] and witness['count']==1 and witness['intact'])
            core.update(n=1,reset=reset,moved=moved,stable=not moved and not later and not reset,
                display_changed=start!=confirmed,late=later,same_generation_change=moved and old[2:4]==proof[2:4],
                bad_fresh_completion=current[3]=='complete' and not independent,
                now_complete=current[3]=='complete',archive_seen=len(witness['log'])==1,
                recipient_ahead=len(witness['log'])==1 and now[5]!='verified')
            for i,(results,fresh) in enumerate(zip(r['results'],r['fresh'],strict=True)):
                assert i<2 and len(results)==len(fresh)==3
                for mode,answer,retry in zip(MODES,results,fresh,strict=True):
                    visible=answer is not None
                    if visible:assert answer==start
                    stale=visible and (moved or reset)
                    wrong=visible and answer!=current
                    false_done=visible and answer[3]=='complete' and current[3]!='complete'
                    if false_done:changes.append([case,r['event'],i,mode,independent])
                    per[('notified/' if i==0 else 'missed/')+mode].update(n=1,
                        displayed=visible,stale_at_check=stale,wrong_at_check=visible and answer!=confirmed,
                        stale_after_late=visible and later,wrong_when_shown=wrong,false_complete=false_done,
                        stale_complete_at_check=visible and answer[3]=='complete' and confirmed[3]!='complete',
                        bad_effect_claim=visible and answer[3]=='complete' and not independent,
                        held=not visible,unneeded_hold=not visible and not reset and not moved and not later,
                        fresh_ok=retry==current,late_callback=visible and reset)
    assert all(x>0 for x in readings)
    readings.sort()
    return dict(jobs=dict(jobs,n=len(CASES)),observations=core,arms=per,stale_complete=changes,
                feed_reads=len(readings),service_read_ns=[readings[ceil(len(readings)*x)-1] for x in (.5,.95,1)])


if __name__=='__main__':
    if not __debug__:raise ValueError('use assertions')
    print(json.dumps(check(Path(sys.argv[1])),indent=1,sort_keys=True))
