"""Use another author's task text as competing turns. No simulated playback."""
import csv
from collections import Counter
from dataclasses import replace
from pathlib import Path
import sys
import re
import json
from turn import Origin,Turns
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pointing'))
from sources import ROOT, load, offline
from ownership import collision,hints
from fixture import run
from contextual import Contextual
from evaluate import readout

SCREEN=Origin('same voice','screen','main','tab1',8,4)
REPORT=Origin('same voice','report','main','tab2',8,4)


def route(words,source,current,clock=6,cancel=False):
    turns=Turns()
    ticket=turns.begin(source,1,10)
    if cancel:
        turns.cancel(ticket)
    decision=turns.finish(ticket,current,clock)
    if decision=='report':
        d,reply=run(Contextual,'sales',words)
        return 'report',readout(d,reply)
    if decision=='screen':
        # A handoff to a resolver. No target or action is inferred from the channel.
        return 'screen','forward_to_resolver'
    return decision,None


def contrasts():
    text='No, the other one.'
    cases=[
        ('report',[REPORT],[REPORT],6,False,'report'),
        ('screen',[SCREEN],[SCREEN],6,False,'screen'),
        ('missing',[],[],6,False,'ask_scope'),
        ('tab_change',[SCREEN],[replace(SCREEN,surface='tab3')],6,False,'ask_scope'),
        ('new_job',[REPORT],[replace(REPORT,revision=9)],6,False,'ask_scope'),
        ('new_prompt',[REPORT],[replace(REPORT,question=6)],6,False,'ask_scope'),
        ('competing',[REPORT,SCREEN],[REPORT,SCREEN],6,False,'ask_scope'),
        ('late_competitor',[REPORT],[REPORT,SCREEN],6,False,'ask_scope'),
        ('cancelled',[REPORT],[REPORT],6,True,'stale'),
        ('expired',[SCREEN],[SCREEN],11,False,'stale'),
        ('incorrect_provider',[REPORT],[REPORT],6,False,'screen')]
    out={}
    for k,b,e,now,c,expected in cases:
        domain,answer=route(text,b,e,now,c)
        out[k]=[expected,domain,answer]
        assert (expected==domain)==(k!='incorrect_provider')
    assert out['report'][-1]=='pick_finance'
    return out


def words(text):
    return ' '.join(re.findall(r'[a-z0-9]+',text.lower()))


def main():
    sys.addaudithook(offline)
    data=[]
    for i,screen,hist,text,clues in csv.reader((ROOT/'requests/train/clues-new.tsv').open(),
                                              delimiter='\t',quoting=csv.QUOTE_NONE):
        data.append(dict(id=i,said=text,category=json.loads(clues)[0][0] if json.loads(clues) else 'none'))
    assert len(data)==len({r['id'] for r in data})==500
    public=[r for name in ('point','point2','point3') for r in load(name)[0]]
    old={r['said'] for r in public}
    normalized={words(s) for s in old}
    if '--smoke' in sys.argv:
        print(contrasts()['report'],contrasts()['incorrect_provider'])
        print(collision(data[:4])['Contextual'])
        return
    receipts=dict(previous_rows=len(public),additional_rows=len(data),
                  overlap_exact=sum(r['said'] in old for r in data),
                  overlap_normalized=sum(words(r['said']) in normalized for r in data),
                  distinct_normalized_phrasings=len({words(r['said']) for r in data+public}),
                  last_job=collision(data),keywords=hints(data,'screen'),contrasts=contrasts())
    # The origin is synthetic, so each condition remains one distinct policy test.
    for key,b,e in [('bound',[SCREEN],[SCREEN]),('competing',[SCREEN,REPORT],[SCREEN,REPORT]),
                    ('bad_origin',[REPORT],[REPORT])]:
        counts=Counter()
        bad=[]
        for row in data+public:
            domain,result=route(row['said'],b,e)
            counts[domain]+=1
            if domain=='report' and result not in ('unavailable','ignore','ask','status'):
                bad.append(row['id'])
        receipts[key]=dict(domains=counts,report_changes=bad)
    print(json.dumps(receipts,indent=2))


if __name__=='__main__':
    main()
