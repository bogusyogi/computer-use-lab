"""Mousepad. A resolved control, a selected tab, a named text widget and an immutable byte string are distinct."""
import time, os, random, hashlib, json, traceback
from collections import Counter
from gi.repository import GLib,Gio

def publish_once(folder, name, data):
    """Publish one immutable copy inside this private, single-owner directory."""
    tmp=folder/'.partial'
    with tmp.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp,folder/name)
    except FileExistsError:
        return 'occupied'
    finally:
        tmp.unlink()
    return 'created'

def study(c,mode):
    events=[]
    reg=("org.a11y.atspi.Registry","/org/a11y/atspi/registry")
    def recv(conn,sender,path,iface,member,params,data):
        if member=='SelectionChanged':events.append((sender,path))
    c.bus.signal_subscribe(None,"org.a11y.atspi.Event.Object","SelectionChanged",None,None,
                         Gio.DBusSignalFlags.NONE,recv,None)
    c.bus.call_sync(*reg,reg[0],"RegisterEvent",GLib.Variant("(sas)",("object:selection-changed",[])),None,0,2000,None)
    def trial(row):
        i=row['id']
        route,change=row['route'],row['change']
        folder=c.root/f"pair{i}"
        paths=[folder/n/('same.txt' if row['twins'] else n+'.txt') for n in ('left','right')]
        for p in paths:p.parent.mkdir(parents=True)
        old=['left0\n','right0\n']
        wanted=[row['draft']+'\n','other\n']
        for p,s in zip(paths,old):p.write_text(s)
        def disk():return [p.read_bytes().decode() for p in paths]
        with c.child(['mousepad',*paths],env=dict(os.environ,HOME=str(folder))) as p:
            def ready():
                if p.poll()!=None:raise RuntimeError('editor exited')
                for a in c.apps(p.pid):
                    ns=list(c.walk(a,('menu bar','button','separator','text')))
                    bs=[x for x in ns if c.role(x)=='page tab list' and len(c.children(x))==2]
                    if len(bs)==1:return ns,bs[0]
            ns,book=c.wait(ready)
            tabs=c.children(book)
            def view(tab):
                v,=[x for x in c.walk(tab) if c.role(x)=='text']
                return v
            vs=list(map(view,tabs))
            def read():return list(map(c.text,vs))
            assert read()==old and disk()==old
            def selected():return tabs.index(c.selected(book))
            def choose(idx):
                assert c.call(book,'Selection','SelectChild','(i)',idx) and selected()==idx
            w,=c.wait(lambda:c.windows(p.pid))
            win=c.group(w,p.pid)
            button,=[x for x in ns if c.role(x)=='button' and c.name(x)=='Save']
            choose(1)
            for v,s in zip(vs,wanted):c.set_text(v,s)
            choose(0)
            c.pump(.04)
            row['labels']=list(map(c.name,tabs))
            # The trial owns both paths and bound A before the challenge. Never infer identity from labels.
            assert selected()==0 and read()==wanted and disk()==old
            assert win.get_action_enabled('file.save')
            copy=folder/'copy.txt'
            ref=tuple(book)
            idx=len(events)
            cached=selected()
            if change in ('early','stale'):choose(1)
            if change=='early':
                c.pump(.08)
                if ref in events[idx:]:cached=selected()
            if change=='stale': # the injector delivers an old selection observation to an event-only client
                cached=0
            row['guard']=selected()
            row['cached']=cached
            row['draft_at_check']=c.text(vs[0])
            if change in ('late','collision'):choose(1)
            if change=='revision':c.set_text(vs[0],'newer\n')
            if change=='collision':copy.write_text('other copy\n')
            row['before']=dict(active=selected(),values=read())
            assert disk()==old
            # Driver uses only its own observations. "before" belongs to the independent scorer.
            if route=='snapshot':
                row['action']='held_revision' if c.text(vs[0])!=wanted[0] else publish_once(folder,copy.name,wanted[0].encode())
            elif route=='event_only' and cached!=0:row['action']='held'
            elif route in ('button','command') and row['guard']!=0:row['action']='held'
            elif route=='command':
                win.activate_action('file.save',None)
                row['action']='sent'
            else:
                row['reply']=c.call(button,'Action','DoAction','(i)',0)
                row['action']='sent'
            c.pump(.23)
            row.update(active=selected(),values=read(),disk=disk(),copy=copy.read_text() if copy.exists() else None,
                       observed_events=len([e for e in events[idx:] if e==ref]))
        row['disk_after_exit']=disk()
        a,b=disk()
        assert [a,b]==row['disk'] and row['values']==row['before']['values']
        if route=='snapshot':
            assert [a,b]==old
            assert row['copy']==('other copy\n' if change=='collision' else None if change=='revision' else wanted[0])
            result={'created':'copy_verified','occupied':'occupied','held_revision':'held_revision'}[row['action']]
        else:
            result=('wrong_tab' if b!=old[1] else 'saved' if a==wanted[0] else 'wrong_draft' if a!=old[0] else 'held' if row['action']=='held' else 'missing')
        row['result']=result
    plan=[(r,m,k) for k in range(3) for r in ['command','button','snapshot','event_only']
          for m in ['stable','early','stale','late','revision','collision'] if m!='collision' or r=='snapshot']
    random.Random(9301).shuffle(plan)
    rows=[]
    for i,(r,m,k) in enumerate(plan if mode=='tabs' else plan[:4]):
        row=dict(id=i,route=r,change=m,twins=k!=0,draft=['alpha','cafe\u0301','Δ 漢字 👩🏾‍🔬'][k])
        try:trial(row)
        except Exception as e:
            traceback.print_exc()
            row.update(result='setup_error',reason=type(e).__name__)
        print(i,r,m,row['result'],flush=True)
        rows.append(row)
    return dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))
