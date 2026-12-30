"""Read independent receiver and document evidence before checking the service verdict."""
import json,sys
from pathlib import Path
from collections import Counter

def check(path):
    expected={(cut,case) for cut in ('ordinary','before','pending','committed')
              for case in ('lost_reply','exit_after_archive','cancel_effect','append_edit')}
    totals=Counter()
    for x in map(json.loads,path.read_text().splitlines()):
        cut,case=x['receiver'],x['case']
        expected.remove((cut,case))
        commit=cut in ('ordinary','committed')
        cancel=case=='cancel_effect'
        crash=case=='exit_after_archive'
        edit=case=='append_edit' and commit
        complete=commit and not cancel
        f=x['final']
        assert x['codes']==[0 if cut=='ordinary' else 27]
        assert x['requests']==1 and x['submitted']==[['r18',None,True]]
        assert x['workers'].count(27)==int(crash)
        assert not x['obsolete'] and len(x['accepted'])==1 and x['replayed']
        assert x['grants']==['given'] and x['peer_ok'] and x['sibling_ok']
        assert x['observed']==dict(recorded=commit,visible=commit,same_operation=commit)
        assert f['log']==f['visible']==['r18']*commit
        assert f['text']=='Agenda\n'+'Meeting moved\n'*edit+'NW-2042\n'*complete
        assert x['events'].count('released_note')==int(complete)
        assert x['events'].count('released_archive')==1
        assert x['events'].count('before_save')==int(commit)
        assert [c['op'] for c in x['cuts']]==['cancel']*cancel+['edit']*edit+['exit']*crash
        if cancel:assert x['cuts'][0]['accepted']
        assert f['phase']==('cancelled' if cancel else 'done' if complete else 'stopped')
        assert f['uncertain']==[] if commit else f['uncertain']==['archive']
        assert set(f['satisfied'])==set(['archive']*commit+['note']*complete)
        totals.update(jobs=1,done=int(complete),archive_only=int(cancel and commit),
                      no_effect=int(not commit),cancel=int(cancel),worker_exit=int(crash),
                      edits_preserved=int(edit),edit_not_reached=int(case=='append_edit' and not edit),
                      receiver_exit=int(cut!='ordinary'),admissions=len(x['accepted']))
    assert not expected,expected
    return totals
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    print(json.dumps(check(Path(sys.argv[1])),sort_keys=True))
