"""Inspect the public action groups of the editor launched in this disposable session."""
from gi.repository import Gio,GLib
from isolation_study import prop,xids
from native_map import until
import time,json

def measure(root,child,apps,role,name,children,call,session,raw,daemon):
    def pump():
        ctx=GLib.MainContext.default()
        for i in range(40):
            while ctx.pending():ctx.iteration(False)
            time.sleep(.008)
    with child(['xfwm4','--compositor=off','--sm-client-disable']):
        until(lambda:xids(0,'_NET_SUPPORTING_WM_CHECK'))
        path=root/'scratch.txt'
        path.write_text('isolated text\n')
        with child(['mousepad',str(path)]) as p:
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
            summary={k:len(v) for k,v in snapshot.items()}
            a=groups['APPLICATION']
            window=groups['WINDOW']
            keys=['preferences.view.'+k for k in ('word-wrap','auto-indent','show-line-numbers')]
            def walk(x):
                yield x
                if role(x) not in ['text','button','separator']:
                    for c in children(x):yield from walk(c)
            app,=list(apps(p.pid))
            nodes=list(walk(app))
            text,=[x for x in nodes if role(x)=='text']
            controls={name(x):x for x in nodes if 'menu item' in role(x) and
                       name(x) in ['Word Wrap','Line Numbers','Auto Indent','Save']}
            def sample():
                pump()
                return dict(settings={k:a.get_action_state(k).unpack() for k in keys},
                            flags={k:call(x,'Accessible','GetState') for k,x in controls.items()},
                            save=window.get_action_enabled('file.save'))
            turns=[]
            for k in keys:
                before=sample()
                old=before['settings'][k]
                assert type(old)==bool and a.get_action_enabled(k)
                a.change_action_state(k,GLib.Variant('b',not old))
                changed=sample()
                a.change_action_state(k,GLib.Variant('b',old))
                reset=sample()
                turns.append(dict(key=k,before=before,changed=changed,reset=reset))
            trials=[]
            for i in range(3):
                target=f'probe {i}\n'
                start=sample()
                assert call(text,'EditableText','SetTextContents','(s)',target)
                dirty=sample()
                if dirty['save']:window.activate_action('file.save',None)
                end=sample()
                trials.append(dict(initial=start['save'],dirty=dirty['save'],after=end['save'],
                                   saved=path.read_text()==target,flags=[s['flags']['Save'] for s in (start,dirty,end)]))
            summary.update(file_trials=trials)
            (root/'measurements.json').write_text(json.dumps(dict(summary=summary,snapshot=snapshot,turns=turns)))

