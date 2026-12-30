from pathlib import Path
import json,subprocess,time,sys,random,tempfile
from collections import Counter
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/s) for s in ('holdout','pointing')]
from bench import stimuli,rows
from sources import load,metric
tick=time.perf_counter_ns
arms=['rules','trigram','wink']
def run(source,out):
    out.mkdir()
    data={('preview',r['task']['id']):r['task'] for r in stimuli()}
    answers={('preview',v['id']):v for v in rows('answers')}
    for name in ('point','point2','point3'):
        tasks,labels,*_=load(name)
        for t,label in zip(tasks,labels,strict=True):
            key=(name,t['id'])
            data[key]=t
            answers[key]=dict(first=label,target=label)
    assert len(data)==574
    with tempfile.TemporaryDirectory(dir=here) as folder:
        cmd=lambda arm:[sys.executable,'-B',str(here/'stream.py'),arm,source,folder+'/index']
        start=tick()
        meta=json.loads(subprocess.check_output(cmd('build')))
        meta['wall']=tick()-start
        (out/'setup.json').write_text(json.dumps(meta)+'\n')
        seen={}
        with (out/'passes.jsonl').open('x') as log:
            for i in range(3):
                order=list(data)
                random.Random(881+i).shuffle(order)
                for arm in arms[i:]+arms[:i]:
                    begin=tick()
                    with subprocess.Popen(cmd(arm),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
                        def ask(obj):
                            print(json.dumps(obj),file=p.stdin,flush=True)
                            return json.loads(p.stdout.readline())
                        cpu=0
                        for phase in ('cold','warm'):
                            results={}
                            for key in order:
                                t=data[key]
                                first=ask(t)
                                if not results:latency=tick()-begin
                                second=ask(dict(t,said=answers[key]['reply'])) if first=='ask' and key[0]=='preview' else None
                                results[key]=[first,second]
                            wall=tick()-begin
                            total,rss,misses=ask(None)
                            print(json.dumps(dict(i=i,arm=arm,phase=phase,first=list(order[0]),latency=latency,wall=wall,
                                cpu=total-cpu,peak=rss,lookups=misses)),file=log,flush=True)
                            assert seen.setdefault(arm,results)==results
                            cpu=total
                            begin=tick()
                    assert p.returncode==0
    counts={}
    for arm,results in seen.items():
        saved={r[0]:r[1:] for r in json.loads((here.parent/'holdout/raw'/(arm+'.json')).read_text())}
        totals={name:Counter() for name in ('preview','point','point2','point3')}
        with (out/(arm+'.jsonl')).open('x') as f:
            for key in data:
                task,id=key
                first,second=results[key]
                truth=answers[key]
                if task=='preview':assert saved[id]==[first,second],key
                final=second if second is not None else first
                m=metric(first,truth['first'])
                totals[task].update(n=1,exact=int(first==truth['first']),excess=int(m=='extra_ask'),
                    wrong=int(final!='ask' and final!=truth['target']),success=int(final==truth['target']))
                print(json.dumps([task,id,first,second,truth['first'],truth['target']]),file=f)
        counts[arm]=totals
    (out/'counts.json').write_text(json.dumps(counts,indent=1)+'\n')
if __name__=='__main__':
    if not __debug__:raise ValueError()
    run(sys.argv[1],Path(sys.argv[2]))
