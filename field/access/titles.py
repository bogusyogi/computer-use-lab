"""Longer independent readings of tab, document and button identity. No active operations."""
import json
from pathlib import Path
import sys
import time
from diagnostic import HERE,isolated,require_private
from join import Fixture
from provider import TITLE
from joined import Local
from collections import Counter,defaultdict

EDITS=('steady','row','name','remount','remove','switch','navigation')
TIMES=(500,1800,4000)


def block(python,pos,out):
    from system import Observer,GLib,Incomplete
    r=Observer()
    twin=Local(python,pos)
    try:
        with out.open('x') as f:
            for c in EDITS:
                before=twin.call('start')
                assert before['shared']
                limit=time.monotonic()+5
                while True:
                    try:
                        first=r.read()
                        if (first.observed['doc']=='left' and first.observed['selected']==pos and
                            first.observed['focus']==['editor'] and first.observed['count']==1):break
                    except (GLib.Error,Incomplete):pass
                    if time.monotonic()>limit:raise RuntimeError('initial identity')
                    time.sleep(.04)
                r.flush()
                change=twin.call('edit',c)
                assert change['shared']
                start=time.monotonic_ns()
                for t in TIMES:
                    delay=start+t*1000000-time.monotonic_ns()
                    if delay>0:time.sleep(delay/1e9)
                    data=dict(case=c,order=pos,ms=t,version=before['chromium'])
                    try:
                        now=r.read(require_titles=False)
                        frame,body,bar,_=r.locate()
                        names=[r.name(x) for x in r.children(bar) if r.role(x)=='page tab']
                        caption=r.name(now.tab)
                        same=first.tab==now.tab and first.frame==frame==now.frame and first.doc==now.doc
                        v=now.observed
                        scope=(same and v['selected']==pos and v['doc']=='left' and v['show'] and v['front']
                               and first.field==now.field and v['focus']==['editor'])
                        if not scope:decision='changed scope'
                        elif v['count']!=1 or not (v['press'] and v['enabled']):decision='no matching button'
                        else:decision='same target'
                        strict=decision if names.count(TITLE)==2 else 'unknown'
                        data.update(same_tab=first.tab==now.tab,same_doc=first.doc==now.doc,seen=v,
                            strict=strict,identity=decision,same_button=first.item==now.item,
                            title_matches=names.count(TITLE),selected_exact=caption==TITLE,
                            memory_detail='Memory usage' in caption)
                    except (GLib.Error,Incomplete):
                        data.update(strict='unknown',identity='unknown')
                    data['elapsed_us']=(time.monotonic_ns()-start)//1000
                    data.update(web=twin.call('inspect'),events=len(r.flush()))
                    print(json.dumps(data,sort_keys=True,separators=(',',':')),file=f,flush=True)
    finally:twin.close()


def report(dest):
    groups=defaultdict(Counter)
    for order in range(2):
        rows=map(json.loads,(dest/f'view{order}.jsonl').read_text().splitlines())
        for (key,ms),r in zip([(c,t) for c in EDITS for t in TIMES],rows,strict=True):
            assert (key,ms,order)==(r['case'],r['ms'],r['order'])
            assert r['elapsed_us']>=ms*1000
            observed=r['web']
            assert observed['dom']==(None if key=='remove' else
                    ['west' if key=='row' else 'north','Details' if key=='name' else 'Preview',None,True])
            want=('changed scope' if key in ('switch','navigation') else
                  'no matching button' if key in ('row','name','remove') else 'same target')
            for g in ('total',str(ms),key):
                c=groups[g]
                c.update(n=1,memory=r.get('memory_detail',False),caption_changed=r.get('selected_exact') is False,
                         correctly_excluded=want=='changed scope' and r['identity']==want,
                         new_button=key=='remount' and r.get('same_button') is False)
                for arm in ('strict','identity'):
                    c[arm+'_exact']+=r[arm]==want
                    c[arm+'_unknown']+=r[arm]=='unknown'
                    c[arm+'_wrong_match']+=r[arm]=='same target' and want!='same target'
    assert groups['total']['n']==42
    return groups


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    if sys.argv[1]=='block':
        require_private()
        block(sys.argv[2],int(sys.argv[3]),Path(sys.argv[4]))
    elif sys.argv[1]=='--check':
        print(json.dumps(report(Path(sys.argv[2])),sort_keys=True,indent=1))
    else:
        folder=Path(sys.argv[1]).resolve()
        if HERE.parents[1] not in folder.parents:raise ValueError('lab folder required')
        folder.mkdir()
        for pos in range(2):
            isolated(['/usr/bin/python3','-B',__file__,'block',sys.executable,str(pos),
                      str(folder/f'view{pos}.jsonl')],seconds=180)
