"""Supplement the original per-turn ledger with family counts and binding distinctions."""
import json
from pathlib import Path
import sys
from evaluate import prepare, stats

result=json.loads(Path(sys.argv[1]).read_text())
keys=prepare(result['set'])
assert result['numbers']==list(range(1,73))
report={}
for name,events in result['events'].items():
    assert len(events)==len(keys)
    assert stats(events)==result['all'][name]
    cross=[]
    wrong=[]
    unnecessary_reads=[]
    for i, ((family,context,expected,_), event) in enumerate(zip(keys,events),1):
        if context=='rebound' and expected=='ask' and any(
                op in ('allow','choose') and args.get('job')=='B' for op,args in event['calls']):
            cross.append(i)
        if event['flags'].get('detour'):
            wrong.append(i)
        if event['flags'].get('lookup') and (expected in ('ignore','hush','cancel','take_back') or
                                             event['got'] in ('invalid','unavailable','ignore')):
            unnecessary_reads.append(i)
    report[name] = dict(
        wrong_job_from_previous_question=cross, false_detours=wrong,
        potentially_unnecessary_lookups=unnecessary_reads,
        missed_or_unresolved_questions=[i for i,e in enumerate(events,1)
                                         if e['flags'].get('ask_due') and not e['flags'].get('ask_ok')],
        families={k:stats([ev for row,ev in zip(keys,events) if row[0]==k])
                  for k in sorted(set(row[0] for row in keys))})
if 'Contextual' in report:
    a=result['all']['GuardedPlanner']
    b=result['all']['Contextual']
    report['predeclared_checks']={
        'no_detour':not b.get('detour'),
        'no_missed_resolved':not b.get('missed_ask'),
        'no_more_fallback':b.get('fallback',0)<=a.get('fallback',0),
        'no_lost_status':all(not e['flags'].get('status_ok') or f['flags'].get('status_ok')
                             for e,f in zip(result['events']['GuardedPlanner'],result['events']['Contextual'])),
        'no_more_extra':b.get('extra_ask',0)<=a.get('extra_ask',0),
        'more_exact':b.get('exact',0)>a.get('exact',0)}
print(json.dumps(report,separators=(',',':')))
