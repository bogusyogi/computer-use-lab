"""Sample worker image HWM after exec, independent of the launcher's RSS."""
from run import *
def hwm(p):
    return {s.split(':')[0]:int(s.split()[1]) for s in Path('/proc',str(p.pid),'status').read_text().splitlines()
            if s.startswith(('VmHWM:','VmRSS:'))}
def main(source):
    with tempfile.TemporaryDirectory(dir=here) as folder:
        cmd=lambda arm:[sys.executable,'-B',str(here/'stream.py'),arm,source,folder+'/index']
        subprocess.run(cmd('build'),check=True,stdout=subprocess.DEVNULL)
        for arm in arms:
            with subprocess.Popen(cmd(arm),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
                def ask(q):
                    print(json.dumps(q),file=p.stdin,flush=True)
                    return json.loads(p.stdout.readline())
                ask(None)
                samples={'ready':hwm(p)}
                saved={(name,id):(a,b) for name,id,a,b,*_ in map(json.loads,(here/'raw'/(arm+'.jsonl')).read_text().splitlines())}
                for name in ('point3','point2','point','preview'):
                    items=stimuli() if name=='preview' else [dict(task=t) for t in load(name)[0]]
                    for row in items:
                        t=row['task']
                        a=ask(t)
                        b=ask(dict(t,said=row['reply'])) if name=='preview' and a=='ask' else None
                        assert (a,b)==saved.pop((name,t['id']))
                    ask(None)
                    samples[name]=hwm(p)
                assert not saved
                print(json.dumps(dict(arm=arm,kib=samples)),flush=True)
            assert p.returncode==0
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    main(sys.argv[1])
