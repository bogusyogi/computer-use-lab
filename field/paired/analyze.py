"""Matched historical command, pointing and job outcomes. No model, browser, or task execution."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from statistics import median

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FINAL=ROOT/'results/final'
MODELS=['qwen','lfm3','qwen2b','qwen4b']
sys.path[:0]=[str(ROOT/'requests'),str(ROOT/'field/outcome')]
from calls import valid,exact
from score import grade as job_score
INPUTS={}


def offline(event,args):
    if event.startswith(('socket.','subprocess.','os.system','os.exec','os.fork','urllib.')):
        raise RuntimeError('offline grading only')


def read(path):
    blob=path.read_bytes()
    INPUTS[path.relative_to(ROOT).as_posix()]=sha256(blob).hexdigest()
    return blob.decode('utf-8')


def output(path,cases):
    with path.open('x') as f:
        for row in cases:print(json.dumps(row,ensure_ascii=True,separators=(',',':')),file=f)


def structure(g):
    return valid(g) and all(a[0] not in ('click','switch_tab') or a[1]>=-1 for a in g)


def command(g,w):
    act=any(x[0] not in ('agent','nothing') for x in (g or []))
    if not structure(g):return 'invalid-act' if act else 'invalid'
    if exact(g,w):return 'ok'
    if g==[['agent']]:return 'handoff'
    if g==[['nothing']]:return 'ignored'
    if w==[['nothing']]:return 'on-talk'
    if len(g)<len(w) and exact(g,w[:len(g)]):return 'prefix'
    return 'wrong'


def choice(g,w):
    if g==w:return 'ok'
    if g=='ask':return 'ask'
    if w=='ask':return 'guess'
    return 'wrong'


def error(mark):
    return mark in ('guess','wrong','prefix','on-talk','invalid-act')


def tally(rows):
    c=Counter(rows)
    c.update(n=len(rows),wrong_any=sum(map(error,rows)))
    return c


def transitions(old,new):
    assert len(old)==len(new)
    d=Counter()
    for a,b in zip(old,new):
        d.update(gained=int(b=='ok' and a!='ok'),lost=int(a=='ok' and b!='ok'),
                 fixed_wrong=int(error(a) and not error(b)),new_wrong=int(not error(a) and error(b)),
                 persists_wrong=int(error(a) and error(b)))
    return d


def complete(groups,marks):
    sequences=defaultdict(list)
    for k,m in zip(groups,marks,strict=True):sequences[k].append(m)
    counts=defaultdict(Counter)
    for seq in sequences.values():
        clean=all(v=='ok' for v in seq)
        bad=any(error(v) for v in seq)
        later=any('ok' in seq[i+1:] for i,m in enumerate(seq) if m!='ok')
        for key in ('all','single' if len(seq)==1 else 'multi'):
            counts[key].update(n=1,complete=clean,any_wrong=bad,no_wrong_incomplete=not (clean or bad),
                               later_correct_after_failure=later)
    return dict(counts)


def paired(groups,a,b):
    # One sampled unit is one conversation, preserving all its constituent turns.
    rng=random.Random(220741)
    by=defaultdict(lambda:[0,0,0])
    for group,v,w in zip(groups,a,b,strict=True):
        g=by[group]
        g[0]+=1
        g[1]+=int(w=='ok')-int(v=='ok')
        g[2]+=int(error(w))-int(error(v))
    values=list(by.values())
    scores=[]
    for _ in range(5000):
        n,k,e=map(sum,zip(*rng.choices(values,k=len(values))))
        scores.append((k*100/n,e*100/n))
    return [[round(sorted(v)[i],3) for i in (124,4874)] for v in zip(*scores)]


def comparisons(study,dest):
    folder=FINAL/study
    commands=study=='requests'
    score=command if commands else choice
    if commands:
        gold=[dict(id=k,talk=t,said=s,want=json.loads(w)) for k,t,s,w in
              (line.split('\t') for line in read(ROOT/'requests/heldout.tsv').splitlines()
               if line and not line.startswith(('#','id\t')))]
    else:
        gold=[json.loads(line) for line in read(ROOT/'requests'/('pointing'+study[5:]+'.jsonl')).splitlines()]
    keys=[g['id'] for g in gold]
    groups=[g.get('talk',g['id']) for g in gold]
    assert len(keys)==len(set(keys))==(160 if commands else 120)
    def rows(arm):
        rec=json.loads(read(folder/(arm+'.json')))['rows']
        cols=('id','want','said','talk') if commands else ('id','want','said')
        assert all(all(a[k]==b[k] for k in cols) for a,b in zip(gold,rec,strict=True))
        if not commands:assert all(r['got']=='ask' or r['got'] in {e['n'] for e in g['screen']}
                                    for r,g in zip(rec,gold))
        return rec
    rule=rows('rules' if commands else 'code')
    reports={}
    ledger=[]
    for label in MODELS:
        alone,hybrid=rows(label+'-model'),rows(label+'-both')
        marks=defaultdict(list)
        changed=Counter()
        for g,a,b,c in zip(gold,alone,hybrid,rule,strict=True):
            use='used' if commands else 'how'
            assert a[use]=='model'
            infer=b[use]=='model'
            replay=a['got'] if infer else b['got']
            vector=[score(x,g['want']) for x in (c['got'],a['got'],b['got'],replay)]
            for k,v in zip(('rule','model','hybrid','replay'),vector):marks[k].append(v)
            diff=b['got']!=(a if infer else c)['got']
            equal=(lambda x,y:exact(x,y) if commands and structure(x) and structure(y) else x==y)
            changed.update(fallback=infer,rule_handled=not infer,raw_change_on_fallback=infer and diff,
                           semantic_change_on_fallback=infer and not equal(b['got'],a['got']),
                           rule_change=not infer and diff,correctness_drift=(vector[2]=='ok')!=(vector[3]=='ok'),
                           wrong_drift=error(vector[2])!=error(vector[3]))
            ledger.append([label,g['id'],g.get('talk'),int(infer),int(diff),*vector])
        d=dict(changes=changed,score={k:tally(v) for k,v in marks.items()},
               vs_rules=transitions(marks['rule'],marks['replay']),
               vs_model=transitions(marks['model'],marks['replay']))
        if commands:
            d['groups']={k:complete(groups,v) for k,v in marks.items()}
            d['vs_rules_ci_pp']=paired(groups,marks['rule'],marks['replay'])
            d['vs_model_ci_pp']=paired(groups,marks['model'],marks['replay'])
        reports[label]=d
    output(dest/(study+'.jsonl'),ledger)
    return reports


def cache(dest):
    gold=[json.loads(s) for s in read(ROOT/'requests/train/rules/dev.jsonl').splitlines()[:40]]
    labels=[json.loads(g['output']) for g in gold]
    logs=[]
    outputs={}
    for i in (1,2):
        machine='machine-'+str(i)
        for row in map(json.loads,read(FINAL/'same'/(machine+'.jsonl')).splitlines()):
            key=row['model']
            assert (machine,key) not in outputs and row['n']==len(labels)==40
            for seq in row['answers'].values():assert len(seq)==40
            outputs[machine,key]=row
    models=sorted({k[1] for k in outputs})
    assert len(outputs)==8 and len(models)==4
    result=defaultdict(Counter)
    details=defaultdict(Counter)
    tokens={}
    def check(title,a,b):
        for i,(x,y,w) in enumerate(zip(a,b,labels,strict=True)):
            one,two=json.loads(x),json.loads(y)
            same=exact(one,two) if structure(one) and structure(two) else one==two
            u,v=command(one,w),command(two,w)
            counts=Counter(n=1,raw_diff=x!=y,normalized_diff=not same,
                           raw_only=x!=y and same,invalid_pair=not (structure(one) and structure(two)))
            counts.update(transitions([u],[v]))
            details[title].update(counts)
            result[title.split(':')[0]].update(counts)
            logs.append([title,gold[i]['id'],int(x!=y),int(not same),u,v])
    for (machine,key),row in outputs.items():
        tokens[machine+'-'+key]=row['tokens_read']
        for x,y in [('whole','again'),('whole','split'),('whole','restore'),('split','restore')]:
            assert sum(a==b for a,b in zip(row['answers'][x],row['answers'][y]))==row[x+'_'+y]
            check(x+'-'+y+':'+machine+':'+key,row['answers'][x],row['answers'][y])
    for key in models:
        for arm in ('whole','again','split','restore'):
            check('machine-'+arm+':'+key,outputs['machine-1',key]['answers'][arm],
                  outputs['machine-2',key]['answers'][arm])
    for name in ('whole','split','machine'):
        output(dest/('cache-'+name+'.jsonl'),[r for r in logs if r[0].startswith(name+'-')])
    return dict(contrasts=result,breakdown=details,first_prompt_tokens=tokens)


def jobs(dest):
    manifest=json.loads(read(ROOT/'field/dialogue/split.json'))
    read(ROOT/'field/turns/labels.json')
    records=[]
    totals={}
    for model in ('lfm3','qwen2b','qwen4b'):
        counts=Counter()
        durations=defaultdict(list)
        for repeat in (1,2):
            def load(caller):
                name=f'{caller}-{model}-{repeat}.json'
                path=FINAL/'journey'/name
                rows=json.loads(read(path))['rows']
                assert INPUTS[path.relative_to(ROOT).as_posix()]==manifest['sources'][name]
                assert all(r['arm']=='service' and r['caller']==caller for r in rows)
                return {r['case']:r for r in rows}
            a,b=load('planner'),load('mixed')
            assert len(a)==16 and a.keys()==b.keys()
            for case in a:
                left,right=a[case],b[case]
                text=lambda item:[x[0] for x in item['talk']]
                common=0
                for one,two in zip(text(left),text(right)):
                    if one!=two:break
                    common+=1
                counts.update(pairs=1,first_same=common>0,wording_equal=text(left)==text(right))
                info=[]
                hits=[]
                for name,r in [('planner',left),('mixed',right)]:
                    c=job_score(r)
                    matched=c['matched_finish']+c['matched_hold']
                    hits.append(matched)
                    vector=[matched,c['finish_due'],c['matched_finish'],c['both'],c['archive_only'],
                            c['surplus_note'],c['avoidable'],r['model_calls'],r['s']]
                    info.append(vector)
                    for metric,number in zip(['exact','goals','success','both','archive_only','extra_note',
                                              'unnecessary','calls'],vector[:-1]):
                        counts[name+'_'+metric]+=number
                    durations[name].append(r['s'])
                counts['only_planner' if hits==[1,0] else 'only_mixed' if hits==[0,1] else
                       'both_correct' if hits==[1,1] else 'both_miss']+=1
                if hits==[1,1]:
                    for k,v in zip(('planner','mixed'),info):durations[k+'_same_success'].append(v[-1])
                records.append([model,repeat,case,common,*info])
        totals[model]=dict(counts=counts,median_job_seconds={k:median(v) for k,v in durations.items()})
    output(dest/'jobs.jsonl',records)
    return totals


def main(dest):
    dest.mkdir()
    scores={name:comparisons(name,dest) for name in ('requests','point','point2','point3')}
    scores['cache']=cache(dest)
    scores['jobs']=jobs(dest)
    for group in scores:
        (dest/(group+'.json')).write_text(json.dumps(scores[group],indent=1,sort_keys=True)+'\n')
    (dest/'sources.sha256').write_text(''.join(f'{h}  {p}\n' for p,h in sorted(INPUTS.items())))
    print('input files',len(INPUTS),'contrasts',list(scores))


if __name__=='__main__':
    sys.addaudithook(offline)
    main(Path(sys.argv[1]))
