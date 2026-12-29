"""Isolated reader child. Protocol has no launch or write-to-provider instruction."""
import time
import sys
started=int(sys.argv[3])
import json
import os
from pathlib import Path
import resource
from library import Client,MARKER,statpath


def hwm():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def output(data):
    print(json.dumps(data,separators=(',',':')),flush=True)


os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
base=Path(sys.argv[1])
worker=Client(base,sys.argv[2])
last=worker.counters.copy()
for line in sys.stdin:
    cmd=json.loads(line)
    if cmd in ('pause','resume'):
        if cmd=='pause':worker.suspend()
        else:worker.resume()
        output({'ok':cmd})
        continue
    if cmd=='end':
        worker.close()
        output(dict(stream=worker.stream,counters=worker.counters,peak_kib=hwm(),
             host_db=statpath(worker.path),stored_dynamic=worker.path.exists() and MARKER.encode() in worker.path.read_bytes()))
        break
    t=time.perf_counter_ns()
    c=time.process_time_ns()
    if cmd=='idle':
        worker.idle()
        response=None
    else:
        op=cmd['read']
        if not isinstance(op,str) or not op.isalpha():raise ValueError('unknown')
        response=worker.choose(op)
    end=time.perf_counter_ns()
    cpu=time.process_time_ns()
    trace=dict(wall=end-t,cpu=cpu-c,peak_kib=hwm(),got=response,
               costs=[worker.counters[k]-last[k] for k in ('opens','updates','notifications','scans','gaps','deltas')])
    if worker.count==1 and cmd!='idle':
        trace.update(cold_cpu=cpu,cold_wall=end-started,setup=last)
    last=worker.counters.copy()
    output(trace)
