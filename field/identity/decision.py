"""Only a preflight in a caller. 'conditional' requires a receiver-side comparison."""
from dataclasses import fields
from observe import View
SHARED='session account document revision record operation permitted prompt stopped controller question qualified'.split()
ACCESS='pid born window window_birth tab tab_birth'.split()
INPUT='active_tab front control_lease'.split()
SCOPE={'document':SHARED,'addressed':SHARED+ACCESS,'foreground':SHARED+ACCESS+INPUT}
ALL=[f.name for f in fields(View)]


def agrees(pinned,now,names):
    return all(getattr(pinned,k) is not None and getattr(pinned,k)==getattr(now,k) for k in names)


def guard(pinned,current,route,omit=None):
    if route not in SCOPE or not pinned.permitted or not pinned.qualified or pinned.prompt or pinned.stopped:
        return False
    if route=='foreground' and (pinned.active_tab!=pinned.tab or pinned.front!=pinned.window):
        return False
    keys=SCOPE[route]
    return agrees(pinned,current,keys if omit is None else [k for k in keys if k!=omit])


def compare(pinned,last,now,route,delivery,changed):
    if now.stopped:
        # Host stop is outside OS event delivery, even for the weak comparisons.
        return dict.fromkeys(('window','poll','events','all_fields','scoped','conditional'),False)
    # Compare policies with no access to condition labels or expected outcomes.
    return dict(
        window=agrees(pinned,last,['pid','window']),
        poll=agrees(pinned,last,['pid','window','front','active_tab','path','record','operation','revision']),
        events=delivery!='gap' and (delivery=='silent' or not changed),
        all_fields=agrees(pinned,last,ALL),
        scoped=guard(pinned,last,route),
        conditional=guard(pinned,last,route) and guard(pinned,now,route))
