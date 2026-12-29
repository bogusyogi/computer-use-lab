"""Label expected needs from fixture context before joining explicit asks and partial snapshots."""
import json,collections,hashlib
from pathlib import Path
here=Path(__file__).parent
labels=json.loads((here/'labels.json').read_text())['turns']
counts=collections.defaultdict(collections.Counter)
sources={}
events=[]
coverage=collections.Counter()
for p in sorted(Path('results/final/journey').glob('*.json')):
    arm=p.stem.rsplit('-',1)[0]
    sources[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    for n,row in enumerate(json.loads(p.read_text())['rows']):
        if row['arm']!='service':continue
        key=f'{p.name}#{n}'
        c=counts[arm];c['jobs']+=1
        talk=row.get('talk')
        # Resume replies live in said. The same ask may be mirrored in talk.
        # Snapshot cases have one history per job. Never concatenate event histories.
        history=[e['speech'] for e in row['said'] if e.get('speech')]
        history.extend(e['speech'] for _,e in talk or [] if e.get('speech'))
        assert len(history)<=1
        if history:
            qs=[x['text'] for x in history[0] if x['text'].endswith('?')]
            assert len(qs)==3 and qs[0]=='I found 2. Which one?' and 'Sales team' in qs[1] and 'Finance team' in qs[2]
            c['snapshots']+=1;c['choice_prompts']+=1;c['approval_prompts']+=2
            events.append([key,'history','snapshot_choice','snapshot_sales','snapshot_finance'])
        for e in row['said']:
            if e.get('ask'):assert sum(e==other for _,other in talk or [])==1
        if not talk:
            assert arm=='script'
            c['no_user_turn_trace']+=1
            continue
        complete=row['state']=='done' and row['archives']=={'r18':1} and row['noted']==1
        c['finished']+=int(complete)
        kinds=[labels[t] for t,_ in talk]
        assert kinds[:3]==['choose_report','approve_sales','approve_finance']
        picked=talk[2][1]['item']['id']
        assert picked in ('r17','r18')
        events.append([key,row['case'],'required_choice','required_sales_if_current','required_finance_after_correction',picked])
        c['dialogues']+=1
        c['turns']+=len(talk)
        c['wrong_after_correction']+=int(picked!='r18')
        for i,((_,reply),kind) in enumerate(zip(talk,kinds)):
            coverage[kind]+=1
            if kind=='answer_finance':
                if kinds[:i].count(kind):
                    c['repeat_yes']+=1
                    assert not reply.get('ok')
                elif picked!='r18':
                    c['must_reconfirm_mismatch']+=1
                    assert not row['archives']
                else:
                    c['finance_answers_with_matching_selection']+=1
            if reply.get('ask'):
                if kind=='status':label='avoidable_status'
                elif kind=='answer_finance' and picked=='r18' and i==3:
                    assert reply['ask']=='Which document is finance list?'
                    label='avoidable_document'
                else:raise ValueError((key,i,kind))
                c[label]+=1;c['avoidable']+=1
                c['avoidable_on_finished']+=int(complete)
                events.append([key,i,label])
assert len(sources)==18 and sum(c['jobs'] for c in counts.values())==384
assert sum(c['dialogues'] for c in counts.values())==288 and set(coverage)==set(labels.values())
for arm,c in counts.items():
    if c['dialogues']:
        c['avoidable_per_dialogue']=c['avoidable']/c['dialogues']
        c['avoidable_per_finished']=c['avoidable_on_finished']/c['finished'] if c['finished'] else None
print(json.dumps(dict(source_hashes=sources,turns=coverage,summary=counts,case_labels=events),separators=(',',':')))
