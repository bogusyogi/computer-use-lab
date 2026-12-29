"""Read the same two pages long enough to see late accessibility changes in a clean session."""
from diagnostic import HERE,isolated,require_private
import sys,time,json
import subprocess

def examine(python,pos):
    from system import Observer,GLib,Incomplete,has,SELECTED
    r=Observer()
    with subprocess.Popen([python,'-B',str(HERE/'watch.py'),'producer',str(pos)],stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,text=True) as p:
        def ask(k,v=None):
            p.stdin.write(json.dumps([k,v])+'\n')
            p.stdin.flush()
            if k!='done':return json.loads(p.stdout.readline())
        try:
            ask('fresh')
            base=ask('edit','steady')
            for ms in (0,600,1050,1800,2600):
                gap=base+ms*1000000-time.monotonic_ns()
                if gap>0:time.sleep(gap/1e9)
                frame,body,bar,_=r.locate()
                tabs=[(r.name(n),has(r.state(n),SELECTED)) for n in r.children(bar) if r.role(n)=='page tab']
                docs=[r.name(n) for n in r.children(body) if r.role(n)=='document web']
                try:f=r.read().observed['doc']
                except Incomplete as e:f=str(e)
                except GLib.Error as e:f='transport '+str(e.code)
                print(ms,pos,tabs,docs,f,flush=True)
        finally:
            ask('done')
            p.wait(timeout=8)
if __name__=='__main__':
    if len(sys.argv)==1:isolated(['/usr/bin/python3','-B',__file__,sys.executable])
    else:
        require_private()
        examine(sys.argv[1],0)
