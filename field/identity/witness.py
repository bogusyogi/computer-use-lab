"""Where observations are identical but the expected decision differs, any
deterministic policy must either miss a hold or forgo the valid alternative."""
from dataclasses import replace
from collections import Counter, defaultdict
import json
from study import PLAN, DENY, flow, trace
from observe import View
from decision import ALL, guard, SCOPE


def signature(x,keys):
    return tuple(getattr(x,k) for k in keys)


def result():
    checks={}
    extra={'simultaneous_launch':('pid',replace(View(),pid=75)),
           'sibling_tab':('tab',replace(View(),tab='tab-B'))}
    for name,(field,other) in extra.items():
        checks[name]={}
        for r in PLAN['routes']:
            checks[name][r]={'guard':guard(View(),other,r),'omitted':guard(View(),other,r,field)}
            assert checks[name][r]==dict(guard=(r=='document'),omitted=True)
    summaries={}
    visible=['title','path','location','front','active_tab']
    for route in PLAN['routes']:
        groups=defaultdict(lambda:defaultdict(Counter))
        for events,cut in trace():
            pinned,last,end=flow(events,cut)
            want=all(route not in DENY[e] for e in events)
            for label,where,keys in [('visible_at_use',end,visible),('all_at_look',last,ALL),
                                     ('all_at_use',end,ALL),('scoped_at_use',end,SCOPE[route])]:
                # The independent stop flag is always available.
                groups[label][(end.stopped,signature(where,keys))][want]+=1
        summaries[route]={}
        for label,buckets in groups.items():
            lost=sum(c[True] for c in buckets.values() if c[False])
            ok=sum(c[True] for c in buckets.values())
            summaries[route][label]=dict(eligible=ok,unavoidably_held_when_zero_errors=lost,
                                         maximum_retained=ok-lost,
                                         mixed_observations=sum(bool(c[True] and c[False]) for c in buckets.values()))
        assert summaries[route]['scoped_at_use']['unavoidably_held_when_zero_errors']==0
    return dict(extra=checks,finite_world=summaries)


if __name__=='__main__':
    print(json.dumps(result(),indent=2))
