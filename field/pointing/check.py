"""Reconcile raw decisions, check overlap and compare the costs of different mistakes."""
from collections import Counter
import hashlib
import json
import re
from sources import BASE,ROOT,load,tally

def read(name):
    return json.loads((BASE/(name+'.json')).read_text())

def losses(x):
    return {str(cost):x['wrong']*cost+x['extra_ask'] for cost in (1,5,20,100)}

def terms(r):
    return ' '.join(re.findall(r"[a-z0-9]+",r['said'].lower()))

def screen(r):
    return json.dumps(r['screen'],sort_keys=True)


def analyze():
    for line in (BASE/'frozen.sha256').read_text().splitlines():
        digest,path=line.split()
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest
    dev=[]
    details={}
    collisions=Counter()
    for stage in ['development','reserved']:
        vectors=read(stage)
        structure=read('relations-'+stage)
        ownership=read('ownership-'+stage)
        for name,item in vectors['sets'].items():
            rows,labels,stored,files=load(name)
            assert all(vectors['files'][k]==v for k,v in files.items())
            if stage=='development':
                dev.extend(rows)
            else:
                overlap={k:sum(fn(r) in {fn(q) for q in dev} for r in rows)
                         for k,fn in [('text',terms),('screen',screen)]}
            decision={k:[] for k in [*item['scores'],*structure[name]['scores']]}
            overrides={i:p for i,reason,old,p in structure[name]['changes']}
            for r,w,(uid,label,arms,l,v) in zip(rows,labels,item['rows'],strict=True):
                assert (r['id'],w)==(uid,label)
                for k,y in arms.items():
                    assert y=='ask' or y in [o['n'] for o in r['screen']]
                    decision[k].append(y)
                for k,prior in [('relations','current'),('relations_vectors','vectors'),('relations_confirmed','vector_confirmed')]:
                    decision[k].append(overrides.get(uid,arms[prior]))
            assert all(decision[k]==v for k,v in stored.items())
            baseline=decision['current']
            irrevers=[i for i,r in enumerate(rows) if r.get('undo') is False]
            summary={}
            for k,y in decision.items():
                got=tally(y,labels)
                src=item if k in item['scores'] else structure[name]
                assert src['scores'][k]==got
                sub=tally([y[i] for i in irrevers],[labels[i] for i in irrevers])
                assert src['undo_disabled'][k]==sub
                wins=[r['id'] for r,t,a,b in zip(rows,labels,baseline,y) if a!=t and b==t]
                lost=[r['id'] for r,t,a,b in zip(rows,labels,baseline,y) if a==t and b!=t]
                new_wrong=[r['id'] for r,t,a,b in zip(rows,labels,baseline,y) if b not in ('ask',t) and a in ('ask',t)]
                summary[k]=dict(cost=losses(got),no_undo_cost=losses(sub),wins=wins,losses=lost,new_wrong=new_wrong)
            details[name]=summary
            for arm,z in ownership[name]['last_job'].items():
                c=z['counts']
                assert sum(c.get(k,0) for k in ('question','model','report_change','report_answer','ignored'))==120
                assert len(z['proposals'])==c.get('report_change',0)
                collisions[arm]+=len(z['proposals'])
            if stage=='reserved':
                remaining=[r['id'] for r,t,b in zip(rows,labels,decision['relations_vectors']) if b not in ('ask',t)]
                object_mismatch=[r['id'] for i,(r,t,b) in enumerate(zip(rows,labels,decision['relations_vectors']))
                      if i in irrevers and b not in ('ask',t) and t!='ask'
                      and next(o['kind'] for o in r['screen'] if o['n']==t)=='button'
                      and next(o['kind'] for o in r['screen'] if o['n']==b)!='button']
    return dict(reserved_overlap=overlap,wrong_scope=collisions,remaining_wrong=remaining,
                non_button_instead_of_button=object_mismatch,details=details)

if __name__=='__main__':
    print(json.dumps(analyze(),separators=(',',':')))
