"""Recount baseline and fixed schedules and grade the independent release-boundary study."""
from collections import Counter
import json
from pathlib import Path
import sys

from score import grade,score

PHASES=('before_archive','pressing','released_archive','before_append','released_note')
EXPECTED={
    'cancel_issued':(True,False),
    'withdraw_issued':(True,False),
    'cancel_note':(True,True),
    'withdraw_note':(True,True),
    'withdraw_pending':(True,False),
    'expired_note':(True,False),
    'expired_post':(False,False),
    'expired_issued':(True,False),
    'expired_inside':(True,True),
    'renew_note':(True,True),
}
BASE='Agenda\n'
WANT=BASE+'NW-2042\n'


def read(path):
    return [json.loads(row) for row in path.read_text().splitlines()]


def report(folder):
    results={}
    pairs={}
    for name in ('before','after'):
        rows=read(folder/(name+'.jsonl'))
        original=json.loads((folder/(name+'.json')).read_text())
        assert score(rows)==original
        results[name]=original['totals']
        pairs[name]={(r['case'],r['repeat']):grade(r)['exact'] for r in rows}
        for r in rows:
            assert r['workers'].count(27)==int(r['case'].startswith('exit_') or r['case']=='restore')
            assert r['peer_ok'] and r['sibling_ok'] and r['original_response']
            assert all(all(t) for t in r['paired'])
            assert all(row['log']==r['final']['log'][:len(row['log'])] for row in r['timeline'])
    a,b=pairs['before'],pairs['after']
    results['effect_gains']=sorted([k for k in a if b[k] and not a[k]])
    results['effect_losses']=sorted([k for k in a if a[k] and not b[k]])
    for arm in ('cuts','halt','scoped'):
        rows=read(folder/(arm+'.jsonl'))
        cases=EXPECTED if arm=='cuts' else {arm+'_'+key:values for key,values in zip(PHASES,
                        [(False,False),(False,False),(True,False),(True,False),(True,True)],strict=True)}
        assert sorted((r['case'],r['repeat']) for r in rows)==sorted((k,i) for k in cases for i in (1,2))
        counts=Counter()
        outcomes={}
        for r in rows:
            key=r['case']
            archive,note=cases[key]
            [cut]=r['cuts']
            done=r['final']
            assert r['sibling_ok'] and r['peer_ok'] and not r['obsolete'] and len(r['accepted'])==1
            assert all(all(row) for row in r['paired'])
            assert r['replayed'] and r['grants']==['given'] and r['requests']<=1
            assert not r['rejected'] and r['submitted']==[['r18',True,True]]*len(done['log'])
            assert done['log'] in ([],['r18']) and done['text'] in (BASE,WANT)
            assert done['visible']==done['log'] and r['receipt_ok']==[True]*len(done['log'])
            ok=(bool(done['log']),done['text']==WANT)==(archive,note)
            if cut['op'] in ('expire','renew'):
                assert cut['live'] and cut['expired']
            elif arm=='cuts':
                assert cut['accepted']==(key!='withdraw_note')
            else:
                assert cut['accepted']
                if arm=='scoped':
                    assert cut['repeat'] and cut['report_stopped'] and done['phase']=='cancelled'
                    expected={'released_archive':['archive'],'released_note':['note']}.get(cut['at'],[])
                    assert cut['in_flight']==expected
            if key=='renew_note':
                assert r['renewed'] and not r['second_renewal']
            late_archive=int(bool(done['log']) and not cut['before']['log'])
            late_note=int(done['text']==WANT and cut['before']['text']!=WANT)
            a_after=late_archive and 'archive' not in cut['released']
            n_after=late_note and 'save' not in cut['released'] and key!='renew_note'
            counts.update(jobs=1,matched=ok,after_marker_archive=late_archive,after_marker_note=late_note,
                          still_revocable_archive=a_after,still_revocable_note=n_after,
                          any_late_release=bool(a_after or n_after),completed_both=done['text']==WANT,
                          unconfirmed=bool(done['uncertain']))
            outcomes.setdefault(key,[]).append([int(bool(done['log'])),int(done['text']==WANT),done['phase']])
        results[arm]=dict(counts=counts,outcomes=outcomes)
    return results


if __name__=='__main__':
    if not __debug__:raise RuntimeError('verification requires assertions')
    print(json.dumps(report(Path(sys.argv[1])),indent=1,sort_keys=True))
