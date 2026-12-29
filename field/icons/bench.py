"""Twenty-two paired orders, same seven choices per screen and a fixed observation boundary."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import time
from routes import ROOT, HERE, MODES


def verify(name):
    for line in (HERE/name).read_text().splitlines():
        sha,ref=line.split('  ',1)
        if hashlib.sha256((ROOT/ref).read_bytes()).hexdigest()!=sha:
            raise ValueError('changed input '+ref)


def tasks():
    verify('frozen.sha256')
    verify('evaluator.sha256')
    raw=list(map(json.loads,(HERE/'tasks.jsonl').read_text().splitlines()))
    masks={q.pop('id'):q for q in map(json.loads,(HERE/'masks.jsonl').read_text().splitlines())}
    assert len(masks)==len(raw)==508
    return [dict(t,masks=masks[t['id']]) for t in raw]


def encoded(data):
    return (json.dumps(data,sort_keys=True,separators=(',',':'))+'\n').encode()


def order(i):
    sequence=(0,1,10,2,9,3,8,4,7,5,6)
    return [MODES[(x+i)%11] for x in (sequence[::-1] if i>=11 else sequence)]


def inputs(i,rows):
    return random.Random(121034+i).sample(rows,len(rows))


def run(mode,vectors,data):
    cmd=[sys.executable,'-I','-S','-B',str(HERE/'worker.py'),'',mode,str(vectors)]
    cmd[-3]=str(time.perf_counter_ns())
    # The request is small, but subprocess.run handles partial pipe writes during initialization.
    p=subprocess.run(cmd,input=data,capture_output=True,timeout=120)
    if p.returncode:
        raise RuntimeError(p.stderr.decode().splitlines()[-1][:100])
    result=json.loads(p.stdout)
    assert len(result['warm'])==3 and result['mode']==mode
    for s in [result['cold'],*result['warm']]:
        assert s['n']==len(result['choices']) and 0<s['first']<=s['wall']
        assert 0<s['p50']<=s['p95']<=s['loop']<=s['wall']
        assert 0<s['rss'][0]<=s['rss'][1] and s['cpu']>0
    return result


def machine():
    return dict(system=platform.system(),kernel=platform.release(),python=platform.python_version(),
                arch=platform.machine(),available_cores=len(os.sched_getaffinity(0)),worker_cores=1,
                cpu=next(s.split(':')[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines()
                         if s.startswith('model name')),blocks=22,primed=3,times='ns',
                rss_kib=['VmRSS','VmHWM','ru_maxrss'])


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('vectors',type=Path)
    ap.add_argument('output',type=Path,nargs='?')
    args=ap.parse_args()
    if not args.vectors.is_file():
        raise SystemExit('need the existing Wink file')
    if not args.output:
        dummy=encoded([dict(id='pilot',query='canyon',masks={'one':3,'critical':1},
                            items=['square','pen','valley','parcel','cinnamon','water','yesterday'])])
        for m in MODES[:4]:
            assert run(m,args.vectors,dummy)['choices'][0][0]=='pilot'
        dummy=encoded([dict(id='pilot',query='unmatched pilot',masks={'one':2,'critical':1},
                            items=['alert-circle','gift'])])
        for m in MODES[4:]:
            first=run(m,args.vectors,dummy)['choices'][0][1]
            assert first==('unknown' if m.startswith('pending') else 'absent')
        print('11 isolated route pilots passed')
        return
    root=args.output
    stimuli=tasks()
    root.mkdir(exist_ok=False)
    host=machine()
    (root/'host.json').write_bytes(encoded(host))
    failed=[]
    for i in range(host['blocks']):
        ordered=inputs(i,stimuli)
        data=encoded(ordered)
        receipt=dict(index=i,ordered=hashlib.sha256(data).hexdigest(),runs=[])
        for mode in order(i):
            try:
                record=run(mode,args.vectors,data)
                response=encoded(record.pop('choices'))
                target=root/(mode+'.json')
                if not target.exists():
                    target.write_bytes(response)
                if response!=target.read_bytes():
                    (root/(mode+f'.changed-{i}.json')).write_bytes(response)
                    failed.append([i,mode,'drift'])
                record['proof']=hashlib.sha256(response).hexdigest()
            except Exception as e:
                record=dict(mode=mode,failed=type(e).__name__)
                failed.append([i,mode,type(e).__name__])
            receipt['runs'].append(record)
            (root/f'block-{i:02}.json').write_bytes(encoded(receipt))
        print(i,'of',host['blocks'],'blocks (zero based),',len(failed),'issues',flush=True)
    (root/'failures.json').write_bytes(encoded(failed))
    if failed:
        raise SystemExit('failed measurements retained')


if __name__=='__main__':
    main()
