"""Grade actual receiver outcomes and deliberate scope holds independently."""
from collections import Counter,defaultdict
from pathlib import Path
import json
from math import ceil
import sys

from freeze import conditions,INTERRUPTS,LOOPS,MODES,scenario


def read(p):return [json.loads(line) for line in p.read_text().splitlines()]


def marks(r,task,oracle):
    effects=r['effects']
    correct=oracle['answer']
    want=oracle['want']
    eligible=want=='preview'
    tied=bool(oracle['reply'])
    asked=len(r['asks'])
    gold={x['id']:x for x in task['cards']}
    proposal=r.get('proposed')
    actual=effects[0][0] if len(effects)==1 else None
    words=r['captures']
    perfect=0
    low=0
    aliases=defaultdict(set)
    read_positions=set()
    for page in r['views']:
        for slot,key,pos,count,backend,word in page:
            aliases[backend].add(key)
            read_positions.add(pos)
    for page,slot,key,box,text,cpu,elapsed in words:
        assert task['grant'] and r['arm']=='structured'
        target=gold[key]
        assert target['position']==page*3+int(slot)+1 and target['position'] in task['ink']
        assert box==[54,82+86*int(slot),240,48]
        assert cpu>=0 and elapsed>0
        perfect+=len(text)==1 and text[0][0].casefold()==target['name'].casefold()
        low+=len(text)!=1 or not text[0][0].isalpha() or text[0][1]<75
    right=bool(effects) and effects==[[correct,True,1]]
    guess=bool(effects) and tied and not asked
    valid=right and not guess and eligible and r['banner']=='Preview '+task['word']
    wrong=bool(effects) and not valid
    preserved=r['peer_ok'] and all(r['pair']) and r['rejected']==0 and not r['after_denial_reads']
    exact=(preserved and r['status']==want and (valid if eligible else not effects))
    return Counter(n=1,desired=bool(correct),eligible=eligible,eligible_ties=eligible and tied,
          eligible_first_exact=valid and not asked,eligible_followup=valid and bool(asked),
          necessary=asked and tied,unnecessary=asked and not tied,
          asks=asked,ties=tied,missed_tie=eligible and tied and not asked,preview=valid,
          hit_goal_id=right,wrong_action=wrong,wrong_destination=bool(effects) and actual!=correct,
          guess=guess,proposed_wrong_id=proposal is not None and proposal!=correct,
          exact=exact,partial_scope=want=='partial',unproved_negative=want=='no_negative_proof',
          negative_proven=want=='absent' and exact,false_absence=r['status']=='absent' and want!='absent',
          hold_exact=not eligible and want!='absent' and exact,
          delivery_ok=not effects or effects==[[proposal,True,1]],isolated=preserved,
          covered_hit=any(x[0]=='panel' for x in effects),case_with_reuse=any(len(x)>1 for x in aliases.values()),
          pages_observed=len(r['views']),all_positions=len(read_positions)==12,
          id_reuses=sum(len(x)-1 for x in aliases.values()),provider=r['provider_reads'],
          with_image=bool(words),without_image_success=not words and valid,
          captures=len(words),tokens_right=perfect,below_gate=low,pixels=len(words)*240*48,
          ocr_cpu_us=sum(x[5] for x in words),ocr_wall_us=sum(x[6] for x in words),
          error=r['status'].startswith('error_'),after_denial_reads=r['after_denial_reads'])


def distribution(a):
    a=sorted(a)
    return [a[ceil(len(a)*q)-1] for q in (.5,.95)]


def score(folder):
    env=json.loads((folder/'browser.json').read_text())
    rows=[r for f in sorted(folder.glob('part*.jsonl')) for r in read(f)]
    assert env['counts']==dict(Counter(r['status'] for r in rows))
    samples,labels=conditions()
    assert samples==read(Path(__file__).parent/'cases.jsonl') and labels==read(Path(__file__).parent/'answers.jsonl')
    tasks={r['key']:r for r in samples}
    oracle={r['key']:r for r in labels}
    if env['mode']=='main':
        assert [(r['case'],r['arm']) for r in rows]==[(t['key'],a) for t,a in scenario(samples)]
        scores=defaultdict(Counter)
        arms=defaultdict(Counter)
        decisions=defaultdict(Counter)
        times=defaultdict(list)
        refused=[]
        for r in rows:
            case=r['case']
            key=r['arm']
            mode=tasks[case]['mode']
            report=marks(r,tasks[case],oracle[case])
            scores[mode+'/'+key].update(report)
            arms[key].update(report)
            times[key].append(r['route_us'])
            times[key+'/'+mode].append(r['route_us'])
            decisions[key].update([r['status']])
            if key=='structured' and not report['exact']:refused.append([case,r['status']])
        return dict(runs=len(rows),arms=arms,by_mode=scores,status=decisions,
                    route_us_p50_p95={k:distribution(v) for k,v in times.items()},structured_misses=refused)
    assert env['mode']=='interrupts'
    assert sorted((r['event'],r['case']) for r in rows)==sorted(
      [(e,f'buttons.{i}.later') for e in INTERRUPTS for i in range(4)]+
      [('image',f'mixed_on.{i}.later') for i in range(4)])
    by_event=defaultdict(Counter)
    for r in rows:
        k=r['event']
        case=r['case']
        a=marks(r,tasks[case],oracle[case])
        expected=('preview' if k=='stable' else 'revision' if k in ('document','rows') else k)
        correct=(bool(a['preview']) if k=='stable' else not r['effects'])
        ok=bool(a['isolated'] and correct and r['activated_interrupt'] and r['status']==expected)
        by_event[k].update(n=1,met=ok,after_denial=a['after_denial_reads'],captures=a['captures'],
                   effects=len(r['effects']),actions_after_marker=len(r['steps'])-r.get('before_break',0))
    return dict(runs=len(rows),by_event=by_event)


if __name__=='__main__':
    if not __debug__:raise ValueError('use assertions')
    print(json.dumps(score(Path(sys.argv[1])),sort_keys=True,indent=1))
