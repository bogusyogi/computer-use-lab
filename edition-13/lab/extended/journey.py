"""A separate two-app journey, using browser document text and Mousepad Save As."""
from matrix import *
from export import source,instance
from contextlib import contextmanager
from hashlib import sha256
import sqlite3
import xml.etree.ElementTree as ET

PAGE="""<!doctype html><meta charset="utf-8"><title>Private chart</title>
<h1>Chart A</h1><button id="right" aria-pressed="false">Legend right</button>
<label>Source <textarea readonly rows="7"></textarea></label>
<script>
const textarea=document.querySelector('textarea');
function place(x){
 textarea.value='<svg xmlns="http://www.w3.org/2000/svg" width="120" height="70"><rect id="chart" width="60" height="60" fill="teal"/><rect id="legend" x="'+x+'" width="30" height="8" fill="orange"/></svg>';
}
place(0);
right.onclick=ev=>{place(XX);right.setAttribute('aria-pressed','true');fetch('/trace',{method:'POST',body:'right-'+ev.isTrusted})};
fetch('/trace',{method:'POST',body:'ready'});
</script>"""
def survey(c,f):
    return list(walk(c,f,('text','entry','menu bar','separator','table','list','tree','tree table','tool bar')))
def press(c,x):
    return c.call(x,'Action','DoAction','(i)',0)
def get_chart(c,home,x):
    folder=home/'browser'
    folder.mkdir()
    with source(PAGE.replace('XX',str(x))) as (url,events),instance(c,folder,url) as p:
        c.wait(lambda:'ready' in events,t=8)
        c.pump(.46)
        app,=c.wait(lambda:list(c.apps(p.pid)))
        web,=[node for node in survey(c,app) if c.role(node)=='document web' and c.name(node)=='Private chart']
        def elements():return survey(c,web)
        controls=elements()
        item,=[v for v in controls if c.role(v)=='toggle button' and c.name(v)=='Legend right']
        def read():
            boxes=[v for v in elements() if c.role(v) in ('text','entry') and c.name(v)=='Source']
            if len(boxes)!=1:
                print('roles',[(c.role(v),c.name(v)) for v in controls],flush=True)
                raise ValueError('source item')
            return c.text(boxes[0])
        first=read()
        assert 'x="0"' in first and press(c,item)
        c.wait(lambda:'right-true' in events)
        data=read()
        assert first!=data
        return data,list(events)

@contextmanager
def editor(c,home,data,opener='gio'):
    folder=home/'editor'
    folder.mkdir()
    with c.child(['mousepad'],env=dict(os.environ,HOME=str(folder)),cwd=folder) as p:
        f=start(c,p)
        a,=list(c.apps(p.pid))
        nodes=survey(c,f)
        text,=[n for n in nodes if c.role(n)=='text']
        c.set_text(text,data)
        assert c.text(text)==data
        bar,=[n for n in nodes if c.role(n)=='menu bar']
        control,=[n for n in walk(c,c.children(bar)[0]) if c.role(n)=='menu item' and c.name(n)=='Save As...']
        if opener=='menu':assert press(c,control)
        else:
            w,=wins(p.pid)
            g=c.group(w,p.pid)
            assert g.get_action_enabled('file.save-as')
            g.activate_action('file.save-as',None)
        def dialogs():return [n for n in c.children(a) if c.role(n) in ('dialog','file chooser','alert')]
        c.pump(.48)
        print('new windows',[(w,prop(w,'_NET_WM_NAME')) for w in wins(p.pid)],flush=True)
        dialog,=c.wait(dialogs,t=6)
        yield dialog,dialogs,p,text
def demo(c):
    home=c.root/'sample'
    home.mkdir()
    data,events=get_chart(c,home,80)
    with editor(c,home,data) as (dialog,dialogs,p,text):
        nodes=survey(c,dialog)
        info=[]
        for n in nodes:
            role=c.role(n)
            if role in ('entry','text','button','file chooser','dialog','toggle button'):
                info.append([role,c.name(n).replace(str(c.root),'[scratch]'),c.call(n,'Accessible','GetState')[0],
                    [x.split('.')[-1] for x in c.call(n,'Accessible','GetInterfaces')]])
        print(info,flush=True)
        return dict(summary=dict(events=events,dialog=c.role(dialog),n=len(nodes)),data=data,items=info)
def run(c,mode):return demo(c) if mode=='journey-pilot' else live(c,mode)


import ctypes as ct,struct

class Watch:
    """Linux close-write and atomic replacement, restricted to the destination basename."""
    def __init__(self,folder):
        lib=ct.CDLL(None,use_errno=True)
        self.fd=lib.inotify_init1(os.O_CLOEXEC|os.O_NONBLOCK)
        assert self.fd>=0
        assert lib.inotify_add_watch(self.fd,os.fsencode(folder),0x08|0x80|0x100|0x200)>=0
    def finish(self):
        events=[]
        try:
            while True:
                try:buf=os.read(self.fd,65536)
                except BlockingIOError:break
                while buf:
                    _,mask,_,size=struct.unpack_from('iIII',buf)
                    assert not mask & (0x4000|0x8000)
                    name=os.fsdecode(buf[16:16+size].rstrip(b'\0'))
                    if name in ('chart.svg','other.svg'):
                        events.append([name,{8:'closed',128:'moved_in',256:'created',512:'deleted'}.get(mask,str(mask))])
                    buf=buf[16+size:]
        finally:os.close(self.fd)
        return events

