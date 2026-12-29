"""Reconstruct every pre- and post-admission membership from the schedule."""
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import sys
from cases import oracle,SIZES,ARMS

HERE=Path(__file__).resolve().parent


def read(p):return json.loads(p.read_text())


def dist(items):
    # Include tails rather than smoothing out file and process setup stalls.
    s=sorted(items)
    assert s
    return [len(s),s[math.ceil(.5*len(s))-1],s[math.ceil(.95*len(s))-1],s[-1]]


def score(got,a,b,focus):
    def valid(entries):
        assert entries==sorted(entries) and len({i for i,v in entries})==len(entries)
        assert all(type(i)==type(v)==int and v>=1 and i>=0 for i,v in entries)
    for s in (got,a,b):valid(s)
    one=len(got)==1
    wrong=one and a!=got
    live=focus[0]==focus[1]
    # The first hypothetical release checks only the proposed package ID and build.
    package=one and got[0] in b
    # The next also requires that the complete membership is still exactly that package.
    full=one and got==b
    entitled=len(b)==1 and live
    correct=full and live
    return Counter(n=1,positive=len(a)==1,tie=len(a)>1,negative=not a,exact=a==got,
        candidate=one,correct=one and not wrong,wrong=wrong,guessed=one and len(a)>1,
        stale_build=one and any(i==got[0][0] and v!=got[0][1] for i,v in a),
        bad_absence=not got and bool(a),true_absence=not got and not a,
        missing_target=any(x not in got for x in a),extra_member=any(x not in a for x in got),
        required_question=len(got)>1 and len(a)>1,ambiguous_correct=got==a and len(a)>1,
        extra_question=len(got)>1 and len(a)<=1,question=len(got)>1,
        final_eligible=entitled,opportunity_lost=entitled and not correct,
        bare_wrong=one and not correct,package_wrong=package and not correct,
        wrong_after_package_and_focus=package and live and not correct,
        full_no_focus_wrong=full and not live,allowed=correct,held=one and not correct,
        missed_competitor=package and len(b)>1,changed_between=a!=b,focus_lost=not live)


def grade(folder):
    schedule=read(HERE/'schedule.json')
    assert all(json.loads(json.dumps(oracle(size)))==schedule for size in SIZES)
    assert not read(folder/'host.json')['pilot'] and len(list(folder.glob('*.json')))==85
    by_route=defaultdict(Counter)
    by_case=defaultdict(Counter)
    distribution=defaultdict(lambda:defaultdict(list))
    other=defaultdict(lambda:defaultdict(list))
    stored=defaultdict(lambda:defaultdict(list))
    for size in SIZES:
        for i in range(6):
            test=read(folder/f'storage-{size}-{i}.json')
            for tag,d in test.items():
                assert d['retained']==(tag=='tree')
                for k in ('bytes','cpu_ns','elapsed_ns'):stored[str(size)+'/'+tag][k].append(d[k])
            for route in ARMS:
                name=str(size)+'/'+route
                data=read(folder/f'b{i}-{size}-{route}.json')
                assert data['method']==route and data['size']==size
                final=data['final']
                assert not final['stored_dynamic']
                assert len(final['stream'])==final['counters']['notifications']
                assert all(0<=n<=36 and isinstance(kind,str) and ids for n,kind,ids in final['stream'])
                assert len(data['trace'])==len(schedule)==36
                m=distribution[name]
                before=[0]*6
                charge=Counter()
                for j,(row,reference) in enumerate(zip(data['trace'],schedule,strict=True)):
                    event,obs,a,b,focus,update,late=row
                    step,first,last=reference
                    assert (event,a,b)==(step['name'],first,last)
                    assert focus==[1,2 if event=='switch_focus' else 1]
                    assert min(obs['wall'],obs['cpu'],obs['roundtrip'],obs['peak_kib'])>0
                    assert all(t>=0 for t in obs['costs']+update+late)
                    rec=score(obs['got'],a,b,focus)
                    by_route[name].update(rec)
                    by_case[route+'/'+event].update(rec)
                    if j==0:
                        initial=obs['setup']
                        for field in ('cold_wall','cold_cpu','cold_roundtrip','peak_kib'):m['first_'+field].append(obs[field])
                    else:
                        for field in ('wall','cpu','roundtrip','peak_kib'):m['warm_'+field].append(obs[field])
                    before=[v+w for v,w in zip(before,obs['costs'],strict=True)]
                    for section in (update,late):
                        for k,v in zip(('mutate_wall','mutate_cpu','mirror_write_wall','mirror_write_cpu'),section,strict=True):
                            charge[k]+=v
                idle=data['idle']
                assert idle['wall']>=900_000_000 and idle['got'] is None
                for k in ('cpu','wall','peak_kib'):m['idle_'+k].append(idle[k])
                m['idle_opens'].append(idle['costs'][0])
                m['idle_scans'].append(idle['costs'][3])
                for k in ('peak_kib','host_db'):m[k].append(final[k])
                for k,v in final['counters'].items():m[k].append(v)
                for k,v in (data['setup']|charge).items():other[str(size)][k].append(v)
                for k,v,w in zip(('opens','updates','notifications','scans','gaps','deltas'),before,idle['costs'],strict=True):
                    assert final['counters'][k]==initial[k]+v+w
    for name,c in by_route.items():
        assert c['n']==216 and c['positive']+c['negative']+c['tie']==c['n']
        assert c['candidate']==c['correct']+c['wrong']==c['held']+c['allowed']
        assert c['question']==c['extra_question']+c['required_question']
        assert c['n']==c['candidate']+c['question']+c['bad_absence']+c['true_absence']
        assert c['final_eligible']==c['allowed']+c['opportunity_lost']
    def summarize(source):return {name:{k:dist(b) for k,b in row.items()} for name,row in source.items()}
    return dict(records=sum(c['n'] for c in by_route.values()),arms=by_route,
                costs=summarize(distribution),publisher=summarize(other),storage=summarize(stored)),by_case


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    data,cases=grade(Path(sys.argv[1]))
    if sys.argv[2:]==['--cases']:
        print(json.dumps(cases,sort_keys=True,separators=(',',':')))
    else:print(json.dumps(data,sort_keys=True,indent=1))
