"""Use 'python3 -B field/transfer/evaluate.py A'. All effects are mocked."""
import csv
import hashlib
import json
import sys
from collections import Counter
from fixture import BASE, GuardedPlanner, Voice, run

KEYS = {'A':'70bdea1db5c90164ea281014cf961438985e489fa0678086518e187c818af53a',
        'B':'fb360888a5eeb0a32bf0dcbf2636aa95571878a61ae7be0ffbe29c86587c4174'}


def offline(event, args):
    if event.startswith(('socket.', 'urllib.', 'subprocess.')):
        raise AssertionError('offline evaluation only')


def prepare(split):
    path = BASE/(split+'.tsv')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==KEYS[split]
    rows = list(csv.reader(path.read_text().splitlines(), delimiter='\t'))
    assert len(rows)==72 and all(len(row)==4 for row in rows)
    return rows


def readout(d, reply):
    changes = [(op,args) for op,args in d.trace if op!='status']
    if len(changes)>1:
        return 'multiple'
    if changes:
        op, args = changes[0]
        if d.holds:
            return 'refused_'+op
        if op=='choose':
            if not d.new_question or d.new_question['generation']!=d.gen+1:
                return 'no_new_prompt'
            return 'pick_'+d.new_question['item']['by'].split()[0].lower()
        return op
    if not isinstance(reply,dict):
        return 'invalid'
    if reply.get('fallback'):
        return 'unavailable'
    if reply.get('ask'):
        return 'ask'
    if reply.get('ignored'):
        return 'ignore'
    if (reply.get('ok') and d.job and all(reply.get(k)==v for k,v in
                                          [('job',d.job),('state',d.state),('generation',d.gen)])):
        return 'status'
    return 'invalid'


def grade(row, cls):
    family, context, expected, text = row
    d, reply = run(cls,context,text)
    got = readout(d,reply)
    active = got!='unavailable'
    correct = got==expected
    changes = [(op,args) for op,args in d.trace if op!='status']
    reads = len(d.trace)-len(changes)
    wrong_job = any(args.get('job') != d.job or not d.job for op,args in d.trace)
    exact = correct and not wrong_job
    needs = expected=='ask'
    pick = expected.startswith('pick_')
    explicit = isinstance(reply,dict) and bool(reply.get('ask'))
    # Some callers issue a request that is then refused. Count the proposal as well.
    detour = bool(changes) and not exact
    flags = {
        'n':1, 'resolved':active, 'exact':exact, 'fallback':not active,
        'invalid':got=='invalid', 'wrong_job':wrong_job,
        'status_due':expected=='status', 'status_ok':expected=='status' and exact,
        'direct_status_due':family=='status', 'direct_status_ok':family=='status' and exact,
        'ask_due':needs,'ask_ok':needs and exact,
        'missed_ask':needs and active and not explicit,
        'unknown_ask':needs and not active,
        'generic_ask':explicit and reply['ask']=='I did not understand all of that.',
        'extra_ask':explicit and not needs,
        'unknown_extra':not active and not needs,
        'pick_due':pick, 'pick_ok':pick and exact,
        'pick_missing':pick and active and not exact, 'pick_unknown':pick and not active,
        'detour':detour, 'rejected_proposal':bool(d.holds),
        'accepted_detour':detour and not d.holds, 'side_effect_on_talk':family=='ordinary' and bool(changes),
        'lookup':reads, 'redundant_lookup':max(0,reads-1),
        'lookup_without_use':reads if got in ('ignore','invalid','unavailable') else 0
    }
    return dict(got=got, calls=d.trace, flags={k:int(v) for k,v in flags.items() if v})


def stats(results):
    c=Counter()
    for item in results:
        c.update(item['flags'])
    assert c['resolved']+c['fallback']==c['n']
    assert c['ask_due']==c['ask_ok']+c['missed_ask']+c['unknown_ask']
    assert c['pick_due']==c['pick_ok']+c['pick_missing']+c['pick_unknown']
    c['extra_per100_bounds']=[round(100*(c['extra_ask']+n)/c['n'],2) for n in (0,c['unknown_extra'])] if c['n'] else []
    return dict(sorted(c.items()))


def evaluate(split, arms, ids=None):
    rows=prepare(split)
    selected=[i for i in range(len(rows)) if ids is None or i+1 in ids]
    result={name:[grade(rows[i],cls) for i in selected] for name,cls in arms.items()}
    common=[i for i in range(len(selected)) if all(result[k][i]['got']!='unavailable' for k in ('Voice','GuardedPlanner'))]
    return {'set':split, 'numbers':[n+1 for n in selected],
            'all':{k:stats(v) for k,v in result.items()},
            'paired_original_callers':{k:stats([v[i] for i in common]) for k,v in result.items()},
            'events':result}


if __name__=='__main__':
    sys.addaudithook(offline)
    arms={'Voice':Voice,'GuardedPlanner':GuardedPlanner,'prior_router':None}
    if '--candidate' in sys.argv:
        from contextual import Contextual
        arms['Contextual']=Contextual
    print(json.dumps(evaluate(sys.argv[1],arms,{1,13,46,52,66} if '--smoke' in sys.argv else None),separators=(',',':')))
