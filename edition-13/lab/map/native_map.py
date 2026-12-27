"""Invoked only by the private Xorg / D-Bus harness in ../native/run.py."""
import ctypes as ct
from collections import Counter
from contextlib import ExitStack
import json, time, os
from gi.repository import Gio, GLib
from isolation_study import Focus, prop, xids

def until(fn):
    for _ in range(75):
        try:
            v=fn()
            if v: return v
        except GLib.Error: pass
        time.sleep(.05)
    raise RuntimeError('No stable result for '+fn.__name__)

def measure(root,child,apps,role,name,children,call,bus,raw,registry,daemon):
    # Metadata only. Never run a command obtained from a desktop entry.
    desc=Gio.DesktopAppInfo.new('org.xfce.mousepad.desktop')
    appinfo=dict(id=desc.get_id(),mime=desc.get_supported_types(),actions=desc.list_actions())
    loc=root/'.local/share/applications'
    loc.mkdir(parents=True)
    file=loc/'fixture.desktop'
    def catalog():
        return [(d.get_id(),d.get_name(),d.list_actions()) for p in sorted(loc.glob('*.desktop'))
                if (d:=Gio.DesktopAppInfo.new_from_filename(str(p)))]
    scans=[catalog()]
    for action in ('Inspect','Preview'):
        file.write_text('[Desktop Entry]\nName=Test editor\nType=Application\nExec=/bin/false\n'
                        f'Actions={action};\n[Desktop Action {action}]\nName={action}\nExec=/bin/false\n')
        scans.append(catalog())
    file.unlink()
    scans.append(catalog())
    events=[]
    def receive(conn,sender,path,iface,member,params,user_data):
        if member: events.append(member)
    bus.signal_subscribe(None,"org.a11y.atspi.Event.Window",None,None,None,
                         Gio.DBusSignalFlags.NONE,receive,None)
    reg=("org.a11y.atspi.Registry","/org/a11y/atspi/registry")
    bus.call_sync(*reg,reg[0],"RegisterEvent",GLib.Variant("(sas)",("window",[])),None,0,2000,None)
    def pump():
        ctx=GLib.MainContext.default()
        while ctx.pending():ctx.iteration(False)
    def scan(ref,path=(),depth=0):
        kind=role(ref)
        # Only the test editor is enrolled. Keep control vocabulary, never text content or titles.
        label=name(ref) if kind in ('button','toggle button','menu item','check menu item','menu','radio menu item') else ''
        yield path,kind,label,ref
        if depth<16 and kind not in ('text','separator','button','toggle button'):
            for i,c in enumerate(children(ref)):yield from scan(c,path+(i,),depth+1)
    def states(ref):
        words=call(ref,'Accessible','GetState')
        return [s for i,s in [(1,'active'),(8,'enabled'),(12,'focused'),(15,'iconified'),(25,'showing'),(30,'visible')]
                if words[i//32]&(1<<(i%32))]
    wm=Focus()
    wm.lib.XIconifyWindow.argtypes=[ct.c_void_p,ct.c_ulong,ct.c_int]
    priming=[]
    def activate(target,win):
        assert call(target,"Component","GrabFocus")
        time.sleep(.27)
        got=current()==[win]
        priming.append(got)
        if not got:
            # Do not count priming as model-free background input.
            import gi
            gi.require_version("Gdk","3.0")
            gi.require_version("GdkX11","3.0")
            from gi.repository import Gdk,GdkX11
            obj=GdkX11.X11Window.foreign_new_for_display(Gdk.Display.get_default(),win)
            obj.focus(Gdk.CURRENT_TIME)
            Gdk.flush()
        until(lambda:current()==[win])
    def current():
        return [x for x in xids(0,"_NET_ACTIVE_WINDOW") if x]
    rows=[]
    signatures=[]
    handles=[]
    stages=[]
    path_cache={}
    with child(["xfwm4","--compositor=off","--sm-client-disable"]):
        until(lambda:xids(0,"_NET_SUPPORTING_WM_CHECK"))
        stages.append(dict(stage='before',windows=sum(bool(w) for w in xids(0,'_NET_CLIENT_LIST'))))
        for i in range(3):
            with ExitStack() as stack:
                refs=[]
                for j in range(2):
                    home=root/f'home{i}-{j}'
                    home.mkdir()
                    path=home/'scratch.txt'
                    path.write_text(f'Buffer {j}\n')
                    proc=stack.enter_context(child(['mousepad','--disable-server',str(path)],env=dict(os.environ,HOME=str(home))))
                    def ready():
                        fs=[f for app in apps(proc.pid) for f in children(app) if role(f)=='frame']
                        ws=[w for w in xids(0,'_NET_CLIENT_LIST') if prop(w,'_NET_WM_PID').endswith('= '+str(proc.pid))]
                        if len(fs)==len(ws)==1:return fs[0],ws[0]
                    f,w=until(ready)
                    time.sleep(.25)
                    nodes=list(scan(f))
                    entry,=[x for x in nodes if x[1]=='text']
                    save,=[x for x in nodes if x[1:3]==('button','Save')]
                    if i==j==0:
                        shape=[dict(path=list(p),role=k,label=n) for p,k,n,_ in nodes]
                        path_cache={'entry':entry[0],'save':save[0]}
                    signatures.append(sum((p,k,n) in {(tuple(z['path']),z['role'],z['label']) for z in shape}
                                         for p,k,n,_ in nodes))
                    handles.append(save[3])
                    refs.append((f,w,entry[3],save[3],path))
                f,w,view,save,path=refs[0]
                other=refs[1]
                def follow(which):
                    v=f
                    for index in path_cache[which]:v=children(v)[index]
                    return v
                for mode in ('front','behind','minimized'):
                    activate(view,w)
                    if mode=='behind':activate(other[2],other[1])
                    if mode=='minimized':
                        assert wm.lib.XIconifyWindow(wm.display,w,0)
                        wm.lib.XSync(wm.display,0)
                        until(lambda:'_NET_WM_STATE_HIDDEN' in prop(w,'_NET_WM_STATE'))
                    time.sleep(.15)
                    pump()
                    before=current()
                    fs,vs=states(f),states(view)
                    hidden='_NET_WM_STATE_HIDDEN' in prop(w,'_NET_WM_STATE')
                    windows=sum(bool(w) for w in xids(0,'_NET_CLIENT_LIST'))
                    wm.watch(w)
                    wm.events(w)
                    # fixture oracle against fresh frame traversal, no old handle reused
                    now=list(scan(f))
                    e=follow('entry')
                    b=follow('save')
                    assert (e,b)==(view,save) and name(b)=='Save' and role(b)=='button'
                    new=f'Version {i} {mode}\n'
                    edit=call(e,'EditableText','SetTextContents','(s)',new)
                    reply=call(b,'Action','DoAction','(i)',0)
                    time.sleep(.38)
                    pump()
                    rows.append(dict(run=i,mode=mode,nodes=len(now),mapped=(e==view and b==save),
                        active=before==[w],other_active=before==[other[1]],hidden=hidden,
                        frame_state=fs,entry_state=vs,windows=windows,edit=edit,reply=reply,
                        saved=path.read_text()==new,other_intact=other[4].read_text()=='Buffer 1\n',
                        same_active=current()==before,focus_events=wm.events(w),
                        still_hidden='_NET_WM_STATE_HIDDEN' in prop(w,'_NET_WM_STATE')))
            time.sleep(.18)
            pump()
            stages.append(dict(stage='closed',windows=sum(bool(w) for w in xids(0,'_NET_CLIENT_LIST'))))
    wm.close()
    summary=dict(priming=priming,state_counts=Counter(events),shape=len(shape),matches=signatures,
                 distinct_handles=len(set(handles)),saves=sum(r['saved'] for r in rows))
    (root/'measurements.json').write_text(json.dumps(dict(descriptor=appinfo,scans=scans,stages=stages,
                      shape=shape,locators=path_cache,rows=rows,summary=summary)))

