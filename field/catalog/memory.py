"""Process-local working sets, observed outside only the workers created here."""
from collections import defaultdict
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from run import execute,sequence,workspace,local
from cases import SIZES,ARMS,oracle
from score import score,dist


def sample(pid):
    target=Path('/proc')/str(pid)/'status'
    values={s.split(':')[0]:int(s.split()[1]) for s in target.read_text().splitlines() if s.startswith(('VmHWM:','VmRSS:'))}
    return [values['VmRSS'],values['VmHWM']]


def controls():
    out=[]
    with workspace() as temp:
        for i in range(3):
            for n in [0,32][::1 if i%2==0 else -1]:
                # Parent retains its own allocation until the measured child has exited.
                pad=bytearray(n*1024*1024)
                p=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--probe'],
                    cwd=temp,text=True,env=local(temp),capture_output=True,check=True,timeout=15)
                out.append([i,n,len(pad),*json.loads(p.stdout)])
                del pad
    return out


def measure(out):
    with (out/'control.json').open('x') as f:print(json.dumps(controls()),file=f)
    for i in range(3):
        for size in SIZES[::1 if i%2==0 else -1]:
            for name in sequence(2*i):
                readings=[]
                def capture(pid,obs):
                    readings.append([*sample(pid),obs['peak_kib']])
                d=execute(size,name,36,capture)
                answers=[row[1]['got'] for row in d['trace']]
                with (out/f'm{i}-{size}-{name}.json').open('x') as f:
                    print(json.dumps([size,name,readings,answers],separators=(',',':')),file=f)
                print(i,size,name,len(readings),flush=True)


def verify(out):
    controls=json.loads((out/'control.json').read_text())
    assert len(controls)==6 and len(list(out.glob('m*.json')))==36
    metrics=defaultdict(lambda:defaultdict(list))
    for i in range(3):
        for size in SIZES:
            template=oracle(size)
            for method in ARMS:
                n,name,memory,answers=json.loads((out/f'm{i}-{size}-{method}.json').read_text())
                assert n==size and name==method and len(memory)==37 and len(answers)==36
                assert all(0<rss<=high and inherited>0 for rss,high,inherited in memory)
                assert memory[-1][1]==max(m[1] for m in memory)
                m=metrics[f'{size}/{method}']
                for phase,row in (('first',memory[0]),('idle',memory[1]),('warm',memory[-1])):
                    for label,x in zip(('rss','hwm','rusage'),row,strict=True):m[phase+'_'+label].append(x)
                hits=0
                for a,(step,x,y) in zip(answers,template,strict=True):
                    marks=score(a,x,y,[1,2 if step['name']=='switch_focus' else 1])
                    hits+=marks['exact']
                m['exact'].append(hits)
    return dict(control=controls,readings={k:{n:dist(s) for n,s in group.items()} for k,group in metrics.items()})


if __name__=='__main__':
    if sys.argv[1]=='--probe':print(json.dumps([*sample('self'),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss]))
    elif sys.argv[2:]==['--check']:print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,indent=1))
    else:
        folder=Path(sys.argv[1])
        folder.mkdir()
        measure(folder)
