"""Bridge to the unchanged ../paired/counter.py on a private desktop (desktop.py).

The device may only use the socket (look, press), which sees AT-SPI and nothing else.
The lab host uses stdin (reset, trace, drain), which reaches the independent observer inside the fixture.
"""
import json,os,re,select,socket,subprocess as sp,sys,time
from pathlib import Path
from desktop import HERE,atspi,child,private
from lines import Lines
def inner(path):
    x=atspi()
    call,role,name,walk=x.call,x.role,x.name,x.walk
    with child(['xfwm4','--compositor=off','--sm-client-disable'],stdout=sp.DEVNULL,stderr=sp.DEVNULL),child([os.environ['CU_GI_PYTHON'],'-B',str(HERE.parent/'paired/counter.py')],stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1) as app:
        def observer(*q):
            app.stdin.write(json.dumps(q)+'\n')
            if not select.select([app.stdout],[],[],5)[0]:raise TimeoutError('observer')
            return json.loads(app.stdout.readline())
        for _ in range(100):
            try:
                me=x.app(app.pid)
                if me and sum(role(n)=='button' for n in walk(me))==2:break
            except x.Error:pass
            time.sleep(.05)
        else:raise SystemExit('fixture did not appear')
        def find(key):
            """Current AT-SPI tree only. The label after a button shows its count."""
            nodes=[(n,role(n),name(n)) for n in walk(me)]
            hits=[i for i,(_,r,v) in enumerate(nodes) if r=='button' and v==key]
            if len(hits)!=1:return None
            return nodes[hits[0]][0],int(next(v for _,r,v in nodes[hits[0]+1:] if r=='label'))
        life=f'{app.pid}{me[0]}'
        def device(q):
            verb,key,*rest=q
            hit=find(key)
            if verb=='look':return dict(instance=life,value=hit[1]) if hit else None
            if verb=='press':
                if not hit or rest[0]!=life:return 'stale'
                return 'sent' if call(hit[0],'Action','DoAction','(i)',0) else 'stale'
            raise ValueError(verb)
        def host(q):
            if q[0]=='reset':
                assert re.fullmatch('[a-z]+-[0-9]{4}',q[1]) and type(q[2])==bool
                r=observer(*q)
                for _ in range(100):
                    if (h:=find(q[1])) and h[1]==0:return r
                    time.sleep(.01)
                raise TimeoutError('AT-SPI did not follow the reset')
            if q[0] in ('trace','drain'):return observer(q[0])
            raise ValueError(q[0])
        with socket.socket(socket.AF_UNIX) as s:
            s.bind(path)
            os.chmod(path,0o600)
            s.listen(16)
            print('LAB '+json.dumps('ready'),flush=True)
            while True:
                for f in select.select([sys.stdin,s],[],[])[0]:
                    if f is sys.stdin:
                        line=sys.stdin.readline()
                        if not line:
                            os.unlink(path)
                            return
                        print('LAB '+json.dumps(host(json.loads(line))),flush=True)
                    else:
                        c,_=s.accept()
                        with c:
                            c.settimeout(5)
                            try:
                                q=json.loads(c.makefile().readline())
                                c.sendall(json.dumps(device(q)).encode()+b'\n')
                            except (OSError,ValueError,x.Error) as e:print('device call',type(e).__name__,file=sys.stderr,flush=True)
class Gtk:
    """Host handle. Same three verbs as Browser in harness.py."""
    name='gtk'
    def __init__(self,folder):
        self.path=str(Path(folder)/'gtk.sock')
        self.p=sp.Popen([sys.executable,'-B',__file__,self.path],stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        self.lines=Lines(self.p,'LAB ')   # Desktop services share this stdout.
        assert self.lines.next(30)=='ready'
    def ask(self,*q):
        self.p.stdin.write(json.dumps(q)+'\n')
        return self.lines.next(15)
    def restart(self):
        """A new application process, so input queued in the old one is gone."""
        self.close()
        self.__init__(Path(self.path).parent)
    def reset(self,object,hold):self.ask('reset',object,hold)
    def drain(self):self.ask('drain')
    def trace(self):
        t=self.ask('trace')
        return dict(object=t['key'],count=t['values'][0],inputs=[[k,None] for k in t['clicks']],commits=[[k,None] for k,_ in t['changes']],pending=t['pending'],decoy=t['values'][1])
    def close(self):
        self.p.stdin.close()
        self.p.wait(15)
if __name__=='__main__':
    if sys.argv[1]=='inner':inner(sys.argv[2])
    else:private(__file__,'inner',sys.argv[1])
