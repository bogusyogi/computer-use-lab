from pathlib import Path
import json
def rows(name):
    return list(map(json.loads,(Path(__file__).parent/name).read_text().splitlines()))
if not __debug__:raise RuntimeError()
cases=['ordinary','lost_reply','exit_after_archive','restore']
for (case,repair),r in zip([(c,f) for c in cases for f in (False,True)],rows('durable.jsonl'),strict=True):
    done=case!='restore' or repair
    f=r['final']
    assert r['case']==case and r['repair']==repair
    assert r['requests']==1 and len(r['accepted'])==1 and r['peer_ok'] and r['sibling_ok']
    assert f['log']==['r18'] and f['visible']==['r18']*done
    assert r['history']==dict(recorded=True,visible=done,same_operation=done)
    assert f['phase']==('done' if done else 'stopped') and f['text']=='Agenda\n'+'NW-2042\n'*done
    assert f['uncertain']==([] if done else ['archive'])
    assert r['workers'].count(27)==int(case in cases[2:])
    if case=='restore':
        assert r['before_refresh']==dict(recorded=True,visible=False,same_operation=False)
        assert r['refreshed']==int(repair)
for name,row in zip(['before','pending','committed','race'],rows('receiver_cuts.jsonl'),strict=True):
    assert row['cut']==name and sorted(row['codes'])==([0,1,1,1] if name=='race' else [27])
    assert row['before']==row['after']==row['visible']==['r18']*(name in ('committed','race'))
print('8 jobs, 4 receiver schedules checked')
