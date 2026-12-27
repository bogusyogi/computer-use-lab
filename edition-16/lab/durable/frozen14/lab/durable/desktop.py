"""A disposable desktop: private Xorg, session bus and AT-SPI. Refuses to run as root."""
import contextlib,os,random,secrets,shutil,subprocess as sp,tempfile,time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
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
def private(script,*args):
    """Run one script with the system GI Python inside a fresh desktop. Exits with its status."""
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
            with child(['dbus-run-session','--',GI,'-B',str(script),*map(str,args)],**k) as p:raise SystemExit(p.wait())
@contextlib.contextmanager
def display():
    """A private Xorg for a lab program that needs a screen but no session bus. Yields its environment."""
    if os.geteuid()==0:raise SystemExit('run as an unprivileged user')
    with tempfile.TemporaryDirectory(prefix='cu-x-') as home:
        home=Path(home)
        (home/'runtime').mkdir(mode=0o700)
        (home/'auth').touch(mode=0o600)
        n=next(n for n in random.SystemRandom().sample(range(111,990),64) if not os.path.exists(f'/tmp/.X{n}-lock') and not os.path.exists(f'/tmp/.X11-unix/X{n}'))
        env=dict(HOME=str(home),TMPDIR=str(home),PATH='/usr/bin:/bin',LC_ALL='C.UTF-8',DISPLAY=f':{n}',XAUTHORITY=str(home/'auth'),XDG_RUNTIME_DIR=str(home/'runtime'),GDK_BACKEND='x11',GSETTINGS_BACKEND='memory',NO_AT_BRIDGE='1')
        shutil.copyfile(HERE.parent/'native/dummy.conf',home/'dummy.conf')
        k=dict(cwd=home,env=env)
        sp.run(['xauth','-q'],input=f'add :{n} . {secrets.token_hex(16)}\n',text=True,check=True,**k)
        with child(['/usr/lib/xorg/Xorg',f':{n}','-config',str(home/'dummy.conf'),'-logfile',str(home/'x.log'),'-auth',str(home/'auth'),'-nolisten','tcp','-noreset','-novtswitch','-sharevts'],
                   stdout=sp.DEVNULL,stderr=sp.DEVNULL,stdin=sp.DEVNULL,**k) as x:
            for _ in range(200):
                if x.poll() is not None:raise SystemExit('private display failed')
                if sp.run(['xdpyinfo'],stdout=sp.DEVNULL,stderr=sp.DEVNULL,**k).returncode==0:break
                time.sleep(.05)
            yield env
def atspi():
    """Raw AT-SPI calls on the private bus. Never attaches to an ambient desktop."""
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
    def app(pid):
        for a in call(root,'Accessible','GetChildren'):
            try:
                if raw(bus,daemon,daemon[0],'GetConnectionUnixProcessID','(s)',a[0])==pid:return a
            except GLib.Error:pass
    return SimpleNamespace(call=call,role=role,name=name,walk=walk,app=app,Error=GLib.Error)
