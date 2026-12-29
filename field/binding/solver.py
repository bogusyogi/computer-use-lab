"""Rank fixture tokens only. No code here can call a device or inspect hidden outcomes."""

def current(intent,view):
    return (view.active and (intent.tab,intent.epoch,intent.turn,intent.account)==
            (view.tab,view.epoch,view.turn,view.account))


def resolve(intent,view,mode):
    if not current(intent,view):
        return None
    items=[o for o in view.items if o.key==intent.record]
    if len(items)!=1:
        return None
    item=items[0]
    controls=[o for o in view.controls if o.visible and o.enabled and o.verb==intent.verb]
    if not controls:
        return None
    if mode=='near':
        distances=[((o.x-item.x)**2+(o.y-item.y)**2,o.key) for o in controls]
        best=min(x for x,k in distances)
        winners=[k for x,k in distances if x==best]
    elif mode=='linked':
        if len({o.group for o in view.items})!=len(view.items):
            return None
        winners=[]
        for b in controls:
            signals=[]
            if b.relation is not None:
                signals.append(b.relation==item.key)
            if b.group is not None:
                signals.append(b.group==item.group)
            if any(signals) and not all(signals):
                return None
            if signals and all(signals):
                winners.append(b.key)
    else:
        raise ValueError(mode)
    return winners[0] if len(winners)==1 else None


def propose(intent,first,final,policy):
    """The same token must survive a final look. A moved coordinate alone is not identity."""
    if policy=='first_only':
        return resolve(intent,first,'linked')
    modes=('linked','near') if policy=='one_hint' else (policy,)
    if not current(intent,final):
        return None
    for mode in modes:
        proposal=resolve(intent,first,mode)
        if proposal is not None:
            return proposal if proposal==resolve(intent,final,mode) else None
    return None
