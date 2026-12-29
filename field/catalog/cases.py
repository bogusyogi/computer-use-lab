"""The producer's deterministic inventory and independent oracle. No app discovery."""
import json
from pathlib import Path
import sys

ARMS=('fresh','startup','periodic','watch','journal','direct')
SIZES=(32,512)


def initial(size):
    caps=['paint','read','trim','text','text']
    return {i:(i,1,caps[i] if i<len(caps) else 'family'+str(i),1) for i in range(size)}


def active(items,op):
    return sorted([[i,rev] for i,rev,kind,visible in items.values() if kind==op and visible==1])


def timeline():
    def q(name,op,edits=(),late=(),gap=False,reboot=False):
        return dict(name=name,op=op,edits=list(edits),late=list(late),gap=gap,reboot=reboot)
    def put(i,v,op,show=1):return (i,v,op,show)
    def remove(i):return (i,0,'',0)
    yield q('cold','paint')
    yield q('known_pair','text')
    yield q('missing','merge')
    yield q('new','merge',[put(601,1,'merge')])
    yield q('new_duplicate','paint',[put(602,1,'paint')])
    yield q('hidden','paint',[put(602,2,'paint',2)])
    yield q('no_display','read',[put(1,2,'read',3)])
    yield q('replace','read',[put(1,3,'read')])
    yield q('remove','trim',[remove(2)])
    yield q('reinstall','trim',[put(2,2,'trim')])
    yield q('sibling_only','paint',[put(18,3,'family18')])
    yield q('lost_update','paint',[put(0,2,'paint')],gap=True)
    yield q('repeat_after_loss','paint')
    yield q('same_package_different_task','paint',[put(0,3,'draw')])
    yield q('moved','paint',[put(8,2,'paint')])
    yield q('late_duplicate','paint',late=[put(603,1,'paint')])
    yield q('duplicate_still','paint')
    yield q('duplicate_removed','paint',[remove(603)])
    yield q('late_revision','paint',late=[put(8,3,'paint')])
    yield q('new_version','paint')
    yield q('batch_beyond_journal','read',[put(i,4,'family'+str(i)) for i in range(20,28)]+[put(1,4,'read')])
    yield q('lost_remove','merge',[remove(601)],gap=True)
    yield q('missing_after_loss','merge')
    yield q('restart_publisher','trim',[put(2,3,'trim')],reboot=True)
    yield q('lost_competitor','trim',[put(607,1,'trim')],gap=True)
    yield q('duplicate_after_loss','trim')
    yield q('self_upgrade','trim',[put(2,4,'trim')])
    yield q('hidden_foreign','trim',[put(607,2,'trim',2)])
    yield q('late_remove','read',late=[remove(1)])
    yield q('absent_read','read')
    yield q('switch_focus','paint')
    yield q('changed_in_background','paint',[remove(8),put(8,4,'paint')])
    yield q('wrong_family','paint',[put(8,5,'print')],gap=True)
    yield q('replacement_same_slot','paint',[put(8,6,'paint')])
    yield q('clear_duplicate','text',[remove(4)])
    yield q('idle_query','text')


def apply(items,edits):
    for i,ver,op,show in edits:
        if show:items[i]=(i,ver,op,show)
        else:items.pop(i,None)


def oracle(size):
    items=initial(size)
    out=[]
    for step in timeline():
        apply(items,step['edits'])
        a=active(items,step['op'])
        apply(items,step['late'])
        b=active(items,step['op'])
        out.append([step,a,b])
    return out


if __name__=='__main__':
    data={str(n):oracle(n) for n in SIZES}
    assert all(len(v)==36 for v in data.values())
    assert data['32']==data['512']
    with Path(sys.argv[1]).open('x') as f:
        json.dump(data['32'],f,indent=1)
        f.write('\n')
