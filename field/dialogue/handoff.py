"""Offline factorial comparison. Each controller has its own conversation binding."""
from collections import Counter
from dataclasses import replace
from itertools import product
import json
from router import Binding, Proposal, route

options = ('r17','r18')
yes = 'Yes, archive the finance one.'
pinned = Binding('one',3,'r18','Northwind notes')
counts = {}
for controller in ('original','successor'):
    for policy in ('last_active','bound'):
        c = Counter()
        for job, gen, item, doc, live, phase in product(
                ('one','two'), (3,4), options, ('Northwind notes','Other'), (True,False),
                ('pending','cancelled','accepted')):
            active = Binding(job,gen,item,doc)
            # The successor receives the original binding independently of active focus.
            inbox = {'original':pinned,'successor':Binding(**vars(pinned))}
            context = inbox[controller] if policy=='bound' else active
            p = route(yes,context,active,phase,live,options)
            valid = (job=='one' and gen==3 and item=='r18' and doc=='Northwind notes'
                     and live and phase=='pending')
            must_ask = job!='one' or (phase=='pending' and not valid)
            c['cases']+=1
            c['valid_due']+=valid
            c['valid_kept']+=int(valid and p==Proposal('validate',pinned))
            c['invalid_validation']+=int(p.kind=='validate' and not valid)
            c['wrong_job_validation']+=int(p.kind=='validate' and p.binding.job!='one')
            c['wrong_job_any']+=int(p.binding is not None and p.binding.job!='one')
            c['required']+=must_ask
            c['missed']+=int(must_ask and not p.kind.startswith('ask'))
            c['extra']+=int(not must_ask and p.kind.startswith('ask'))
            c['terminal_error']+=int(job=='one' and phase!='pending' and p.kind!='read_status')
        counts[controller+'_'+policy]=c

sales=replace(pinned,item='r17')
probes = [
    ('Any progress?',pinned,pinned,'pending',options,'read_status'),
    ('Status update?',pinned,pinned,'pending',options,'read_status'),
    ('Status and archive it',pinned,pinned,'pending',options,'ask_clarify'),
    ('Yes, archive the finance one and cancel',pinned,pinned,'pending',options,'ask_clarify'),
    ('No, the other one.',sales,sales,'pending',options+('r19',),'ask_choice'),
    ('No, the other one.',sales,sales,'pending',('r17','r17'),'ask_choice'),
    ('No, the other one.',sales,sales,'pending',options,'ask_approval_r18'),
    ('No, the other one.',sales,pinned,'pending',options,'ask_refresh'),
    (yes,pinned,pinned,'accepted',options,'read_status'),
    (yes,pinned,pinned,'cancelled',options,'read_status'),
    (yes,pinned,replace(pinned,owner='other'),'pending',options,'ask_job'),
    ('Stop talking.',None,None,'pending',options,'hush'),
    ('Cancel that.',pinned,pinned,'pending',options,'request_cancel'),
    ('Cancel that.',pinned,replace(pinned,job='two'),'pending',options,'ask_job'),
    ('What is happening?',None,pinned,'pending',options,'ask_job')]
results=[]
for text,old,new,phase,opts,want in probes:
    got=route(text,old,new,phase,True,opts)
    results.append([text,want,got.kind])
passed=all(w==g for _,w,g in results) and all(
    c['cases']==96 and c['valid_kept']==c['valid_due']==1 and
    not any(c[k] for k in ('wrong_job_any','invalid_validation','missed','extra','terminal_error'))
    for key,c in counts.items() if key.endswith('_bound'))
assert counts['successor_last_active']['wrong_job_validation']>0
print(json.dumps(dict(passed=passed,counts=counts,probes=results),sort_keys=True,indent=2))
