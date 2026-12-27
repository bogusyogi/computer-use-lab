"""Private Xorg, session bus and AT-SPI around the unchanged ../paired/counter.py. Refuses to run as root.

The device may only use the socket (look, press), which sees AT-SPI and nothing else.
The lab host uses stdin (reset, trace, drain), which reaches the independent observer inside the fixture.
"""
import json,os,random,re,secrets,select,shutil,socket,subprocess as sp,sys,tempfile,time
from contextlib import contextmanager
from pathlib import Path
from lines import Lines
HERE=Path(__file__).resolve().parent
GI=os.environ.get('CU_GI_PYTHON','/usr/bin/python3')
@contextmanager
def child(args,**k):
    p=sp.Popen(args,**k)
    try:yield p
    finally:
        if p.poll() is None:
            p.terminate()
            try:p.wait(3)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()
def outer(path):
    if os.geteuid()==0:raise SystemExit('run as an unprivileged user')
    with tempfile.TemporaryDirectory(prefix='mousepad-study-') as home:   # counter.py insists on this name.
        home=Path(home)
        (home/'runtime').mkdir(mode=0o700)
        (home/'auth').touch(mode=0o600)
        n=next(n for n in random.SystemRandom().sample(range(111,990),64) if not os.path.exists(f'/tmp/.X{n}-lock') and not os.path.exists(f'/tmp/.X11-unix/X{n}'))
        env=dict(HOME=str(home),TMPDIR=str(home),PATH='/usr/bin:/bin',LC_ALL='C.UTF-8',DISPLAY=f':{n}',XAUTHORITY=str(home/'auth'),XDG_RUNTIME_DIR=str(home/'runtime'),
                 GDK_BACKEND='x11',GSETTINGS_BACKEND='memory',CU_GI_PYTHON=GI)
        shutil.copyfile(HERE.parent/'native/dummy.conf',home/'dummy.conf')
        k=dict(cwd=home,env=env)
        sp.run(['xauth','-q'],input=f'add :{n} . {secrets.token_hex(16)}\n',text=True,check=True,**k)
        with child(['/usr/lib/xorg/Xorg',f':{n}','-config',str(home/'dummy.conf'),'-logfile',str(home/'x.log'),'-auth',str(home/'auth'),'-nolisten','tcp','-noreset','-novtswitch','-sharevts'],
                   stdout=sp.DEVNULL,stderr=sp.DEVNULL,stdin=sp.DEVNULL,**k) as x:
            for _ in range(200):
                if x.poll() is not None:raise SystemExit('private display failed: '+(home/'x.log').read_text()[-600:])
                if sp.run(['xdpyinfo'],stdout=sp.DEVNULL,stderr=sp.DEVNULL,**k).returncode==0:break
                time.sleep(.05)
            with child(['dbus-run-session','--',GI,'-B',__file__,'inner',path],**k) as p:raise SystemExit(p.wait())
def inner(path):
    home=Path.cwd()
    assert home.name.startswith('mousepad-study-') and os.environ['HOME']==str(home)
    from gi.repository import Gio,GLib
    def raw(bus,ref,iface,method,sig=None,*args):
        return bus.call_sync(*ref,iface,method,GLib.Variant(sig,args) if sig else None,None,0,2000,None).unpack()[0]
    props='org.freedesktop.DBus.Properties'
    session=Gio.bus_get_sync(Gio.BusType.SESSION)
    a11y=('org.a11y.Bus','/org/a11y/bus')
    session.call_sync(*a11y,props,'Set',GLib.Variant('(ssv)',('org.a11y.Status','IsEnabled',GLib.Variant('b',True))),None,0,2000,None)
    F=Gio.DBusConnectionFlags
    bus=Gio.DBusConnection.new_for_address_sync(raw(session,a11y,a11y[0],'GetAddress'),F.AUTHENTICATION_CLIENT|F.MESSAGE_BUS_CONNECTION)
    root=('org.a11y.atspi.Registry','/org/a11y/atspi/accessible/root')
    daemon=('org.freedesktop.DBus','/org/freedesktop/DBus')
    call=lambda ref,i,*a:raw(bus,ref,'org.a11y.atspi.'+i,*a)
    # AT-SPI 2.56 says "button" where 2.52 says "push button".
    role=lambda r:dict([('push button','button')]).get(v:=call(r,'Accessible','GetRoleName'),v)
    name=lambda r:raw(bus,r,props,'Get','(ss)','org.a11y.atspi.Accessible','Name')
    def walk(r):
        yield r
        for c in call(r,'Accessible','GetChildren'):yield from walk(c)
    with child(['xfwm4','--compositor=off','--sm-client-disable'],stdout=sp.DEVNULL,stderr=sp.DEVNULL),child([os.environ['CU_GI_PYTHON'],'-B',str(HERE.parent/'paired/counter.py')],stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1) as app:
        def mine():
            for a in call(root,'Accessible','GetChildren'):
                try:
                    if raw(bus,daemon,daemon[0],'GetConnectionUnixProcessID','(s)',a[0])==app.pid:return a
                except GLib.Error:pass
        def observer(*x):
            app.stdin.write(json.dumps(x)+'\n')
            if not select.select([app.stdout],[],[],5)[0]:raise TimeoutError('observer')
            return json.loads(app.stdout.readline())
        for _ in range(100):
            try:
                me=mine()
                if me and sum(role(n)=='button' for n in walk(me))==2:break
            except GLib.Error:pass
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
                            except (OSError,ValueError,GLib.Error) as e:print('device call',type(e).__name__,file=sys.stderr,flush=True)
class Gtk:
    """Host handle. Same three verbs as Browser in harness.py."""
    name='gtk'
    def __init__(self,folder):
        self.path=str(Path(folder)/'gtk.sock')
        self.p=sp.Popen([sys.executable,'-B',__file__,'outer',self.path],stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        self.lines=Lines(self.p,'LAB ')   # Desktop services share this stdout.
        assert self.lines.next(30)=='ready'
    def ask(self,*q):
        self.p.stdin.write(json.dumps(q)+'\n')
        return self.lines.next(15)
    def reset(self,object,hold):self.ask('reset',object,hold)
    def drain(self):self.ask('drain')
    def trace(self):
        t=self.ask('trace')
        return dict(object=t['key'],count=t['values'][0],inputs=[[k,None] for k in t['clicks']],commits=[[k,None] for k,_ in t['changes']],pending=t['pending'],decoy=t['values'][1])
    def close(self):
        self.p.stdin.close()
        self.p.wait(15)
if __name__=='__main__':dict(outer=outer,inner=inner)[sys.argv[1]](sys.argv[2])
