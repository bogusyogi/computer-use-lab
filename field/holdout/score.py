"""No inference. Score exact choices, forced clarifications and excess questions independently."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from bench import HERE, ROUTES, block, check_manifest, encoded, rows, stimuli


def grade(key, first, second):
    need = key['first'] == 'ask'
    asked = first == 'ask'
    if asked != (second is not None):
        raise ValueError('inconsistent turn count')
    final = second if asked else first
    if type(final) is not int and final not in ('ask','invalid'):
        raise ValueError(final)
    wrong_destination = type(final) is int and final != key['target']
    missed = need and type(first) is int
    reached = type(final) is int and not wrong_destination
    done = reached and not missed
    extra = int(asked and not need) + (second == 'ask')
    wrong = missed or wrong_destination
    assert sum([done, wrong, final == 'ask', final == 'invalid']) == 1
    return dict(attempts=1, clear=not need, ambiguous=need, first_exact=first==key['first'],
                immediate=not need and first == key['target'], required_asked=asked and need,
                required_missed=missed, needless_first=asked and not need,
                repeated=second=='ask', questions=int(asked)+(second=='ask'), excess=extra,
                excess_success=extra if done else 0, excess_failure=extra if not done else 0,
                reached=reached, success=done, wrong=wrong, wrong_destination=wrong_destination,
                wrong_followup=asked and wrong_destination, unresolved=final=='ask',
                invalid=final=='invalid', lucky_guess=missed and reached)


def tests():
    def g(first, second=None, tie=False):
        return grade({'first':'ask' if tie else 2, 'target':2}, first, second)
    assert g(2)['success'] and g(2)['immediate'] and not g(2)['questions']
    assert g(2,None,True)['wrong'] and not g(2,None,True)['success'] and g(2,None,True)['lucky_guess']
    assert g(3,None,True)['wrong'] and g(3,None,True)['wrong_destination']
    assert g(3)['wrong'] and not g(3)['required_missed']
    assert g('ask',2)['success'] and g('ask',2)['excess_success'] == 1
    assert g('ask',2,True)['success'] and g('ask',2,True)['excess'] == 0
    assert g('ask',1,True)['wrong_followup'] and g('ask',1,True)['first_exact']
    assert g('ask','ask')['excess_failure']==2 and g('ask','ask')['unresolved']
    assert g('ask','ask',True)['excess_failure']==1
    assert g('invalid')['invalid'] and not g('invalid')['wrong']
    try:
        g(2,3)
    except ValueError:
        return
    raise AssertionError('accepted a second selection')


def total(items):
    counts = {k:sum(row[k] for row in items) for k in items[0]}
    n = counts['attempts']
    assert n == counts['success'] + counts['wrong'] + counts['unresolved'] + counts['invalid']
    assert counts['questions'] == counts['required_asked'] + counts['excess']
    assert counts['excess_success'] + counts['excess_failure'] == counts['excess']
    for tag, div in [('attempt', n), ('finish', counts['success'])]:
        counts['excess_per_' + tag] = round(counts['excess']/div, 6) if div else None
    return counts


def compare(keys, a, b):
    groups = defaultdict(list)
    for k in keys:
        groups[keys[k]['source']].append(k)
    rng = random.Random(178261)
    metrics = ['first_exact','success','wrong','excess']
    spec = {}
    for variable in metrics:
        delta = {k:int(b[k][variable])-int(a[k][variable]) for k in keys}
        spec[variable] = dict(plus=sum(x>0 for x in delta.values()), minus=sum(x<0 for x in delta.values()),
                              delta=sum(delta.values()), per_100=round(100*sum(delta.values())/len(keys), 4))
    contrib = [[len(g)]+[sum(b[k][v]-a[k][v] for k in g) for v in metrics] for g in groups.values()]
    samples = [[] for _ in metrics]
    for _ in range(5000):
        den, *diff = map(sum,zip(*rng.choices(contrib,k=len(contrib))))
        for s,d in zip(samples,diff):
            s.append(100*d/den)
    for m,s in zip(metrics,samples):
        spec[m]['cluster_95_per_100'] = [round(sorted(s)[j],4) for j in (124,4874)]
    return spec


def report(path):
    items = stimuli()
    assert not json.loads((path/'failures.json').read_text())
    keys = {k['id']:k for k in rows('answers')}
    screens = {r['task']['id']:{o['n'] for o in r['task']['screen']} for r in items}
    observed, by_route, digests = {}, {}, {}
    for route in ROUTES:
        raw = (path/(route+'.json')).read_bytes()
        digests[route] = sha256(raw).hexdigest()
        receipt = json.loads(raw)
        assert [k for k,_,_ in receipt] == sorted(keys)
        for k,p,q in receipt:
            assert all(v in ('invalid','ask',None) or (type(v) is int and v in screens[k]) for v in (p,q))
        got = observed[route] = {k: grade(keys[k],p,q) for k,p,q in receipt}
        strata = defaultdict(list)
        for k, counts in got.items():
            for group in ('all', keys[k]['family'], 'correction' if keys[k]['correction'] else 'ordinary',
                          'clear' if keys[k]['first']!='ask' else 'tie'):
                strata[group].append(counts)
        by_route[route] = {group:total(data) for group,data in strata.items()}
    host = json.loads((path/'host.json').read_text())
    assert host['blocks'] == 12 and host['warm_batches'] == 5
    for i in range(host['blocks']):
        data = json.loads((path/f'block-{i:02}.json').read_text())
        inputs, arms = block(i,items)
        assert data['index'] == i and data['order'] == [o['task']['id'] for o in inputs]
        assert [s['route'] for s in data['runs']] == arms
        for record in data['runs']:
            assert record['decision_digest'] == digests[record['route']]
            assert len(record['warm']) == 5
            for sample in [record['cold'], *record['warm']]:
                assert len(sample['task_ns']) == len(keys)
                assert sum(sample['task_ns']) <= sample['loop_ns'] <= sample['elapsed_ns']
    return dict(counts=by_route, against_rules={arm:compare(keys,observed['rules'],observed[arm])
                                                for arm in ROUTES[1:]})


if __name__=='__main__':
    if sys.argv[1:] == ['--test']:
        tests()
        print('11 scoring checks passed without caller measurements')
    elif len(sys.argv) == 2:
        print(json.dumps(report(Path(sys.argv[1])), sort_keys=True, separators=(',',':')))
    else:
        raise SystemExit('provide results directory or --test')
