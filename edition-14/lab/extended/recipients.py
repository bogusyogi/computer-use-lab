"""Identify the recipient of a retained AT-SPI action by observing both files."""
from lens import *
import random
from isolation_study import prop
from qt import profile

def run(c,mode):
    if mode=='recipients-repeat':
        from matrix import wins
        c.windows=wins
    def trial(row):
        home=c.root/f"k{row['id']}"
        home.mkdir()
        args,paths,env=profile(c,home)
        want=[row['draft']+'\n','other\n']
        def files():return [f.read_bytes().decode() for f in paths]
        with c.child(args,env=env,cwd=home) as p:
            c.wait(lambda:c.windows(p.pid),10)
            c.pump(.7)
            w,=c.windows(p.pid)
            app,=list(c.apps(p.pid))
            frame,=[x for x in c.children(app) if c.role(x)=='frame']
            def walk(x,skip,d=0):
                if not x[0] or x[1].endswith('/null'):
                    row['gaps']+=1
                    return
                yield x
                if d<16 and c.role(x) not in skip:
                    for y in c.children(x):yield from walk(y,skip,d+1)
            ns=list(walk(frame,('text','menu bar','tool bar','table','list','tree','tree table')))
            def find(role):
                return [next(x for x in ns if c.role(x)==role and 'same.txt' in c.name(x) and suffix in c.name(x)) for suffix in ('one','two')]
            tabs=find('page tab')
            views=find('text')
            book,=[x for x in ns if c.role(x)=='page tab list' and 'same.txt' in c.name(x)]
            def locate():
                if row['kind']=='menu':
                    menu,=[x for x in c.children(frame) if c.role(x)=='menu bar']
                    file=c.children(menu)[0]
                    items=[x for x in walk(file,('text','button','table')) if c.name(x)=='Save' and c.role(x)=='menu item']
                else:
                    items=[x for x in walk(frame,('text','menu bar','list','tree','table','tree table','push button'))
                           if c.role(x)=='push button' and c.name(x)=='Save']
                if row['kind']=='button' and mode!='recipients-pilot':
                    distinct=list(dict.fromkeys(items))
                    row.setdefault('candidates',[]).append(dict(raw=len(items),unique=len(distinct),
                                      states=[flags(u) for u in distinct]))
                    items=[u for u in distinct if 'showing' in flags(u)]
                assert len(items)==1,('save candidates',len(items))
                return items[0]
            def flags(x):
                bits=c.call(x,'Accessible','GetState')[0]
                return [s for i,s in [(8,'enabled'),(12,'focused'),(23,'selected'),(25,'showing'),(30,'visible')] if bits&(1<<i)]
            def current():
                s=c.selected(book)
                return dict(index=tabs.index(s),tab=c.name(s),title=c.name(frame),
                    x11=prop(w,'_NET_WM_NAME').split(' = ')[-1].strip('"'),
                    buffer=list(map(c.text,views)),flags=list(map(flags,views)))
            def press(t):return c.call(t,'Action','DoAction','(i)',0)
            def select(n):
                if c.selected(book)!=tabs[n]:assert press(tabs[n])
                c.wait(lambda:c.selected(book)==tabs[n] and 'focused' in flags(views[n]))
                c.pump(.14)
                v=current()
                assert all('same.txt - '+('one','two')[n] in v[k] for k in ('title','x11','tab'))
                return v
            assert current()['buffer']==['one\n','two\n']
            for v,s in zip(views,want):c.set_text(v,s)
            c.pump(.08)
            src,dst=row['acquire'],row['dispatch']
            row['start']=select(src)
            assert row['start']['buffer']==want and files()==['one\n','two\n']
            old=locate()
            row['old_initial']=flags(old)
            row['before']=select(dst)
            fresh=locate()
            row['same_ref']=old==fresh
            row['fresh_flags']=flags(fresh)
            try:
                row['old_flags']=flags(old)
                row['old_label']=c.name(old)
            except GLib.Error:row['old_label']=None
            if row['change']=='revision':
                c.set_text(views[src],'newer\n')
            row['last']=current()
            assert row['last']['index']==dst and files()==['one\n','two\n']
            try:row['reply']=press(old if row['which']=='old' else fresh)
            except GLib.Error:row['reply']='stale'
            c.pump(.45)
            row['after']=current()
            row['disk']=files()
        a,b=files()
        assert [a,b]==row['disk']
        if row['change']=='revision' and 'newer\n' in (a,b):return 'newer'
        return ('A' if [a,b]==[want[0],'two\n'] else 'B' if [a,b]==['one\n',want[1]] else
                'none' if [a,b]==['one\n','two\n'] else 'unexpected')
    plans=[(kind,s,d,t,'same') for kind in ('menu','button') for s,d,t in
            [(0,0,'old'),(1,1,'old'),(1,0,'old'),(0,1,'old'),(1,0,'fresh'),(0,1,'fresh')]]
    plans+=[(k,0,1,'old','revision') for k in ('menu','button')]
    if mode=='recipients-toolbar':plans=[plans[2],plans[8],plans[9]]
    if mode.endswith('pilot'):plans=[plans[i] for i in (2,3,4,9)]
    jobs=[(v,*a) for v in (['alpha'] if mode in ('recipients-pilot','recipients-toolbar') else ['alpha','cafe\u0301','Δ 漢字 👩🏾‍🔬']) for a in plans]
    random.Random(4601).shuffle(jobs)
    rows=[]
    for v,kind,s,d,t,ch in jobs:
        row=dict(id=len(rows),kind=kind,acquire=s,dispatch=d,which=t,change=ch,draft=v,gaps=0)
        try:row['result']=trial(row)
        except Exception as e:
            traceback.print_exc()
            row.update(result='error',reason=type(e).__name__)
        rows.append(row)
        print(kind,s,d,t,ch,row.get('same_ref'),row['result'],flush=True)
    return dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))
