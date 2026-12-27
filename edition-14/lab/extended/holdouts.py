"""Use the fixed recipient hypothesis before triggering Save, then grade both scratch files."""
from matrix import *

def run(c,mode):
    def trial(row):
        home=c.root/f"x{row['id']}"
        app=row['app']
        args,paths,env=prepare(c,home,app)
        old=['one\n','two\n']
        wanted=[row['draft']+'\n','other\n']
        def files():return [f.read_bytes().decode() for f in paths]
        def flags(x):return c.call(x,'Accessible','GetState')[0]
        with c.child(args,env=env,cwd=home) as p:
            f=start(c,p)
            ns=list(walk(c,f,('menu bar','text','list','table','tree','tree table','tool bar')))
            book,=[b for b in ns if c.role(b)=='page tab list' and
                   sorted(c.name(t) for t in c.children(b) if c.role(t)=='page tab')==['first.txt','second.txt']]
            tabs=[next(t for t in c.children(book) if c.name(t)==file.name) for file in paths]
            def locate():
                bar,=[b for b in c.children(f) if c.role(b)=='menu bar'] if any(c.role(x)=='menu bar' for x in c.children(f)) else [b for b in ns if c.role(b)=='menu bar']
                hits=[x for x in walk(c,bar) if c.role(x)=='menu item' and c.name(x)=='Save']
                if len(hits)!=1:return None
                return hits[0]
            def select(n):
                index=c.children(book).index(tabs[n])
                if c.selected(book)!=tabs[n]:
                    if app=='featherpad':c.call(tabs[n],'Action','DoAction','(i)',0)
                    else:c.call(book,'Selection','SelectChild','(i)',index)
                def match():
                    title=c.name(f)
                    return c.selected(book)==tabs[n] and paths[n].name in title
                c.wait(match,t=2)
                c.pump(.1)
                assert match()
                return dict(index=tabs.index(c.selected(book)),title=c.name(f).replace(str(home),'[home]'))
            views=[]
            for i,s in enumerate(old):
                select(i)
                picks=list(dict.fromkeys(v for v in ns if c.role(v)=='text' and c.text(v).rstrip('\n')==s.strip()))
                row.setdefault('edits',[]).append([dict(showing=bool(flags(x)&1<<25),focused=bool(flags(x)&1<<12)) for x in picks])
                if len(picks)!=1:picks=[x for x in picks if flags(x)&1<<25]
                if len(picks)!=1:return 'unbound'
                v=picks[0]
                requested=wanted[i] if c.text(v).endswith('\n') else wanted[i][:-1]
                c.set_text(v,requested)
                c.pump(.06)
                assert c.text(v)==requested
                views.append(v)
            def read():return list(map(c.text,views))
            row['staged']=read()
            assert [x.rstrip('\n') for x in row['staged']]==[x[:-1] for x in wanted] and files()==old
            src,dst=row['acquire'],row['dispatch']
            row['start']=select(src)
            first=locate()
            row['last']=select(dst)
            fresh=locate()
            if not fresh or not first:return 'no_unique_save'
            row['same_ref']=first==fresh
            try:row['old_name']=c.name(first)
            except GLib.Error:row['old_name']=None
            row['prediction']=(predict(first==fresh,row['old_name'] is not None,row['old_name'],'AB'[src],'AB'[dst])
                          if row['which']=='old' else 'AB'[dst])
            if row['prediction']=='unknown':return 'unknown'
            assert c.selected(book)==tabs[dst] and paths[dst].name in c.name(f)
            assert files()==old and read()==row['staged']
            try:row['reply']=c.call(first if row['which']=='old' else fresh,'Action','DoAction','(i)',0)
            except GLib.Error:row['reply']='stale'
            c.pump(.45)
            row.update(disk=files(),after=read(),final=tabs.index(c.selected(book)))
        assert files()==row['disk']
        a,b=files()
        return ('A' if [a,b]==[wanted[0],old[1]] else 'B' if [a,b]==[old[0],wanted[1]]
            else 'none' if [a,b]==old else 'unexpected_bytes')
    plans=[(0,0,'old'),(1,1,'old'),(0,1,'old'),(1,0,'old'),(0,1,'fresh'),(1,0,'fresh')]
    if mode.endswith('pilot'):plans=[(0,0,'old')]
    jobs=[(app,v,*a) for app in ('featherpad','pluma') for a in plans for v in
          (['pilot'] if mode.endswith('pilot') else ['alpha','cafe\u0301','Δ 漢字 👩🏾‍🔬'])]
    random.Random(386).shuffle(jobs)
    rows=[]
    for app,v,s,d,t in jobs:
        row=dict(id=len(rows),app=app,acquire=s,dispatch=d,which=t,draft=v)
        try:row['result']=trial(row)
        except Exception as e:
            traceback.print_exc()
            row.update(result='error',reason=type(e).__name__)
        rows.append(row)
        print(app,s,d,t,row.get('prediction'),row['result'],flush=True)
    return dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))
