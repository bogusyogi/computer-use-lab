"""Score both readings and the hypothetical final release independently."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import sys
from score import read,dist
from verify_directory import frozen,METHODS,HERE,SIZES


def recount(folder):
    ref=read(HERE/'twice.json')
    assert all(frozen(n)==ref for n in SIZES)
    assert len(list(folder.glob('*.json')))==48
    counts=defaultdict(Counter)
    effects=defaultdict(Counter)
    times=defaultdict(lambda:defaultdict(list))
    for n in SIZES:
        for method in METHODS:
            name=str(n)+'/'+method
            measures=times[name]
            for i in range(6):
                size,arm,last,rows=read(folder/f'b{i}-{n}-{method}.json')
                assert (size,arm,len(rows))==(n,method,44)
                measures['db_bytes'].append(last['bytes'])
                spent=Counter()
                high=0
                for j,(row,goal) in enumerate(zip(rows,ref,strict=True)):
                    event,first,second,before,late,memory=row
                    k,query,a,b,focus=goal
                    assert event==k
                    if k=='preserve_time':assert before==[1,True,True]
                    assert 0<memory[0]<=memory[1]
                    high=max(high,memory[1])
                    x,y=first['value'],second['value']
                    release=len(x)==1 and x==y and focus
                    # Require the proposal and the final answer both to be correct.
                    valid=len(a)==1 and a==b and focus
                    good=release and valid and x==a
                    stats=Counter(n=1,first=x==a,second=y==b,wrong_first=len(x)==1 and x!=a,
                         wrong_second=len(y)==1 and y!=b,required=len(a)>1,asked=len(x)>1 and len(a)>1,
                         unnecessary=len(x)>1 and len(a)<=1,held=len(x)==1 and not release,
                         opportunity=valid,correct_admission=good,false_admission=release and not good,
                         missed=valid and not good,late=a!=b,after_focus_change=release and not focus,
                         in_place=j>=36 and before[0]>0 and before[1])
                    counts[name].update(stats)
                    if x!=a or y!=b or release and not good:effects[name+'/'+event].update(stats)
                    for tag,obs in (('cold' if j==0 else 'warm',first),('recheck',second)):
                        assert min(obs['wall'],obs['cpu'],obs['roundtrip'])>0
                        for metric in ('cpu','wall'):measures[tag+'_'+metric].append(obs[metric])
                        spent.update(obs['counts'])
                for key,v in spent.items():measures[key].append(v)
                measures['peak_kib'].append(high)
            c=counts[name]
            assert c['n']==264 and c['opportunity']==c['missed']+c['correct_admission']
    return dict(queries=sum(c['n'] for c in counts.values()),arms=counts,
               discrepancies=effects,costs={name:{k:dist(samples) for k,samples in item.items()} for name,item in times.items()})


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    print(json.dumps(recount(Path(sys.argv[1])),sort_keys=True,indent=1))
