"""One fixture producer and one measured client at a time. CLI output is evidence only."""
from collections import Counter
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import select
import sqlite3
import subprocess
import sys
import tempfile
import time
from cases import ARMS,SIZES,initial,timeline,oracle
from library import lookup,statpath
from producer import init,publish,storage

HERE=Path(__file__).resolve().parent
# Carry-over balanced, with one rotation per block.
def sequence(i):return [ARMS[(k+i)%6] for k in [0,1,5,2,4,3]]


@contextmanager
def workspace():
    with tempfile.TemporaryDirectory(prefix='catalog-',dir=HERE) as d:
        yield Path(d).resolve()


def local(base):
    return dict(PATH='/usr/bin:/bin',HOME=str(base),LANG='C.UTF-8',XDG_DATA_HOME=str(base),
                XDG_DATA_DIRS=str(base),XDG_CONFIG_HOME=str(base),XDG_CONFIG_DIRS=str(base),
                XDG_CACHE_HOME=str(base),XDG_RUNTIME_DIR=str(base),GIO_USE_VFS='local')


def isolated_storage(size,order):
    with workspace() as base:
        prior={k:os.environ[k] for k in local(base) if k in os.environ}
        try:
            # Restrict the fixture-only GIO reads to the temporary location.
            os.environ.update(local(base))
            c,_=init(base,initial(size))
            c.close()
            return {('tree' if extra else 'compact'):storage(base,size,extra) for extra in order}
        finally:
            for k in local(base):
                if k in prior:os.environ[k]=prior[k]
                else:os.environ.pop(k,None)


def ask(worker,data):
    at=time.perf_counter_ns()
    worker.stdin.write(json.dumps(data)+'\n')
    worker.stdin.flush()
    if not select.select([worker.stdout],[],[],25)[0]:raise TimeoutError('client')
    r=worker.stdout.readline()
    if not r:raise RuntimeError('receiver missing')
    row=json.loads(r)
    row['roundtrip']=time.perf_counter_ns()-at
    return row


def execute(size,method,limit,sample=None):
    with workspace() as base:
        directory=base/'applications'
        c,setup=init(base,initial(size))
        commands=[sys.executable,'-B',str(HERE/'worker.py'),str(base),method]
        env=local(base)
        rows=[]
        start=time.perf_counter_ns()
        with subprocess.Popen(commands+[str(start)],cwd=base,env=env,text=True,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE) as worker:
            try:
                for index,step in enumerate(list(timeline())[:limit]):
                    if step['gap']:assert ask(worker,'pause')['ok']=='pause'
                    update=publish(c,directory,step['edits'],step['reboot'])
                    if step['gap']:assert ask(worker,'resume')['ok']=='resume'
                    hit=ask(worker,{'read':step['op']})
                    if sample:sample(worker.pid,hit)
                    if index==0:
                        hit['cold_roundtrip']=time.perf_counter_ns()-start
                        idle=ask(worker,'idle')
                        if sample:sample(worker.pid,idle)
                    before=lookup(c,step['op'])
                    late=publish(c,directory,step['late'])
                    after=lookup(c,step['op'])
                    # The outside admission witness has its own simulated focus revision.
                    focus=[1,2 if step['name']=='switch_focus' else 1]
                    rows.append([step['name'],hit,before,after,focus,update,late])
                extra=ask(worker,'end')
                assert worker.wait(timeout=10)==0
            finally:
                if worker.poll() is None:worker.terminate()
        c.close()
        setup['final_bytes']=statpath(base/'provider.sqlite')
        return dict(size=size,method=method,setup=setup,idle=idle,trace=rows,final=extra)


def launch(out,pilot):
    if not __debug__:raise ValueError('assertions required')
    from gi.repository import GLib
    out.mkdir()
    frozen=json.loads((HERE/'schedule.json').read_text())
    assert all(frozen==json.loads(json.dumps(oracle(n))) for n in SIZES)
    def save(p,v):
        with (out/p).open('x') as h:
            h.write(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n')
    save('host.json',dict(python=platform.python_version(),glib=[GLib.MAJOR_VERSION,GLib.MINOR_VERSION,GLib.MICRO_VERSION],
        sqlite=sqlite3.sqlite_version,platform=sys.platform,architecture=platform.machine(),pilot=pilot,
        sizes=SIZES,methods=ARMS,idle_ms=930,idle_tick_ms=200,affinity_cpus=len(os.sched_getaffinity(0))))
    for i in range(1 if pilot else 6):
        for size in ((32,) if pilot else SIZES[::1 if i%2==0 else -1]):
            for method in sequence(i):
                record=execute(size,method,2 if pilot else 36)
                save(f'b{i}-{size}-{method}.json',record)
                print(i,size,method,record['final']['peak_kib'],flush=True)
            save(f'storage-{size}-{i}.json',isolated_storage(size,[bool(i%2),not i%2]))


if __name__=='__main__':launch(Path(sys.argv[1]),sys.argv[2:]==['--pilot'])
