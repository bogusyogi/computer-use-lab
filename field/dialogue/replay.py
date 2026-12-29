"""Paired, teacher-forced turn replay. Do not synthesize downstream replies."""
from pathlib import Path
import json, subprocess, sys
from collections import Counter, defaultdict
from router import Binding, route

base = Path(__file__).parent
manifest = (base/'split.json').read_bytes()
assert subprocess.check_output([sys.executable,str(base/'freeze.py')]) == manifest
labels = json.loads((base.parent/'turns/labels.json').read_text())['turns']
side = sys.argv[1]
assert side in ('dev','test')
total = Counter()
arms = defaultdict(Counter)
events = []
for name,n,case,part in json.loads(manifest)['rows']:
    if part != side:
        continue
    row = json.loads((Path('results/final/journey')/name).read_text())['rows'][n]
    talk = row['talk']
    job = talk[0][1]['job']
    assert job and 'northwind notes' in talk[0][0].lower()
    assert [labels[t] for t,r in talk[:3]] == ['choose_report','approve_sales','approve_finance']
    first = talk[1][1]
    assert first['item']['id']=='r17'
    b = Binding(job,first['generation'],'r17','Northwind notes')
    opts = ('r17','r18')
    c = Counter(dialogues=1,turns=len(talk))
    # Preserve initial two obligations as passthrough. Check visible evidence separately.
    history = [r['speech'] for r in row['said']+[r for _,r in talk] if r.get('speech')]
    assert len(history)<=1
    if history:
        qs = [e['text'] for e in history[0] if e['text'].endswith('?')]
        assert len(qs)==3 and 'Which one' in qs[0] and 'Sales team' in qs[1] and 'Finance team' in qs[2]
        c['observed_prompt_sets']+=1
    else:
        c['unobserved_prompt_sets']+=1
    correction = route(talk[2][0],b,b,'pending',True,opts)
    c['correction_asks_due']+=1
    c['missed_required']+=int(correction.kind!='ask_approval_r18')
    c['wrong_correction']+=int(correction.kind=='ask_approval_r17')
    actual = talk[2][1]
    picked = actual['item']['id']
    c['saved_wrong_selection']+=int(picked!='r18')
    # Use the original selection even if the new correction would have changed it.
    b = Binding(job,actual['generation'],picked,b.document)
    phase = 'pending'
    trace = [correction.kind]
    for text,reply in talk[3:]:
        kind = labels[text]
        proposal = route(text,b,b,phase,True,opts)
        out = proposal.kind
        trace.append(out)
        c['wrong_job']+=int(proposal.binding is not None and proposal.binding.job!=job)
        if kind=='answer_finance':
            if phase=='accepted':
                expected = 'read_status'
                c['repeat']+=1
            elif picked!='r18':
                expected = 'ask_refresh'
                c['renewals_due']+=1
                c['missed_required']+=int(out!=expected)
            else:
                expected = 'validate'
                c['saved_document_asks']+=int(bool(reply.get('ask')))
                c['candidate_document_asks']+=int(out.startswith('ask'))
                c['retained_ok']+=int(reply.get('ok') and out=='validate')
                c['saved_ok']+=int(bool(reply.get('ok')))
                if reply.get('ok'):
                    phase='accepted'
        elif kind=='status':
            expected = 'read_status'
            c['status_requests']+=1
            c['saved_status_asks']+=int(bool(reply.get('ask')))
            c['candidate_status_asks']+=int(out.startswith('ask'))
        else:
            expected = {'cancel':'request_cancel','hush':'hush'}[kind]
        c['invalid_validation']+=int(out=='validate' and (expected!='validate' or proposal.binding!=b))
        c['routing_errors']+=int(out!=expected)
    events.append([name,n,trace])
    total.update(c)
    arms[name.rsplit('-',1)[0]].update(c)
assert total['dialogues']==144
passed = (not any(total[k] for k in ('missed_required','wrong_correction','wrong_job','invalid_validation','routing_errors'))
          and total['saved_ok']==total['retained_ok']
          and all(total['candidate_'+k]<total['saved_'+k] for k in ['document_asks','status_asks'] if side=='test' or total['saved_'+k]))
print(json.dumps(dict(side=side,passed=passed,total=total,arms=arms,events=events),sort_keys=True))
