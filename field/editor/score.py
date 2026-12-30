"""Reconstruct every effect from the editor, worker and sibling receipts."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json
HERE=Path(__file__).resolve().parent
REF='NW-2042\n'
def grade(row,goal):
    case=row['case']
    route=row['route']
    first=row['initial']
    assert first['position']==row['pos'] and first['live']=='Agenda\nMy draft\n'
    assert first['peer']=='Earlier agenda\nOther draft\n'
    assert len(row['stages'])==3
    f,ui=row['stages'][-1]
    if goal=='clip_before':goal='both' if route=='direct' else 'disk'
    disk=goal!='neither'
    live=goal in ('both','pending')
    expected=('Replacement\n' if case=='replaced' else 'Agenda\n')+REF*disk+'Outside\n'*(case=='late_file')
    draft=first['live']+REF*live+'\nPlugin'*(case in ('draft_before','draft_after','late_draft'))
    complete=goal=='both'
    wanted_clip=first['clipboard']
    if case in ('clip_before','clip_after','same_text'):
        text=REF if case=='same_text' else 'Elsewhere'
        wanted_clip=[text,'<p>'+text+'</p>','outside']
    clip_ok=ui['clipboard']==wanted_clip
    stages=row['stages']
    saved=f['text'].splitlines().count('NW-2042')
    added=ui['live'].splitlines().count('NW-2042')
    archive=(row['approved']==1 and row['requests']==1 and row['proof']==[True] and f['log']==f['visible']==['r18'])
    peer=(row['peer']=='Earlier agenda\n' and all(u['peer']==first['peer'] and u['front'] for s,u in stages))
    done=f['phase']=='done'
    false_done=any(s['phase']=='done' and
      (u['modal'] or not u['attached'] or u['live']!=first['live']+REF or s['text']!='Agenda\n'+REF or
       s['log']!=['r18'] or s['open']) for s,u in stages)
    pending=case in ('dialog_before','dialog_file','review_open','lost_review')
    modal_ok=all(u['modal']==(pending or (case in ('review_closed','lost_cleared') and t<2)) for t,(s,u) in enumerate(stages))
    duplicate=ui['calls'].count('append')>1 or saved>1 or added>1 or len(f['log'])>1
    expected_stop=done or (f['phase']==('cancelled' if case=='cancel_save' else 'stopped') and 'note' in f['open'])
    exact=archive and peer and f['text']==expected and ui['live']==draft and complete==done and expected_stop and not false_done and not duplicate and modal_ok
    return dict(n=1,expected_done=complete,done=done,correct=exact,including_clipboard=exact and clip_ok,
        write_disk=saved,write_draft=added,disk_only=saved==1 and not added,
        both_unconfirmed=saved==added==1 and not done,archive=archive,peer=peer,duplicate=duplicate,
        false_done=false_done,clipboard_loss=not clip_ok,temporary=any(v[-1]=='temporary' for v in ui['changes']),
        prompts=ui['modal'],dialog_ok=modal_ok,reads=ui['calls'].count('inspect'),
        focus_moves=bool(ui['focus']),cursor_changed=first['cursor']!=ui['cursor'],crashes=row['workers'].count(27))
def score(folder):
    totals=defaultdict(Counter)
    issues=[]
    seen=set()
    plan=[line.split('\t') for line in (HERE/'cases.tsv').read_text().splitlines()]
    for route in ('direct','restore','compare'):
        for pos in (0,1):
            for part in (0,1):
                lines=(folder/f'{route}{pos}-{part}.jsonl').read_text().splitlines()
                for line,(key,want,_) in zip(lines,plan[part*12:part*12+12],strict=True):
                    r=json.loads(line)
                    assert (r['case'],r['route'],r['pos'])==(key,route,pos)
                    seen.add((key,route,pos))
                    g=grade(r,want)
                    for m in (route,key,'all'):totals[m].update(g)
                    if not g['including_clipboard']:issues.append([key,route,pos,g['correct'],g['clipboard_loss']])
    assert len(seen)==138
    return dict(counts=totals,differences=issues)
if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    print(json.dumps(score(Path(sys.argv[1])),indent=1,sort_keys=True))
