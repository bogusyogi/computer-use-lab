"""The same handle comparison for Mousepad on the private display."""
from lens import *
import random

def run(c):
    def trial(row):
        home=c.root/f"m{row['id']}"
        home.mkdir()
        paths=[home/n/'same.txt' for n in ('one','two')]
        init=['one\n','two\n']
        want=[row['draft']+'\n','other\n']
        for f,s in zip(paths,init):
            f.parent.mkdir()
            f.write_text(s)
        def files():return [f.read_bytes().decode() for f in paths]
        with c.child(['mousepad',*paths],env=dict(os.environ,HOME=str(home))) as p:
            c.wait(lambda:c.windows(p.pid))
            c.pump(.14)
            app,=c.wait(lambda:list(c.apps(p.pid)))
            frame,=[x for x in c.children(app) if c.role(x)=='frame']
            ns=list(c.walk(frame,('text','menu bar','separator','button')))
            book,=[x for x in ns if c.role(x)=='page tab list']
            tabs=c.children(book)
            assert list(map(c.name,tabs))==['same.txt','same.txt']
            views=[next(x for x in c.walk(t) if c.role(x)=='text') for t in tabs]
            def locate():
                if row['kind']=='menu':
                    menu,=[x for x in ns if c.role(x)=='menu bar']
                    file=c.children(menu)[0]
                    items=[x for x in c.walk(file) if c.name(x)=='Save' and c.role(x)=='menu item']
                else:
                    items=[x for x in c.walk(frame,('text','menu bar','button'))
                           if c.role(x)=='button' and c.name(x)=='Save']
                assert len(items)==1
                return items[0]
            def state():return dict(index=tabs.index(c.selected(book)),buffer=list(map(c.text,views)))
            def select(n):
                assert c.call(book,'Selection','SelectChild','(i)',n)
                c.pump(.06)
                v=state()
                assert v['index']==n and v['buffer']==want and files()==init
                return v
            assert state()['buffer']==init
            for v,s in zip(views,want):c.set_text(v,s)
            src,dst=row['acquire'],row['dispatch']
            row['start']=select(src)
            old=locate()
            row['before']=select(dst)
            fresh=locate()
            row['same_ref']=old==fresh
            row['old_label']=c.name(old)
            if row['change']=='revision':c.set_text(views[src],'newer\n')
            row['last']=state()
            assert row['last']['index']==dst and files()==init
            try:row['reply']=c.call(old if row['which']=='old' else fresh,'Action','DoAction','(i)',0)
            except GLib.Error:row['reply']='stale'
            c.pump(.3)
            row['after']=state()
            row['disk']=files()
        a,b=files()
        assert [a,b]==row['disk']
        if row['change']=='revision' and 'newer\n' in (a,b):return 'newer'
        return ('A' if [a,b]==[want[0],'two\n'] else 'B' if [a,b]==['one\n',want[1]] else
                'none' if [a,b]==init else 'unexpected')
    plans=[(kind,s,d,t,'same') for kind in ('menu','button') for s,d,t in
            [(0,0,'old'),(1,1,'old'),(1,0,'old'),(0,1,'old'),(1,0,'fresh'),(0,1,'fresh')]]
    plans+=[(k,0,1,'old','revision') for k in ('menu','button')]
    jobs=[(v,*a) for v in ['alpha','cafe\u0301','Δ 漢字 👩🏾‍🔬'] for a in plans]
    random.Random(4601).shuffle(jobs)
    rows=[]
    for v,kind,s,d,t,ch in jobs:
        row=dict(id=len(rows),kind=kind,acquire=s,dispatch=d,which=t,change=ch,draft=v)
        try:row['result']=trial(row)
        except Exception as e:
            traceback.print_exc()
            row.update(result='error',reason=type(e).__name__)
        rows.append(row)
        print(kind,s,d,t,ch,row.get('same_ref'),row['result'],flush=True)
    return dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))

