"""Resume at the first selection and replay the remaining inputs through GuardedPlanner."""
from collections import Counter
import sys, json
from pathlib import Path
base=Path(__file__).parent
sys.path.insert(0,str(base.resolve().parents[1]/'journey'))
from callers import GuardedPlanner

def offline(event,args):
    if event.startswith(('socket.','urllib.')):
        raise AssertionError('offline only')
sys.addaudithook(offline)

class Ledger:
    def __init__(self,job,items):
        self.job=job
        self.items=items
        self.pick=None
        self.state='choose'
        self.gen=1
        self.events=[]
    def __call__(self,op,**a):
        assert a['job']==self.job
        if op=='status':
            return dict(ok=True,job=self.job,state=self.state,pick=self.pick,generation=self.gen,choices=self.items)
        self.events.append(op)
        if op=='choose':
            assert a['which']==(0 if self.pick is None else 'other')
            if self.pick is not None and a.get('generation')!=self.gen:
                return dict(ok=False,why='changed')
            self.pick=0 if self.pick is None else 1-self.pick
            self.gen+=1
            self.state='confirm'
            return dict(ok=True,generation=self.gen,item=self.items[self.pick])
        if op=='allow':
            assert self.state=='confirm' and self.pick==1 and a['generation']==self.gen and a['item']=='r18'
            self.state='ready'
        elif op=='cancel':
            self.state='cancelled'
        else:
            assert op=='hush'
        return dict(ok=True)

labels=json.loads((base.parent/'turns/labels.json').read_text())['turns']
results=dict(dev=Counter(),test=Counter())
for name,n,case,part in json.loads((base/'split.json').read_text())['rows']:
    talk=json.loads((Path('results/final/journey')/name).read_text())['rows'][n]['talk']
    c=results[part]
    job=talk[0][1]['job']
    ledger=Ledger(job,[dict(id='r17',by='Sales team'),dict(id='r18',by='Finance team')])
    agent=GuardedPlanner(ledger,dict(document='notes',site='fixture'))
    agent.job=job
    agent.make('choose',dict(which='first'))
    for text,_ in talk[2:]:
        kind=labels[text]
        before=len(ledger.events)
        reply=agent.hear(text)
        assert reply['ok'] and not reply.get('ask')
        if kind=='approve_finance':
            assert reply['item']['id']=='r18' and reply['generation']==3
            expected=['choose']
        elif kind=='answer_finance' and 'allow' in ledger.events[:before]:
            expected=[]
            c['repeat_read_only']+=1
        else:
            expected={'answer_finance':['allow'],'status':[],'hush':['hush'],'cancel':['cancel']}[kind]
        assert ledger.events[before:]==expected
        c[kind]+=1
    assert ledger.events.count('allow')<=1
    c['validations']+=ledger.events.count('allow')
    c['dialogues']+=1
    # Negative controls after the replay, with a new outstanding selection.
    ledger.state='confirm'
    ledger.gen+=1
    before=len(ledger.events)
    assert agent.hear('Yes, archive the finance one.').get('ask')
    assert len(ledger.events)==before
    assert agent.hear('No, the other one.').get('ask')
    assert len(ledger.events)==before
    c['stale_yes_and_correction_held']+=1
class Advance(Ledger):
    def __call__(self,op,**a):
        if op=='choose' and a['which']=='other':
            self.gen+=1
        return super().__call__(op,**a)

race=Advance('race',ledger.items)
client=GuardedPlanner(race,dict(document='notes',site='fixture'))
client.job='race'
client.make('choose',dict(which='first'))
assert client.hear('No, the other one.')==dict(ok=False,why='changed')
assert race.pick==0 and client.hear('Yes, archive the finance one.').get('ask')
assert 'allow' not in race.events
results['generation_changed_during_correction']='held'
print(json.dumps(results,indent=2))
