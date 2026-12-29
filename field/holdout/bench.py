"""Matched CPU, elapsed and memory measurements. Pass --smoke or a fresh --out."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ROUTES = ('rules', 'relations', 'trigram', 'wink')
ORDERS = ((0,1,3,2), (1,2,0,3), (2,3,1,0), (3,0,2,1))
SEED = 178260


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def rows(prefix):
    return [json.loads(s) for p in sorted(HERE.glob(prefix + '-*.jsonl')) for s in p.read_text().splitlines()]


def check_manifest(path):
    for line in path.read_text().splitlines():
        digest, name = line.split('  ', 1)
        if sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)


def stimuli():
    check_manifest(HERE/'frozen.sha256')
    check_manifest(HERE/'benchmark.sha256')
    tasks = rows('tasks')
    replies = {a['id']:a['reply'] for a in rows('answers')}
    assert len(tasks) == len(replies) == len({t['id'] for t in tasks}) == 214
    return [dict(task=t, reply=replies[t['id']]) for t in tasks]


def pilot():
    screen = [dict(n=i, x=i*100, y=10, w=30, h=40, text='plum blossom',
                   kind='image', colour='grey') for i in (1, 2)]
    return [dict(task=dict(id='pilot'+str(i), said=s, screen=screen, before=[], undo=True),
                 reply='Open the second one.') for i, s in enumerate(('Open the first one.', 'plum blossom'))]


def host():
    def quota(name):
        p = Path('/sys/fs/cgroup', name)
        return p.read_text().strip() if p.is_file() else None
    model = next((s.partition(':')[2].strip() for s in Path('/proc/cpuinfo').read_text().splitlines()
                  if s.startswith('model name')), 'unspecified')
    return dict(python=platform.python_version(), system=platform.system(), kernel=platform.release(),
                arch=platform.machine(), cpu=model, cpus_available=len(os.sched_getaffinity(0)),
                pinned_cores=1, cpu_quota=quota('cpu.max'), memory_limit=quota('memory.max'),
                clocks={k:time.get_clock_info(k).resolution for k in ('perf_counter', 'process_time')},
                blocks=12, seed=SEED, routes=ROUTES, order=ORDERS, warm_batches=5,
                rss_kib=['VmRSS', 'VmHWM', 'ru_maxrss'])


def measure(arm, data, path):
    command = [sys.executable, '-I', '-S', '-B', str(HERE/'worker.py'), arm, '', str(path)]
    command[-2] = str(time.perf_counter_ns())
    child = subprocess.run(command, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=180, check=False)
    if child.returncode:
        raise RuntimeError(f'worker returned {child.returncode} with {child.stderr.decode().splitlines()[-1][:100]}')
    result = json.loads(child.stdout)
    assert result['route'] == arm and len(result['warm']) == 5
    assert result['common_ns'] <= result['ready_ns'] <= result['cold']['first_ns']
    for sample in [result['cold'], *result['warm']]:
        assert 0 < sample['first_ns'] <= sample['elapsed_ns']
        assert 0 < sample['first_cpu_ns'] <= sample['cpu_ns']
        assert sum(sample['task_ns']) <= sample['loop_ns'] <= sample['elapsed_ns']
        assert 0 < sample['rss_kib'][0] <= sample['rss_kib'][1]
        assert len(sample['task_ns']) == len(result['outcomes'])
    return result


def block(index, items):
    order = items.copy()
    random.Random(SEED + index).shuffle(order)
    return order, [ROUTES[j] for j in ORDERS[index % 4]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vectors', required=True, type=Path)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--smoke', action='store_true')
    mode.add_argument('--out', type=Path)
    args = ap.parse_args()
    if not args.vectors.is_file():
        raise FileNotFoundError('local Wink 100d vectors required')
    if args.smoke:
        for arm in ROUTES:
            result = measure(arm, encoded(pilot()), args.vectors)
            assert result['outcomes'] == [['pilot0',1,None], ['pilot1','ask',2]], result['outcomes']
            print(arm, '2 pilot outcomes, 6 matched passes', result['cold']['rss_kib'],
                  result['warm'][-1]['rss_kib'])
        return
    items = stimuli()
    env = host()
    out = args.out
    out.mkdir(exist_ok=False)
    (out/'host.json').write_bytes(encoded(env))
    failed = []
    for i in range(env['blocks']):
        order, arms = block(i, items)
        record = dict(index=i, order=[row['task']['id'] for row in order], runs=[])
        data = encoded(order)
        for arm in arms:
            try:
                result = measure(arm, data, args.vectors)
                receipt = encoded(result.pop('outcomes'))
                name = out/(arm+'.json')
                if not name.exists():
                    name.write_bytes(receipt)
                result['decision_digest'] = sha256(receipt).hexdigest()
                if name.read_bytes() != receipt:
                    (out/f'{arm}-{i}.json').write_bytes(receipt)
                    failed.append([i, arm, 'outcomes differed'])
            except Exception as exc:
                result = dict(route=arm, failed=type(exc).__name__)
                failed.append([i, arm, type(exc).__name__])
            record['runs'].append(result)
            (out/f'block-{i:02}.json').write_bytes(encoded(record))
        print('block', i, arms, 'pending errors', len(failed), flush=True)
    (out/'failures.json').write_bytes(encoded(failed))
    if failed:
        raise SystemExit('recorded missing or divergent measurements')


if __name__ == '__main__':
    main()
