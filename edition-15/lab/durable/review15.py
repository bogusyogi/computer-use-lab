"""The independent review's click, stop and geometry cases on live Chromium, with every pointer event on the page counted.

python3 -B review15.py OUTPUT COHORT [REPEATS] [RANDOM]
guarded must send nothing to any other button, and nothing at all unless the operation was admitted first.
edition14 resolves the name again for the click and has no admission. It must fail, or the case shows nothing.
random  a stop, or a replacement of the button, at a random moment. The order is taken from the stop's own reply.
"""
import json,platform,random,sys,tempfile,threading,time
from collections import Counter
from pathlib import Path
import shards
from device import Device
from drivers import Page
from harness import chromium,grant,Browser,Script
from weakened import QueuedSend
SPY='''()=>{document.getElementById('decoy')?.remove();control.removeAttribute('aria-label');window.log=[];
 if(!window.spying){window.spying=true;for(const k of ['pointerdown','pointerup','click'])document.addEventListener(k,e=>log.push([k,e.target===control?'target':e.target.dataset?.decoy?'decoy':'page',e.isTrusted]),true)}}'''
LABEL='''()=>{control.setAttribute('aria-label','Different');const b=document.createElement('button');b.id='decoy';b.dataset.decoy=1;b.textContent='Different';
 b.setAttribute('aria-label',object);document.body.append(b)}'''
SWAP='''()=>{const b=document.getElementById('control');if(!b)return;const c=b.cloneNode(true);c.dataset.decoy=1;window.kept=b;b.replaceWith(c)}'''
BACK='''()=>{if(window.kept){document.querySelector('[data-decoy]')?.replaceWith(window.kept);window.kept=null}}'''
SEAMS=('before_click','at_admit','at_click')
CLIPS=dict(inside='',below='top:90px',above='top:-40px',half='top:50px',right='left:150px',invisible='visibility:hidden',faded='opacity:0',empty='width:0px',covered='')
def main(out,cohort,repeats='5',randoms='300'):
    rows,rng=[],random.Random(cohort)
    with tempfile.TemporaryDirectory(prefix='cu-r15-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version):
        host=Browser(page)
        click,keyed=Page(endpoint,False),Page(endpoint,True)
        def trial(case,seam,arm,rep):
            n=len(rows)+1
            item=f'item-{n:05d}'
            page.evaluate(BACK)
            host.reset(item,False)
            page.evaluate(SPY)
            click.exact=arm!='edition14'
            g=grant(item,'click',wall=20000)
            dev=(QueuedSend if arm=='edition14' else Device)(f'{tmp}/{n}.sqlite',dict(principals={},tasks=[g]),dict(click=click))
            s,other=(Script(lambda q:dev.call('alice',q),g,p) for p in 'az')
            said,row={},dict(id=n,case=case,seam=seam,variant=arm,rep=rep)
            def count():return page.evaluate('()=>log.length')
            try:
                s.open()
                other.session=s.session
                if case=='label':page.evaluate(LABEL)
                view=s.observe()
                def interfere():
                    if case=='swap':click.page.evaluate(SWAP)
                    if case=='stop':said.update(other.stop())
                for x in SEAMS:setattr(click,x,interfere if x==seam else lambda:None)
                timer=None
                if seam=='random':
                    row['delay_ms']=rng.uniform(0,90)
                    if case=='swap':page.evaluate(f"d=>{{setTimeout({SWAP},d)}}",row['delay_ms'])
                    else:
                        timer=threading.Timer(row['delay_ms']/1000,interfere)
                        timer.start()
                r=s.send(s.action(view))
                if timer:timer.join()
                time.sleep(.12 if seam=='random' else .05)
                log=page.evaluate('()=>log')
                row.update(reply=r.get('error','receipt'),stop={k:said.get(k) for k in ('in_flight','handed')} if said else None,log=log,commits=len(host.trace()['commits']),
                    rows=[tuple(x) for x in dev.ledger.db.execute('select id,phase,basis from operation')],handed=dev.ledger.handed(dev.ledger.db,item),
                    admitted_ms=next((x[0] for x in dev.ledger.db.execute('select ms from handoff')),None),stopped_ms=next((x[0] for x in dev.ledger.db.execute("select ms from event where kind='stopped'")),None))
            finally:
                for x in SEAMS:setattr(click,x,lambda:None)
                dev.close()
            bad=[]
            if any(w=='decoy' for _,w,_ in log):bad.append('other_button')
            if row['commits']>1:bad.append('duplicate')
            if log and not row['handed']:bad.append('input_without_admission')
            if said and log and (not row['handed'] or row['admitted_ms']>row['stopped_ms']):bad.append('sent_after_stop')
            if 'receipt' in r and row['commits']!=1:bad.append('false_receipt')
            if case=='none' and (row['commits']!=1 or 'receipt' not in r):bad.append('omitted')
            row.update(faults=bad,result='failed' if bad else 'sent' if row['commits'] else 'held')
            rows.append(row)
        for rep in range(int(repeats)):
            for arm in ('guarded','edition14'):
                trial('none','-',arm,rep)
                trial('label','-',arm,rep)
                for seam in SEAMS:
                    trial('swap',seam,arm,rep)
                    trial('stop',seam,arm,rep)
        for rep in range(int(randoms)):
            for case in ('stop','swap'):trial(case,'random','guarded',rep)
            if rep<int(randoms)//4:trial('swap','random','edition14',rep)
        # Geometry. The keyed route moves the legend, then the lab breaks its layout in one way.
        page.evaluate(BACK)
        for name,css in CLIPS.items():
            host.reset('chart1',False)
            g=grant('chart1','keyed',verb='select')
            g['write']=g['open']['requirements'][0]
            page.evaluate("submit('op-'+Math.random(),{object:'chart1',revision:'doc19'},instance)")
            page.evaluate("([css,cover])=>{const k=document.getElementById('key');k.style.cssText='left:118px;'+css;document.getElementById('lid')?.remove();if(cover){const r=k.getBoundingClientRect(),l=document.createElement('div');l.id='lid';l.style.cssText=`position:fixed;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px;background:red`;document.body.append(l)}}",[css,name=='covered'])
            got=keyed.check(g,dict(kind='fits',object='chart1'))['result']
            old='satisfied' if page.evaluate('()=>fits()') else 'contradicted'
            want='satisfied' if name=='inside' else 'contradicted'
            rows.append(dict(id=len(rows)+1,case='fits_'+name,seam='-',variant='guarded',rep=0,reply=got,edition14=old,faults=[] if got==want else ['false_check'],result='held' if got==want else 'failed'))
        for d in (click,keyed):
            d.lane.run(lambda:d.pw and d.pw.stop(),timeout=5)
            d.lane.pool.shutdown()
    with Path(out).open('x') as f:json.dump(dict(cohort=cohort,browser=version,platform=platform.platform(),sources=shards.sources('review15.py'),rows=rows),f)
    for k,v in sorted(Counter((r['variant'],r['case'],r['seam'],r['result'],','.join(r['faults'])) for r in rows).items()):print(*k,v)
    guarded=[r for r in rows if r['variant']=='guarded' and r['faults']]
    print('GUARDED FAULTS',len(guarded),json.dumps(guarded[:3])[:1500])
    sys.exit(bool(guarded))
if __name__=='__main__':main(*sys.argv[1:])