def semantic(svg):
    root=ET.fromstring(svg)
    assert root.tag=='{http://www.w3.org/2000/svg}svg' and len(root)==2
    assert [n.get('id') for n in root]==['chart','legend']
    assert all(n.tag=='{http://www.w3.org/2000/svg}rect' and not len(n) and set(n.keys())<={'id','width','height','fill','x'} for n in root)
    assert set(root.keys())=={'width','height'}
    label=root[1]
    x=int(label.get('x'))
    assert x>=int(root[0].get('width'))
    return dict(right=True,clipped=x+int(label.get('width'))>int(root.get('width')))

def step(c,home,row,opener='gio'):
    kind=row['case']
    x=110 if kind=='clipped' else 80
    svg,row['browser_events']=get_chart(c,home,x)
    assert semantic(svg)==dict(right=True,clipped=x==110)
    data=svg+'\n'
    path=home/'editor'/'chart.svg'
    other=path.with_name('other.svg')
    digest=sha256(data.encode()).hexdigest()
    row.update(expected=digest,dispatches=0,clients=[],opener=opener)
    with editor(c,home,data,opener) as (dialog,dialogs,p,text):
        nodes=survey(c,dialog)
        def visible(v):return c.call(v,'Accessible','GetState')[0]&(1<<25)
        title,=[v for v in nodes if c.role(v)=='text' and visible(v)]
        button,=[v for v in nodes if c.role(v)=='button' and c.name(v)=='Save' and visible(v)]
        assert c.name(dialog)=='Save As'
        c.set_text(title,str(path))
        c.pump(.17)
        assert c.text(title)==str(path) and c.text(text)==data
        if kind=='collision':path.write_text('occupied\n')
        if kind=='draft':c.set_text(text,'newer\n')
        if kind=='retarget':c.set_text(title,str(other))
        dbpath=home/'device.sqlite'
        db=sqlite3.connect(dbpath,isolation_level=None)
        db.execute("pragma synchronous=full")
        db.execute("create table task(id text primary key, dest text, payload text, phase text)")
        db.execute("insert into task values('chart',?,?,'free')",(path.name,digest))
        def phase():
            return db.execute("select phase from task where id='chart'").fetchone()[0]
        def move(before,after):
            return db.execute("update task set phase=? where id='chart' and phase=?",(after,before)).rowcount
        def handle(msg):
            assert msg['requirement']=='chart'
            if msg['op']=='status':
                if phase()=='reserved' and path.is_file() and path.read_bytes()==data.encode() and not other.exists():
                    assert move('reserved','consumed')
                return phase()
            assert msg['op']=='save'
            if phase()!='free':return 'blocked'
            if (path.exists() or dialogs()!=[dialog] or c.text(title)!=str(path) or
                c.text(text)!=data or not visible(button)):
                assert move('free','changed')
                return 'held'
            assert move('free','reserved')
            if kind=='late_collision':path.write_text('occupied\n')
            row['dispatches']+=1
            row['reply']=press(c,button)
            if kind not in ('loss','clipped','late_collision'):
                c.wait(lambda:path.is_file() and path.read_bytes()==data.encode(),t=5)
                assert move('reserved','consumed')
            return phase()
        def client(who,drop):
            with c.child(['/usr/bin/python3','-B',str(Path(__file__).with_name('client.py')),who],
                         stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1) as client:
                while True:
                    msg=json.loads(client.stdout.readline())
                    if 'done' in msg:
                        assert client.wait(3)==0
                        row[who]=msg['done']
                        return
                    state=handle(msg)
                    row['clients'].append([who,msg['op'],msg['id'],state])
                    if drop:
                        client.kill()
                        assert client.wait(3)==-9
                        row[who]='lost'
                        return
                    client.stdin.write(json.dumps({'status':state})+'\n')
                    client.stdin.flush()
        watch=Watch(path.parent)
        try:
            client('first',kind in ('loss','clipped','late_collision'))
            row['initial_phase']=phase()
            db.close()
            c.pump(.75)
            # Fresh ledger connection and a different CLI process, no first reply forwarded.
            db=sqlite3.connect(dbpath,isolation_level=None)
            row['restored']=phase()
            client('second',False)
            c.pump(.22)
            row['phase']=phase()
            row['dialogs']=[c.role(d) for d in dialogs()]
            row['other']=other.exists()
            row['artifact']=sha256(path.read_bytes()).hexdigest() if path.exists() else None
            row['facts']=semantic(path.read_text()) if row['artifact']==digest else None
        finally:
            row['events']=watch.finish()
            db.close()
    contents=path.read_bytes() if path.exists() else None
    assert not other.exists() and row['restored']==row['initial_phase']
    if kind in ('collision','draft','retarget'):
        assert contents==(b'occupied\n' if kind=='collision' else None) and row['dispatches']==0
        return 'guarded'
    if kind=='late_collision':
        assert contents==b'occupied\n' and row['phase']=='reserved'
        return 'unresolved'
    assert contents==data.encode() and row['phase']=='consumed' and row['second']['replay']=='blocked'
    assert row['facts']==dict(right=True,clipped=x==110)
    return 'verified'

def live(c,mode):
    plan=['loss'] if mode=='journey-smoke' else ['ordinary','loss','clipped','collision','draft','retarget','late_collision']
    rows=[]
    for i in range(1 if mode=='journey-smoke' else 3):
        for k in plan:
            home=c.root/('task'+str(len(rows)))
            home.mkdir()
            row=dict(id=len(rows),case=k)
            try:row['result']=step(c,home,row)
            except Exception as e:
                traceback.print_exc()
                row.update(result='error',reason=type(e).__name__)
            rows.append(row)
            print('report',row,flush=True)
    return dict(rows=rows,summary=dict(Counter(r['result'] for r in rows)))
