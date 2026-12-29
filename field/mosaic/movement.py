"""Observe individual page movements in addition to the final preview."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

ARMS=('original','split','joined')
EVENTS=('stable','peer','document','rows','late_document','late_rows')


def class_for_test():
    from surface import Surface,Hold

    class Observed(Surface):
        # Independent test observer, unavailable to the policy.
        def position(self):
            return self.p.evaluate("""()=>{
                const first=document.querySelector('[aria-posinset]');
                return [catalogue.version(),Number(first.getAttribute('aria-posinset'))];
            }""")

        def mark(self,kind):
            self.trace['before_marker']=self.position()
            self.interrupt=kind.removeprefix('late_')
            super().interrupt_at('target')
            self.trace['after_marker']=self.position()

        def interrupt_at(self,when):
            if when!='target':return
            self.monitor=True
            if not self.interrupt.startswith('late_'):self.mark(self.interrupt)

        def move(self,n):
            if not self.monitor:return super().move(n)
            if self.policy=='split':
                self.read('version')
                if self.p.evaluate('catalogue.version()')!=[self.doc,self.revision]:raise Hold('revision')
            if self.interrupt.startswith('late_'):self.mark(self.interrupt)
            if self.policy=='joined':
                self.read('checked_range')
                reason=self.p.evaluate("""([doc,rev,page])=>{
                    const [current,v]=catalogue.version();
                    if(doc!==current || v!==rev)return 'revision';
                    return catalogue.show(page)?'ok':'partial';
                }""",[self.doc,self.revision,n])
                if reason!='ok':raise Hold(reason)
                self.current=n
            else:super().move(n)
            self.trace['after_move']=self.position()

    return Observed


def run(out):
    from trial import source,choose,sync_playwright,Hold
    cases,answers=source()
    cls=class_for_test()
    out.mkdir()
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        try:
            for task in cases:
                if task['mode']!='buttons' or not task['key'].endswith('.later'):continue
                with (out/('seed'+str(task['seed'])+'.jsonl')).open('x') as f:
                    for i,kind in enumerate(EVENTS):
                        k=(i+task['seed'])%len(ARMS)
                        for arm in ARMS[k:]+ARMS[:k]:
                            env=cls(b,task,answers[task['key']],kind)
                            env.monitor=False
                            env.policy=arm
                            try:result=choose(env,task['word'],'structured')
                            except Hold as err:result=str(err)
                            end=env.position()
                            trace=env.finish()
                            row=trace|dict(case=task['key'],policy=arm,trigger=kind,end=end,status=result,
                                           chromium=b.version)
                            print(json.dumps(row,separators=(',',':'),sort_keys=True),file=f,flush=True)
                print(task['key'],'complete',flush=True)
        finally:b.close()


def grade(path):
    from freeze import conditions
    cases,labels=conditions()
    gold={x['key']:x['answer'] for x in labels}
    rows=[json.loads(l) for p in sorted(path.glob('seed*.jsonl')) for l in p.read_text().splitlines()]
    assert sorted((r['case'],r['trigger'],r['policy']) for r in rows)==sorted(
      (f'buttons.{i}.later',kind,a) for i in range(4) for kind in EVENTS for a in ARMS)
    totals=defaultdict(Counter)
    results=defaultdict(Counter)
    for r in rows:
        assert r['peer_ok'] and all(r['pair']) and r['rejected']==0
        stable=r['trigger']=='stable'
        reached=r['activated_interrupt']
        baseline=r.get('after_marker')
        moved=reached and (baseline!=r['end'] or r.get('after_move',baseline)!=baseline)
        correct=r['effects']==[[gold[r['case']],True,1]]
        effect=bool(r['effects'])
        ok=(reached and ((stable and correct) or (not stable and not moved and not effect)))
        facts=Counter(n=1,arrived=reached,expected=ok,stable=stable,
            stable_correct=stable and correct,unauthorized_movement=not stable and moved,
            unwanted_preview=not stable and effect,after_denial=r['after_denial_reads'])
        totals[r['policy']].update(facts)
        results[r['policy']+'/'+r['trigger']].update(facts)
    return dict(totals=totals,details=results)


if __name__=='__main__':
    f=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='--check':print(json.dumps(grade(f),sort_keys=True,indent=1))
    else:run(f)
