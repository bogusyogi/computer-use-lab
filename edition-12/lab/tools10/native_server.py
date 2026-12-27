"""Fixed disposable editor, tool projection compiled from live action descriptors."""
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
            from compiler10 import generate,SETTINGS,SAVE,serve
            records=generate(snapshot)
            app,=list(apps(p.pid))
            def walk(x):
                yield x
                if role(x) not in ('text','button','separator'):
                    for c in children(x):yield from walk(c)
            def entry():
                editors=[x for x in walk(app) if role(x)=='text']
                return editors[0] if len(editors)==1 else None
            if observe:
                from observer import learn
                learn(root,groups,walk,app,role,name,call,pump)
                return
            editor=entry()
            target='Edition 10 controlled draft\n'
            original=path.read_text()
            if not editor or not call(editor,'EditableText','SetTextContents','(s)',target):
                raise RuntimeError('cannot stage disposable draft')
            pump()
            ledger=[]
            done=False
            frozen=False
            def note(g,key,value):
                if key in SETTINGS:ledger.append((key,value.unpack()))
            groups['APPLICATION'].connect('action-state-changed',note)
            def invoke(record,args):
                nonlocal done,frozen
                pump()
                src=record['source']
                group=groups[src['group']]
                key=src['verb']
                op=record['op']
                if frozen or p.poll() is not None or peer!=get('UNIQUE_BUS_NAME') or entry()!=editor:
                    return dict(status='blocked',reason='session')
                if (not group.has_action(key) or typ(group.get_action_parameter_type(key))!=src['parameter']
                        or typ(group.get_action_state_type(key))!=src['state']):
                    return dict(status='blocked',reason='changed contract')
                if op=='save':
                    if done:return dict(status='blocked',reason='spent')
                    if (not group.get_action_enabled(key) or path.read_text()!=original or
                        call(editor,'Text','GetText','(ii)',0,-1)!=target):
                        return dict(status='blocked',reason='precondition')
                    done=True
                    group.activate_action(key,None)
                    pump()
                    verified=path.read_text()==target and not group.get_action_enabled(key)
                    frozen=not verified
                    return dict(status='verified' if verified else 'uncertain',disk_matches=path.read_text()==target,
                                input_count=1)
                old=group.get_action_state(key).unpack()
                if op=='read' or old==args['value']:return dict(status='observed',value=old,input_count=0)
                if not group.get_action_enabled(key):return dict(status='blocked',reason='disabled')
                ledger.clear()
                group.change_action_state(key,GLib.Variant('b',args['value']))
                pump()
                new=group.get_action_state(key).unpack()
                frozen=new!=args['value']
                return dict(status='uncertain' if frozen else 'confirmed_state',before=old,value=new,
                            transitions=list(ledger),input_count=1)
            serve(invoke,records)
    print('LAB_DONE',flush=True)

