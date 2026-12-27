"""Post-hoc two-editor challenge. Private desktop only."""
from isolation_study import Focus,prop,xids
from gi.repository import Gio,GLib
from collections import Counter
import os,time,re,ctypes as ct,json

def measure(root,child,apps,role,name,children,call,session,raw,daemon,packages):
    x=Focus()
    x.lib.XKeysymToKeycode.argtypes=[ct.c_void_p,ct.c_ulong]
    fake=ct.CDLL("libXtst.so.6").XTestFakeKeyEvent
    fake.argtypes=[ct.c_void_p,ct.c_uint,ct.c_int,ct.c_ulong]
    def key(code,ctrl=False):
        seq=[0xffe3,code] if ctrl else [code]
        for down,keys in [(1,seq),(0,seq[::-1])]:
            for k in keys:
                assert fake(x.display,x.lib.XKeysymToKeycode(x.display,k),down,0)
        x.lib.XSync(x.display,0)
        time.sleep(.1)
    def pump():
        c=GLib.MainContext.default()
        for _ in range(24):
            while c.pending():c.iteration(False)
            time.sleep(.01)
    def walk(a,depth=0):
        if depth>15:return
        yield a
        if role(a) not in ('text','button','separator','table','tree table'):
            for b in children(a):yield from walk(b,depth+1)
    def run(app,route,i):
        row={'app':app,'route':route,'case':i,'sent':False}
        home=root/(app+route+str(i))
        home.mkdir()
        path=home/'target.txt'
        path.write_text('seed\n')
        sibling=home/'untouched.txt'
        sibling.write_text('keep\n')
        env=dict(os.environ,HOME=str(home))
        exe=app
        if app!='mousepad':
            base=packages/('old' if app=='legacy' else 'apps')/'usr'
            exe=str(base/'bin'/('mousepad' if app=='legacy' else app))
            env.update(LD_LIBRARY_PATH=str(base/'lib/x86_64-linux-gnu'),XDG_DATA_DIRS=str(base/'share')+':/usr/share')
            if app=='legacy':env['GSETTINGS_SCHEMA_DIR']=str(base/'share/glib-2.0/schemas')
        with child([exe,str(path)],env=env) as p:
            def owner():
                wins=[w for w in xids(0,'_NET_ACTIVE_WINDOW')[:1] if w]
                if len(wins)!=1 or not prop(wins[0],'_NET_WM_PID').endswith('= '+str(p.pid)):return None
                if 'target.txt' not in prop(wins[0],'_NET_WM_NAME'):return None
                return wins[0]
            for _ in range(35):
                if p.poll()!=None:break
                if owner():break
                time.sleep(.1)
            time.sleep(.25)
            w=owner()
            if not w:return dict(row,status='no_target')
            letter='xyz'[i]
            key(ord('a'),True)
            if owner()!=w:return dict(row,status='lost_owner')
            key(ord(letter))
            pump()
            if path.read_text()!='seed\n' or owner()!=w:return dict(row,status='precondition')
            nodes=[a for top in apps(p.pid) for a in walk(top)]
            picks=[a for a in nodes if role(a)=='menu item' and name(a)=='Save']
            if len(picks)!=1:return dict(row,status="unresolved")
            second=home/'second'
            second.mkdir()
            env2=dict(os.environ,HOME=str(second))
            with child(['mousepad','--disable-server',str(sibling)],env=env2) as other:
                def front():
                    return next(iter(xids(0,'_NET_ACTIVE_WINDOW')),None)
                for _ in range(50):
                    pump()
                    active=front()
                    if active and active!=w and prop(active,'_NET_WM_PID').endswith('= '+str(other.pid)):break
                else:return dict(row,status='no_switch')
                key(ord('a'),True)
                key(ord('q'))
                pump()
                texts=[v for a in apps(other.pid) for v in walk(a) if role(v)=='text']
                assert len(texts)==1 and call(texts[0],'Text','GetText','(ii)',0,-1).strip()=='q'
                assert front()==active and path.read_text()=='seed\n' and sibling.read_text()=='keep\n'
                if route=='shortcut':
                    key(ord('s'),True)
                    row['sent']=True
                elif route=='guarded':
                    if owner()==w:raise RuntimeError('ambiguous')
                else:
                    row['reply']=call(picks[0],'Action','DoAction','(i)',0)
                    row['sent']=True
                time.sleep(.5)
                row.update(kept_active=front()==active,first=path.read_text(),second=sibling.read_text())
                row['status']=('wrong' if row['second']!='keep\n' else 'verified' if row['first'].strip()==letter else 'held' if not row['sent'] else 'unverified')
                return row
    rows=[]
    with child(['xfwm4','--compositor=off','--sm-client-disable']):
        time.sleep(.7)
        for i in range(3):
            for app in ('l3afpad','geany'):
                for route in ('menu','guarded','shortcut'):
                    try:r=run(app,route,i)
                    except Exception as e:r=dict(app=app,route=route,case=i,status='error',error=type(e).__name__)
                    print(r,flush=True)
                    rows.append(r)
    x.close()
    (root/'measurements.json').write_text(json.dumps(dict(rows=rows,summary=dict(Counter(r['status'] for r in rows)))))

