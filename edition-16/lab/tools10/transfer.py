"""Transfer a save hypothesis to one disposable Inkscape window."""
from gi.repository import Gio,GLib
from isolation_study import prop,xids
from native_map import until
import time,json

def measure(root,child,apps,role,name,children,call,session,raw,daemon,observe=False):
    def pump():
        ctx=GLib.MainContext.default()
        for i in range(40):
            while ctx.pending():ctx.iteration(False)
            time.sleep(.008)
    with child(['xfwm4','--compositor=off','--sm-client-disable']):
        until(lambda:xids(0,'_NET_SUPPORTING_WM_CHECK'))
        path=root/'drawing.svg'
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><rect id="rect1" x="10" y="10" width="20" height="20"/></svg>')
        with child(['inkscape',str(path)]) as p:
            win=until(lambda:next((w for w in xids(0,'_NET_CLIENT_LIST') if w and
                      prop(w,'_NET_WM_PID').endswith('= '+str(p.pid))),None))
            def get(field):
                return prop(win,'_GTK_'+field).split('"')[1]
            peer=get('UNIQUE_BUS_NAME')
            assert raw(session,daemon,daemon[0],'GetConnectionUnixProcessID','(s)',peer)==p.pid
            groups={}
            snapshot={}
            for field in ['APPLICATION','WINDOW']:
                route=get(field+'_OBJECT_PATH')
                group=Gio.DBusActionGroup.get(session,peer,route)
                group.list_actions()
                pump()
                groups[field]=group
                def typ(x):return x.dup_string() if x is not None else None
                snapshot[field]=[dict(action=a,enabled=group.get_action_enabled(a),
                    parameter=typ(group.get_action_parameter_type(a)),state=typ(group.get_action_state_type(a)))
                    for a in sorted(group.list_actions())]
            from xml.etree import ElementTree as ET
            import re
            def shapes():
                return len(list(ET.parse(path).iter('{http://www.w3.org/2000/svg}rect')))
            def terms(n):return tuple(x for x in re.split('[.-]',n) if x not in ['file','document'])
            source='file.save'
            candidates=[x['action'] for x in snapshot['WINDOW'] if x['parameter'] is None
                        and terms(x['action'])==terms(source)]
            assert candidates==['document-save']
            def invoke(g,k):
                if (p.poll() is not None or peer!=get('UNIQUE_BUS_NAME') or
                    not groups[g].get_action_enabled(k) or groups[g].get_action_parameter_type(k)):
                    raise RuntimeError('stale or unsupported')
                groups[g].activate_action(k,None)
                pump()
            time.sleep(.75)
            trials=[]
            for _ in range(3):
                n=shapes()
                invoke('WINDOW','select-all')
                invoke('APPLICATION','duplicate')
                pending=shapes()
                invoke('WINDOW',candidates[0])
                final=shapes()
                trials.append(dict(before=n,pending=pending,after=final,
                                   neighbors=sorted(x.name for x in root.glob('*.svg'))))
                if final!=2*n:break
            summary=dict(groups={k:len(v) for k,v in snapshot.items()},candidates=candidates,trials=trials)
            (root/'measurements.json').write_text(json.dumps(dict(summary=summary,snapshot=snapshot)))

