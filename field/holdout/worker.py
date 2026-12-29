"""One isolated Linux measurement. No driver, model, socket or process launcher."""
import os
import sys
import time

stamp = time.perf_counter_ns
cpu = time.process_time_ns
started = int(sys.argv[2])
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})


def offline(event, args):
    if event.startswith(('socket.', 'urllib.', 'subprocess.', 'os.exec', 'os.spawn',
                         'os.system', 'os.posix_spawn')):
        raise RuntimeError('local decisions only')


sys.addaudithook(offline)
import json
import resource
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'requests'), str(ROOT/'field/pointing')]
mode = sys.argv[1]
rows = json.load(sys.stdin)
common_ns = stamp() - started
common_cpu = cpu()
import point

info = {}
if mode == 'relations':
    from relations import refine
elif mode in ('trigram', 'wink'):
    from retrieve import predict, ranked, vectors
    vec = None
    params = (.50, .30)
    if mode == 'wink':
        vec, info = vectors(Path(sys.argv[3]), [r['task'] for r in rows])
        params = (.70, .25)
elif mode != 'rules':
    raise ValueError(mode)


def decide(task):
    base, reason = point.code(task)
    if mode == 'relations':
        answer = refine(task, base)[0]
    elif mode in ('trigram', 'wink'):
        answer = predict(base, ranked(task, reason, vec), params)
    else:
        answer = base
    if answer == 'ask' or (type(answer) is int and any(o['n'] == answer for o in task['screen'])):
        return answer
    return 'invalid'


def rss():
    data = {s.split(':')[0]: int(s.split()[1]) for s in Path('/proc/self/status').read_text().splitlines()
            if s.startswith(('VmRSS:', 'VmHWM:'))}
    return [data['VmRSS'], data['VmHWM'], resource.getrusage(resource.RUSAGE_SELF).ru_maxrss]


def batch(cold):
    outcomes = []
    first_ns = None
    first_cpu = None
    task_ns = []
    before = stamp()
    before_cpu = cpu()
    for row in rows:
        task = row['task']
        start = stamp()
        first = decide(task)
        if first_ns is None:
            first_ns = stamp() - (started if cold else before)
            first_cpu = cpu() - (0 if cold else before_cpu)
        # Reply becomes a route input exclusively after a question.
        second = decide(dict(task, said=row['reply'])) if first == 'ask' else None
        task_ns.append(stamp() - start)
        outcomes.append([task['id'], first, second])
    end = stamp()
    end_cpu = cpu()
    record = dict(elapsed_ns=end - (started if cold else before), cpu_ns=end_cpu - (0 if cold else before_cpu),
                  first_ns=first_ns, first_cpu_ns=first_cpu, loop_ns=end - before,
                  loop_cpu_ns=end_cpu - before_cpu, task_ns=task_ns, rss_kib=rss())
    return outcomes, record


init_ns = stamp() - started
init_cpu = cpu()
observed, cold = batch(True)
# A new child inherits primed interpreter state and the retained vectors. Linux resets its HWM.
read_fd, write_fd = os.pipe()
pid = os.fork()
if pid == 0:
    os.close(read_fd)
    with os.fdopen(write_fd, 'w') as out:
        warm = []
        for _ in range(5):
            answers, sample = batch(False)
            if answers != observed:
                raise ValueError('non-repeatable outcomes')
            warm.append(sample)
        json.dump(warm, out, separators=(',', ':'))
    os._exit(0)
os.close(write_fd)
with os.fdopen(read_fd) as inp:
    payload = inp.read()
if os.waitpid(pid, 0)[1]:
    raise RuntimeError('warm pass failed')
json.dump(dict(route=mode, selection=info, common_ns=common_ns, common_cpu_ns=common_cpu,
               ready_ns=init_ns, ready_cpu_ns=init_cpu, cold=cold, warm=json.loads(payload),
               outcomes=sorted(observed)), sys.stdout, separators=(',', ':'))
