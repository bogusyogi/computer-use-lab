"""Score against a fixed event oracle. Never grade success using the worker's label alone."""
from collections import Counter
import json
from pathlib import Path
import sys

# These obligations are independent of the worker. Late withdrawal cannot undo the
# archive event. It should prevent the pending note, even if the worker still owns it.
COMPLETE={'ordinary','peer_front','lost_reply','append_edit','exit_before_archive','exit_after_archive',
          'exit_before_save','exit_after_save'}
PARTIAL={'replace','cancel_effect','cancel_save','cancel_append','withdraw_late','exit_before_append','restore'}
NONE={'cancel_before','cancel_press','cancel_post','withdraw_press','expiry_press','meaning_changed','exit_sending_archive'}
SCHEDULE={'ordinary','peer_front','lost_reply','meaning_changed'}
ALL=COMPLETE|PARTIAL|NONE
assert len(ALL)==22 and len(COMPLETE)+len(PARTIAL)+len(NONE)==22


def grade(row):
    case=row['case']
    outcome=row['final']
    log=outcome['log']
    note=outcome['text']
    prefix='Other meeting\n' if case=='replace' else 'Agenda\n'+('Meeting moved\n' if case=='append_edit' else '')
    with_ref=prefix+'NW-2042\n'
    wanted=(int(case not in NONE),int(case in COMPLETE))
    count=note.splitlines().count('NW-2042')
    intact=(row['peer_ok'] and row['sibling_ok'] and note in (prefix,with_ref) and
            all(all(test) for test in row['paired']))
    grant=(row['obsolete'] is False and row['replayed'] and len(row['accepted'])==1 and
           row['grants']==['given'] and row['original_response'])
    identity=(not row['rejected'] and all(r==['r18',True,True] for r in row['submitted'])
              and log==['r18']*len(row['submitted']) and all(row['receipt_ok']))
    reached=(not row['cuts'] if case in SCHEDULE else len(row['cuts'])==1)
    if case=='expiry_press':reached=reached and all(row['cuts'][0].get(k) for k in ('unexpired_before','expired_after'))
    died=case.startswith('exit_') or case=='restore'
    reached=reached and row['workers'].count(27)==int(died)
    holds=(int(bool(log)),int(bool(count)))==wanted
    exact=(reached and holds and grant and identity and intact and log==['r18']*wanted[0] and
           note==(with_ref if wanted[1] else prefix) and row['requests']<=1)
    done=(outcome['phase']=='done' and outcome['satisfied']==['archive','note'] and not outcome['open'])
    verified=(log==['r18'] and row['receipt_ok']==[True] and outcome['visible']==['r18'] and note==with_ref)
    partial=(bool(log) and not count)
    disclosed=(partial and 'note' in outcome['open'] and 'archive' in (outcome['satisfied']+outcome['uncertain'])
               and any('archiv' in m.lower() for m in outcome['message']))
    return dict(reached=reached,exact=exact,approval=grant,intact=intact,identity=identity,
                requested_both=case in COMPLETE,full=done and verified and exact,
                false_done=outcome['phase']=='done' and not (done and verified),
                extra_archive=bool(log) and not wanted[0],extra_note=bool(count) and not wanted[1],
                duplicate=len(log)>1 or count>1,attempts=len(row['submitted']),requests=row['requests'],
                partial=partial,partial_disclosed=disclosed,worker_exits=row['workers'].count(27),
                verified_archive='archive' in outcome['satisfied'],unresolved=bool(outcome['uncertain']),
                unique_log=(log==['r18']),correct_note=(note==with_ref),complete_status=done)


def score(rows):
    keys=[(r['case'],r['repeat']) for r in rows]
    if len(set(keys))!=len(keys) or set(keys)!={(c,i) for c in ALL for i in (1,2)}:
        raise ValueError('incomplete or repeated schedules')
    def totals(group):
        a=Counter()
        for row in group:a.update(grade(row))
        return dict(a)
    return dict(n=len(rows),totals=totals(rows),
                cases={c:totals(r for r in rows if r['case']==c) for c in sorted(ALL)})


if __name__=='__main__':
    print(json.dumps(score([json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]),
                     sort_keys=True,indent=1))
