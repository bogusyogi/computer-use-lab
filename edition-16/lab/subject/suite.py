"""Called from the private Xorg/dbus-run-session worker only."""
from gi.repository import Gio, GLib
from isolation_study import prop, xids
from collections import Counter
from types import SimpleNamespace
import time, json, sys, os, random
from pathlib import Path

def pump(seconds=0):
    limit=time.monotonic()+seconds
    ctx=GLib.MainContext.default()
    while True:
        while ctx.pending():ctx.iteration(False)
        if time.monotonic()>=limit:break
        time.sleep(.006)

def wait(fn,t=4):
    limit=time.monotonic()+t
    while time.monotonic()<limit:
        try:
            value=fn()
            if value:return value
        except (GLib.Error,IndexError):pass
        pump(.025)
    raise RuntimeError('timeout '+fn.__name__)

def measure(mode,root,child,apps,role,name,children,call,session,raw,daemon,bus):
    def walk(x,skip=('text','button','separator'),d=0):
        yield x
        if d<16 and role(x) not in skip:
            for y in children(x):yield from walk(y,skip,d+1)
    def windows(pid):
        return [w for w in xids(0,'_NET_CLIENT_LIST') if w and prop(w,'_NET_WM_PID').endswith('= '+str(pid))]
    def group(w,pid,scope='WINDOW'):
        def read(k):return prop(w,'_GTK_'+k).split('"')[1]
        peer=read('UNIQUE_BUS_NAME')
        assert raw(session,daemon,daemon[0],'GetConnectionUnixProcessID','(s)',peer)==pid
        g=Gio.DBusActionGroup.get(session,peer,read(scope+'_OBJECT_PATH'))
        wait(g.list_actions)
        return g
    def selected(book):
        return call(book,'Selection','GetSelectedChild','(i)',0)
    def set_text(x,s):
        assert call(x,'EditableText','SetTextContents','(s)',s)
    def text(x):return call(x,'Text','GetText','(ii)',0,-1)
    def output(r):
        (root/'measurements.json').write_text(json.dumps(r,ensure_ascii=False))
    ctx=SimpleNamespace(**locals(),pump=pump,wait=wait)
    with child(['xfwm4','--compositor=off','--sm-client-disable']):
        wait(lambda:xids(0,'_NET_SUPPORTING_WM_CHECK'))
        if mode.startswith('tabs'):
            import tabs
            output(tabs.study(ctx,mode))
        elif mode.startswith("geany"):
            import geany
            output(geany.study(ctx,mode))
        elif mode=='paired':
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'paired'))
            import bridge
            bridge.serve(ctx)
        elif mode.startswith('extended-'):
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'extended'))
            import lens
            output(lens.measure(ctx,mode[9:]))
        else:
            raise ValueError('unknown study')

