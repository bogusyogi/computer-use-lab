"""One decision process per route per block. No user input or network."""
import time
import os
import sys

clock=time.perf_counter_ns
cpu=time.process_time_ns
t0=int(sys.argv[1])
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})


def offline(event,args):
    if event.startswith(('socket.','subprocess.','urllib.','os.system','os.spawn','os.exec','os.posix_spawn')):
        raise RuntimeError('offline decisions only')


sys.addaudithook(offline)
from pathlib import Path
import json
import math
import resource
from statistics import median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from routes import Client

loaded=clock()
route=Client(sys.argv[2],sys.argv[3])
initialized=clock()
# Input is read only after the static index has been built. The controller holds the answer key.
items=json.load(sys.stdin)


def memory():
    values={row.split(':')[0]:int(row.split()[1]) for row in Path('/proc/self/status').read_text().splitlines()
            if row.startswith(('VmRSS:','VmHWM:'))}
    return [values['VmRSS'],values['VmHWM'],resource.getrusage(resource.RUSAGE_SELF).ru_maxrss]


def measure(cold):
    results=[]
    costs=[]
    start=clock()
    before=start if not cold else t0
    before_cpu=cpu() if not cold else 0
    for item in items:
        now=clock()
        prediction,n=route.choose(item)
        costs.append(clock()-now)
        if not results:
            first=clock()-before
        results.append([item['id'],prediction,n])
    end=clock()
    work=cpu()-before_cpu
    return sorted(results),dict(wall=end-before,cpu=work,loop=end-start,first=first,rss=memory(),
                                n=len(costs),p50=median(costs),p95=sorted(costs)[math.ceil(.95*len(costs))-1])


answer,cold=measure(True)
r,w=os.pipe()
pid=os.fork()
if pid==0:
    os.close(r)
    warm=[]
    with os.fdopen(w,'w') as sink:
        for _ in range(3):
            again,measurements=measure(False)
            if answer!=again:
                raise RuntimeError('non-repeatable outcome')
            warm.append(measurements)
        json.dump(warm,sink)
    os._exit(0)
os.close(w)
with os.fdopen(r) as src:
    repeated=src.read()
if os.waitpid(pid,0)[1]:
    raise RuntimeError('primed child failed')
meta={}
if route.vectors is not None:
    meta=route.vectors.metrics()
    route.vectors.close()
print(json.dumps(dict(mode=route.mode,load=loaded-t0,init=initialized-loaded,cold=cold,
                      warm=json.loads(repeated),choices=answer,metadata=meta),separators=(',',':')))
