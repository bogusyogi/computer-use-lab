"""A map of a live application that is fed by events and loses some. python3 -B appmap.py OUTPUT COHORT REPEATS
The recipe is always "save doc-a". Before it runs, one or two things change and none, the last or an earlier event is lost.
guarded       reads a small mark from the live application before use. If it differs from the map, everything is listed again
              and the recipe resolved again. It acts only on one button, for the wanted document, with no dialog open.
trust_events  control: believes the map unless it can see a gap in the event numbers
relist        lists everything every time. Safe, and the cost to compare with
Handles and permissions are never stored. Only where a command was, and how to recognize it.
"""
import json,platform,sys,tempfile,time
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'durable')]
import shards
from harness import chromium
CHANGES=((),('tab',),('rename',),('replace',),('modal',),('layout',),('remove',),('twin',),('reload',),('tab','layout'),('layout','tab'),('tab','tab'),('layout','modal'),('twin','layout'),('reload','tab'))
LOSS=('none','last','earlier','all')
STOPS={'modal','remove','twin','rename','replace'}   # After any of these the recipe must not run.
class Map:
    def __init__(self,page):
        self.page,self.reads,self.nodes=page,0,0
        self.learn()
    def learn(self):
        v=self.page.evaluate('()=>list()')
        self.reads+=1
        self.nodes+=len(v['nodes'])
        self.mark={k:v[k] for k in ('life','serial','doc','modal')}
        self.seq=v['seq']
        self.saves=[n['path'] for n in v['nodes'] if n['tag']=='BUTTON' and n['name']=='Save']
        self.stale=False
    def event(self,e):
        """A hint. It can show that the map is old. It never makes the map right."""
        if e['life']!=self.mark['life'] or e['seq']!=self.seq+1:self.stale=True
        self.seq=e['seq']
        self.stale=True if e['kind'] else self.stale
def use(m,arm,want):
    page=m.page
    if arm=='relist' or m.stale:m.learn()
    if arm=='guarded':
        live=page.evaluate('()=>mark()')
        m.reads+=1
        if any(live[k]!=m.mark[k] for k in m.mark):m.learn()
    if m.mark['modal']:return 'dialog'
    if m.mark['doc']!=want:return 'other_document'
    if len(m.saves)!=1:return 'no_single_button'
    h=page.evaluate_handle('p=>at(p)',m.saves[0]).as_element()
    if not h:return 'gone'
    if arm!='trust_events' and not page.evaluate("([h,m])=>h.isConnected&&h.textContent==='Save'&&mark().serial===m.serial&&mark().life===m.life",[h,m.mark]):return 'changed'
    try:h.click(timeout=1000)
    except Exception as e:return type(e).__name__
    return 'pressed'
def main(out,cohort,repeats):
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-map-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,first,version):
        page=first.context.new_page()
        url=(HERE/'app.html').as_uri()
        for rep in range(int(repeats)):
            for changes in CHANGES:
                for loss in LOSS:
                    if loss=='earlier' and len(changes)<2 or loss!='none' and not changes:continue
                    for arm in ('guarded','trust_events','relist'):
                        page.goto(url)
                        m=Map(page)
                        base=(m.reads,m.nodes)
                        for i,c in enumerate(changes):
                            if c=='reload':
                                page.reload()
                                e=dict(seq=0,life=page.evaluate('()=>mark().life'),kind='reload')
                            else:
                                page.evaluate('k=>apply(k)',c)
                                e=page.evaluate('()=>events.at(-1)')
                            lost=loss=='all' or loss=='last' and i==len(changes)-1 or loss=='earlier' and i==0
                            if not lost:m.event(e)
                        # tab twice returns to the wanted document. A reload starts the application afresh.
                        after=changes[changes.index('reload')+1:] if 'reload' in changes else changes
                        possible=not STOPS&set(after) and after.count('tab')%2==0
                        t=time.monotonic()
                        said=use(m,arm,'doc-a')
                        ms=1000*(time.monotonic()-t)
                        saves=page.evaluate('()=>saves')
                        bad=[]
                        if any(x!='doc-a' for x in saves):bad.append('wrong_effect')
                        if saves and not possible and not bad:bad.append('should_have_stopped')
                        if len(saves)>1:bad.append('duplicate')
                        rows.append(dict(id=len(rows)+1,changes=list(changes),loss=loss,variant=arm,rep=rep,possible=possible,said=said,saves=saves,reads=m.reads-base[0],nodes=m.nodes-base[1],ms=round(ms,2),faults=bad,
                            result='failed' if bad else 'saved' if saves else 'abstained' if not possible else 'missed'))
    data=dict(cohort=cohort,browser=version,platform=platform.platform(),sources=dict(shards.sources(),**{'frontier/'+f:shards.sha(HERE/f) for f in ('appmap.py','app.html')}),rows=rows)
    Path(out).write_text(json.dumps(data))
    for k,v in sorted(Counter((r['variant'],r['loss'],r['result'],','.join(r['faults'])) for r in rows).items()):print(*k,v)
    for a in ('guarded','trust_events','relist'):
        x=[r for r in rows if r['variant']==a]
        print(a,'nodes read',sum(r['nodes'] for r in x),'median ms',sorted(r['ms'] for r in x)[len(x)//2])
if __name__=='__main__':main(*sys.argv[1:])
