"""Inspect accessibility and public D-Bus objects for our Kate process only."""
from lens import *
import xml.etree.ElementTree as ET

def inspect(c,p):
    daemon=c.daemon
    services=c.raw(c.session,daemon,daemon[0],'ListNames')
    hosts=[]
    for n in services:
        if n.startswith(':'):continue
        try:
            pid=c.raw(c.session,daemon,daemon[0],'GetConnectionUnixProcessID','(s)',n)
            if pid==p.pid:hosts.append(n)
        except GLib.Error:continue
    records={}
    def walk(s,path):
        xml=c.raw(c.session,(s,path),'org.freedesktop.DBus.Introspectable','Introspect')
        root=ET.fromstring(xml)
        records[path]={iface.get('name'):{f.get('name'):[(a.get('type'),a.get('direction','in')) for a in f.findall('arg')]
          for f in iface.findall('method')} for iface in root.findall('interface') if not iface.get('name').startswith('org.freedesktop.DBus')}
        if len(records)>130:return
        for child in root.findall('node'):
            walk(s,path.rstrip('/')+'/'+child.get('name'))
    for s in hosts:
        if 'kate' in s:walk(s,'/')
    return records

def profile(c,home,lang='C.UTF-8'):
    prefix=Path('/tmp/qt/usr')
    lib=prefix/'lib/x86_64-linux-gnu'
    env=dict(os.environ,HOME=str(home),QT_ACCESSIBILITY='1',QT_LINUX_ACCESSIBILITY_ALWAYS_ON='1',
             QT_PLUGIN_PATH=str(lib/'qt6/plugins'),LD_LIBRARY_PATH=str(lib),XDG_DATA_DIRS=f'{prefix}/share:/usr/share',
             LC_ALL=lang)
    paths=[]
    for n in ('one','two'):
        f=home/n/'same.txt'
        f.parent.mkdir(parents=True)
        f.write_text(n+'\n')
        paths.append(f)
    return ([prefix/'bin/kate','--startanon','-b',*paths],paths,env)

def survey(c):
    home=c.root/'qt'
    home.mkdir()
    args,paths,env=profile(c,home)
    with c.child(args,env=env,cwd=home) as p:
        c.wait(lambda:c.windows(p.pid),10)
        if p.poll() is not None:raise RuntimeError("exited early")
        c.pump(.7)
        desc=inspect(c,p)
        print('Bus',list(desc.keys())[:20],flush=True)
        def scan(ref,prefix=()):
            r=c.role(ref)
            yield (prefix,r,c.name(ref)[:96].replace(str(home),'[private]'))
            if len(prefix)<14 and r not in ('text','table','tree table','list','separator'):
                for i,x in enumerate(c.children(ref)[:70]):yield from scan(x,prefix+(i,))
        data=[row for app in c.apps(p.pid) for row in scan(app)]
        print('Roles',Counter(x[1] for x in data))
        return dict(summary=dict(nodes=len(data),paths=len(desc)),bus=desc,tree=data)

def api(c,p):
    services=c.raw(c.session,c.daemon,c.daemon[0],'ListNames')
    def ours(n):
        return 'kate' in n and c.raw(c.session,c.daemon,c.daemon[0],'GetConnectionUnixProcessID','(s)',n)==p.pid
    host=next(n for n in services if ours(n))
    def invoke(cmd,*args):
        return c.raw(c.session,(host,'/kate/MainWindow_1'),'org.kde.KMainWindow',cmd,'(s)' if args else None,*args)
    return invoke

def run(c,mode):
    if mode=='qt-survey':return survey(c)
    if mode.startswith('qt-tabs'):return test_tabs(c,mode)
    home=c.root/'qt'
    home.mkdir()
    args,paths,env=profile(c,home)
    with c.child(args,env=env,cwd=home) as p:
        c.wait(lambda:c.windows(p.pid),10)
        c.pump(.7)
        invoke=api(c,p)
        actions=invoke('actions')
        print('commands',len(actions),[x for x in actions if 'save' in x])
        def brief(x):
            return dict(name=c.name(x),api=[a.split('.')[-1] for a in c.call(x,'Accessible','GetInterfaces')],
                        state=c.call(x,'Accessible','GetState'))
        ns=[v for a in c.apps(p.pid) for v in c.walk(a,('text','popup menu','menu bar','list','table','tree table','tool bar'))]
        info={}
        for x in ns:
            if c.role(x) in ('text','page tab','page tab list') and 'same.txt' in c.name(x):
                item=brief(x)
                if 'Text' in item['api']:item['value']=c.text(x)
                if 'Action' in item['api']:item['actions']=c.call(x,'Action','GetActions')
                if 'Selection' in item['api']:item['current']=c.name(c.selected(x))
                info[c.role(x)+c.name(x)]=item
        return dict(summary=dict(commands=len(actions)),actions=actions,accessible=info)


