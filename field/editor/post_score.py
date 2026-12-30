"""Recount both sides of the post-ack comparison using controller observations."""
from collections import Counter
from pathlib import Path
import sys,json

def grade(editor,file_only):
    totals={}
    for category,path in [('editor',editor),('file',file_only)]:
        expected=({('post_'+name,p) for p in (0,1) for name in ('stable','edit','disk','close','dialog','reorder')}
                  if category=='editor' else {(name,None) for name in ('stable','deleted_line','duplicate','later_text','replacement','busy')})
        stats=Counter()
        for r in map(json.loads,Path(path).read_text().splitlines()):
            case=r['case']
            expected.remove((case,r.get('pos')))
            assert r['requests']==1 and r['peer_ok']
            target='Agenda\nNW-2042\n'
            if category=='editor':
                first=r['changed']
                assert r['approved']==1 and r['proof']==[True] and r['peer']=='Earlier agenda\n'
                assert first['calls']==['append']
                good=case in ('post_stable','post_reorder')
                assert first['attached']==(case!='post_close')
                assert first['modal']==(case=='post_dialog')
                assert first['position']==(-1 if case=='post_close' else 1-r['pos'] if case=='post_reorder' else r['pos'])
                assert first['live']=='Agenda\nMy draft\nNW-2042\n'+'\nPlugin'*(case=='post_edit')
                assert r['disk']==('Outside edit\n' if case=='post_disk' else target)
                assert len(r['stages'])==3
                for f,ui in r['stages']:
                    assert f['text']==r['disk'] and ui['calls'].count('append')==1
                    assert ui['peer']==r['initial']['peer'] and ui['clipboard']==r['initial']['clipboard']
                    assert all(ui[k]==first[k] for k in ('modal','attached','live','position'))
                stages=[s for s,u in r['stages']]
                stats['inspections']+=r['stages'][-1][1]['calls'].count('inspect')
            else:
                good=case in ('stable','later_text')
                assert r['sibling_ok'] and len(r['accepted'])==1 and r['receipt_ok']==[True]
                assert r['original']==target and r['events'].count('released_note')==1
                assert r['external']==dict(deleted_line='Edited\n',duplicate=target+'NW-2042\n',later_text=target+'Edited\n').get(case,target)
                assert r['external']==r['final']['text']
                stages=[r['final']]
            for state in stages:
                assert state['log']==['r18'] and 'archive' in state['satisfied']
                if state['phase']=='done':
                    assert state['open']==[] and state['uncertain']==[]
                else:
                    assert state['phase']=='stopped' and state['uncertain']==['note'] and state['open']==['note']
            done=any(s['phase']=='done' for s in stages)
            stats.update(n=1,verified=int(good and all(s['phase']=='done' for s in stages)),
                unsupported_completion=int(done and not good),unsupported_hold=int(good and not done),
                held=int(not good and not done))
        assert not expected,expected
        totals[category]=stats
    return totals
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    print(json.dumps(grade(*sys.argv[1:]),sort_keys=True))
