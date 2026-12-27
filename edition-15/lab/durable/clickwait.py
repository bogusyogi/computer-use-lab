"""The guarded click driver with a stop while its button is not ready, many times over.

python3 -B clickwait.py OUTPUT COHORT RUNS [SHARD SHARDS]     Unprivileged user. Drives the unchanged scenarios.py.
An intermediate driver failed here about once in 400 runs, so a few repeats say nothing. With no failure in n runs, the
95% upper limit on the failure rate is about 3/n. That is a limit for this machine and timing, not proof of never.
"""
import json,platform,sys,tempfile
from pathlib import Path
import scenarios as S
import shards
from harness import Service,Browser,chromium
def main(out,cohort,runs,shard=0,shards_=1):
    cases=[p[0] for p in S.PLAN if p[0].__name__.startswith('click_wait_stop')]
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-click-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version):
        host=Browser(page)
        drivers=dict(click=dict(kind='click',endpoint=endpoint))
        for n in range(1,int(runs)+1):
            if n%shards_!=shard:continue
            fn=cases[n%len(cases)]
            with tempfile.TemporaryDirectory(dir=tmp,ignore_cleanup_errors=True) as d:
                made=[]
                def make(grants):
                    made.append(Service(d,grants,drivers))
                    return made[-1]
                try:
                    svc,r=fn(host,make,f'item-{n:04d}','click')
                    svc.finish()
                    r['outcome']=r.pop('result')
                    ok=all(r['checks'].values()) and not r['faults']
                    row=dict(id=n,scenario=fn.__name__,result='held' if ok else 'failed',inputs=len(r['final']['inputs']),**({} if ok else dict(detail=r)))
                except Exception as e:
                    row=dict(id=n,scenario=fn.__name__,result='error',reason=repr(e)[-300:])
                    for s in made:
                        if s.p and s.p.poll() is None:s.p.kill()
                rows.append(row)
    data=dict(cohort=cohort,browser=version,platform=platform.platform(),python=platform.python_version(),sources=shards.sources('clickwait.py','scenarios.py'),rows=rows)
    with Path(out).open('x') as f:json.dump(data,f)
if __name__=='__main__':main(*sys.argv[1:4],*map(int,sys.argv[4:]))