def test_tabs(c,mode):
    def one(r):
        home=c.root/f"k{r['id']}"
        home.mkdir()
        args,paths,env=profile(c,home)
        want=[r['draft']+'\n','other\n']
        def files():return [f.read_bytes().decode() for f in paths]
        with c.child(args,env=env,cwd=home) as p:
            c.wait(lambda:c.windows(p.pid),10)
            c.pump(.7)
            invoke=api(c,p)
            def scan(x):
                return list(c.walk(x,('text','list','table','tree table','tree','push button','tool bar')))
            app,=list(c.apps(p.pid))
            ns=scan(app)
            def byrole(role):
                hits=[t for t in ns if c.role(t)==role and 'same.txt' in c.name(t)]
                return [next(t for t in hits if k in c.name(t)) for k in ('one','two')]
            views=byrole('text')
            tabs=byrole('page tab')
            book,=[t for t in ns if c.role(t)=='page tab list' and 'same.txt' in c.name(t)]
            save,=[t for t in ns if c.role(t)=='menu item' and c.name(t)=='Save']
            r['actions']=c.call(save,'Action','GetActions')
            def press(x):
                return c.call(x,'Action','DoAction','(i)',0)
            def active():return tabs.index(c.selected(book))
            def select(n):
                if active()!=n:
                    press(tabs[n])
                    c.wait(lambda:active()==n)
            def read():return list(map(c.text,views))
            assert read()==['one\n','two\n'] and files()==read()
            select(1)
            r['edit_replies']=[c.call(v,'EditableText','SetTextContents','(s)',s) for v,s in zip(views,want)]
            c.pump(.12)
            r['staged']=read()
            r['active_on_edit']=active()
            if read()!=want:return 'edits_unverified'
            select(0)
            assert read()==want and files()==['one\n','two\n'] and active()==0
            if r['change']=='early':select(1)
            r['checked']=active()
            if r['change']=='late':select(1)
            route=r['route']
            if route=='detach':
                r['detach']=invoke('activateAction','detach_active_view_doc')
                c.pump(.6)
                frames=[x for x in c.children(app) if c.role(x)=='frame']
                r['frames']=[c.name(f).replace(str(home),'[home]') for f in frames]
                # Finding a matching label in a new frame does not rebind a text handle.
                candidates=[]
                for f in frames:
                    vs=[x for x in c.walk(f,('text','menu bar','list','table','tree table','tree','tool bar')) if c.role(x)=='text' and 'same.txt' in c.name(x)]
                    if vs==[views[0]] and c.text(vs[0])==want[0]:candidates.append(f)
                r['matching']=len(candidates)
                if len(frames)==2 and len(candidates)==1:
                    item,=[t for t in scan(candidates[0]) if c.role(t)=='menu item' and c.name(t)=='Save']
                    r['reply']=press(item)
            elif route=='save_all':
                r['reply']=invoke('activateAction','file_save_all')
            elif r['checked']==0:
                r['reply']=press(save)
            c.pump(.45)
            r['disk']=files()
            if route!='detach':r['selected']=active()
        a,b=files()
        assert [a,b]==r['disk']
        if b!='two\n':return 'both' if a!='one\n' else 'other'
        return 'saved' if a==want[0] else 'held' if 'reply' not in r else 'missing'
    cases=[('menu','stable'),('menu','early'),('menu','late'),('save_all','late'),('detach','stable'),('detach','late')]
    rows=[]
    for v in (['alpha'] if mode.endswith('pilot') else ['alpha','cafe\u0301','Δ 漢字 👩🏾‍🔬']):
        for route,m in cases:
            r=dict(id=len(rows),route=route,change=m,draft=v)
            try:r['result']=one(r)
            except Exception as e:
                traceback.print_exc()
                r.update(result='error',reason=type(e).__name__)
            rows.append(r)
            print(r,flush=True)
            if mode.endswith('pilot') and r['result'] in ('edits_unverified','error'):break
    return dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))
