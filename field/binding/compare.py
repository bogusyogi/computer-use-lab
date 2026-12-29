"""Cross five layouts with the locked case definitions. All proposals are inert."""
from collections import Counter,defaultdict
import hashlib
import sys
import json
from pathlib import Path
from solver import propose
from world import generate,EXPLICIT,LAYOUTS,CASES,VALID

BASE=Path(__file__).parent
POLICIES=('first_only','near','linked','conditional_near','conditional_linked','conditional_one_hint','declared')


def inspect(world,policy):
    if policy=='declared':
        candidate=world.declared()
        accepted=candidate is not None
    else:
        candidate=propose(world.intent,world.first,world.final,policy.removeprefix('conditional_'))
        accepted=candidate is not None and (not policy.startswith('conditional_') or world.conditional(candidate))
    expected=world.valid
    observed=world.adjudicate(candidate) if accepted else ('lost' if expected else 'held')
    return observed,candidate is not None and not accepted


def main(seed,trials):
    aggregate={k:Counter() for k in POLICIES}
    scenarios={k:defaultdict(Counter) for k in POLICIES}
    layouts={k:defaultdict(Counter) for k in POLICIES}
    evidence=[]
    for layout,case,index,w in generate(seed,trials):
        row=[]
        for p in POLICIES:
            outcome,denied=inspect(w,p)
            for d in aggregate[p],scenarios[p][case],layouts[p][layout]:
                d[outcome]+=1
                if denied:
                    d['refused_attempt']+=1
            row.append(outcome[0].upper()+('!' if denied else ''))
        evidence.append(''.join(row))
    expected=len(LAYOUTS)*len(CASES)*trials
    active=len(LAYOUTS)*len(VALID)*trials
    assert len(evidence)==expected
    checks={}
    for p,s in aggregate.items():
        assert sum(s[k] for k in ('wrong_object','invalid','held','right','lost'))==expected
        if p.startswith('conditional_') or p=='declared':
            checks[p+'_no_accept_error']=not (s['wrong_object'] or s['invalid'])
    checks['declared_positive']=aggregate['declared']['right']==active-len(LAYOUTS)*trials
    checks['all_explicit']=all(scenarios['conditional_linked'][k]['right']==len(LAYOUTS)*trials for k in EXPLICIT)
    checks['hidden_change_visible_as_failure']=scenarios['linked']['unobservable_change']['invalid']>0
    checks['stale_relation_visible_as_failure']=scenarios['linked']['stale_link']['wrong_object']>0
    checks['no_app_evidence']=scenarios['conditional_linked']['no_app_proof']['lost']==len(LAYOUTS)*trials
    return dict(seed=seed,trials=trials,n=expected,valid=active,criteria=checks,totals=aggregate,
                by_layout=layouts,by_case=scenarios,policies=POLICIES,layout_order=LAYOUTS,case_order=CASES,
                legend='Each string is one trial in layout/case/repeat order, one letter per policy. Right, Lost, Invalid, Wrong_object, Held. ! follows a refused candidate.',
                trials_detail=evidence)


if __name__=='__main__':
    smoke=sys.argv[1]=='smoke'
    if smoke:
        import random
        from world import build
        for l,c in [('list','normal'),('grid','unobservable_change'),('reflow','stale_link'),('toolbar','missing_links')]:
            w=build(random.Random(4),l,c)
            print(l,c,[inspect(w,p)[0] for p in POLICIES])
    else:
        assert len(sys.argv[1])==40
        print(json.dumps(main(int(sys.argv[1][:8],16),8),separators=(',',':')))
