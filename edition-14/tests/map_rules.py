"""Device-only checks for a passive structural index. No UI actions here."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Branch:
    provider: str
    path: str
    label: str
    children: tuple
    coverage: str = 'complete'

def locate(records,root,label,limit):
    """A frontier that requires interaction is a hole. Never trigger expansion."""
    queue=[root]
    seen=set()
    holes=set()
    hits=[]
    while queue:
        key=queue.pop()
        if key in seen:
            continue
        if len(seen)>=limit:
            holes.add('budget')
            break
        seen.add(key)
        node=records.get(key)
        if not node or (node.provider,node.path)!=key:
            holes.add('unreadable')
            continue
        if node.label==label:hits.append(key)
        if node.coverage!='complete':
            holes.add(node.coverage)
        queue.extend(node.children)
    status='ambiguous' if len(hits)>1 else 'unknown' if holes else 'unique' if hits else 'absent'
    return status,hits,holes

def command_ok(expected,live,*,argument_type,enabled,transition_pending):
    """A necessary match only. Live scope includes recipient and process generation."""
    fields=('authority','owner','birth','window','document','revision','group','action','parameter')
    return (not transition_pending and enabled is True and
            all(k in expected and k in live and live[k]==expected[k] for k in fields)
            and all(expected[k] not in (None,'') for k in fields if k!='parameter')
            and live['parameter']==argument_type)

