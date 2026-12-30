"""Grade the ten joined draft jobs against the archived editor contract."""
from collections import Counter
from score import grade,HERE
from pathlib import Path
import json,sys

def check(path):
    names=('reorder','exit_after_save','dialog_file','lost_success','cancel_save')
    goals={s.split('\t')[0]:s.split('\t')[1] for s in (HERE/'cases.tsv').read_text().splitlines()}
    remaining={(p,n) for p in (0,1) for n in names}
    counts=Counter()
    for row in map(json.loads,path.read_text().splitlines()):
        remaining.remove((row['pos'],row['case']))
        assert row['route']=='direct' and row['peer_ok'] and row['paired']==[[True,True,True]]
        assert row['codes']==[27] and row['observed']==dict(recorded=True,visible=True,same_operation=True)
        marks=grade(row,goals[row['case']])
        assert marks['including_clipboard'] and marks['crashes']==int(row['case']=='exit_after_save'),(row['case'],marks)
        counts.update(marks)
    assert not remaining,remaining
    return counts
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    print(json.dumps(check(Path(sys.argv[1])),sort_keys=True))
