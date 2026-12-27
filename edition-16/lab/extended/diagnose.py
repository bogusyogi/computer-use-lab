"""Compare visual tab selection with active document in a private Kate process."""
from lens import *
from qt import profile,api
from isolation_study import prop

def run(c,mode):
    def trial(row):
        method=row['select']
        home=c.root/f"k{row['id']}"
        home.mkdir()
        args,paths,env=profile(c,home)
        want=[row['draft']+'\n','other\n']
        def files():return [f.read_bytes().decode() for f in paths]
        with c.child(args,env=env,cwd=home) as p:
            c.wait(lambda:c.windows(p.pid),10)
            c.pump(.7)
            w,=c.windows(p.pid)
            invoke=api(c,p)
            app,=list(c.apps(p.pid))
            frame,=[x for x in c.children(app) if c.role(x)=='frame']
            ns=list(c.walk(frame,('text','menu bar','tool bar','table','list','tree','tree table')))
            def find(role):
                return [next(x for x in ns if c.role(x)==role and 'same.txt' in c.name(x) and suffix in c.name(x)) for suffix in ('one','two')]
            tabs=find('page tab')
            views=find('text')
            book,=[x for x in ns if c.role(x)=='page tab list' and 'same.txt' in c.name(x)]
            menu,=[x for x in ns if c.role(x)=='menu bar']
            save,=[x for x in c.walk(c.children(menu)[0]) if c.name(x)=='Save' and c.role(x)=='menu item']
            def bits(x):
                words=c.call(x,'Accessible','GetState')
                return [s for i,s in [(12,'focused'),(23,'selected'),(25,'showing'),(30,'visible')] if words[0]&(1<<i)]
            def read():
                s=c.selected(book)
                return dict(index=tabs.index(s),tab=c.name(s),title=c.name(frame),
                    x11=prop(w,'_NET_WM_NAME').split(' = ')[-1].strip('"'),
                    names=list(map(c.name,tabs)),views=list(map(c.name,views)),buffer=list(map(c.text,views)),
                    flags=list(map(bits,views)),tab_flags=list(map(bits,tabs)))
            def press(t):return c.call(t,'Action','DoAction','(i)',0)
            def change(n,way):
                if way=='tab':return press(tabs[n])
                if way=='selection':return c.call(book,'Selection','SelectChild','(i)',n)
                if way=='focus':return c.call(views[n],'Component','GrabFocus')
                if way=='index':return invoke('activateAction','switch_to_tab_'+str(n+1))
                if way=='previous':return invoke('activateAction','view_prev_tab')
                if way=='body':return 'untouched'
                raise ValueError(way)
            row['start']=read()
            assert row['start']['buffer']==['one\n','two\n'] and row['start']['index']==1
            for v,s in zip(views,want):c.set_text(v,s)
            c.pump(.08)
            row['dirty']=read()
            assert row['dirty']['buffer']==want and files()==['one\n','two\n']
            row['answer']=change(0,method)
            row['immediate']=read()
            c.pump(.65)
            guard=row['checked']=read()
            row['evidence']=agree(guard)
            if row['change']=='late':
                row['injection']=change(1,'index')
                c.pump(.2)
            row['before']=read()
            if row['guard'] and not row['evidence']:
                row['reply']=None
            else:
                row['reply']=press(save)
            c.pump(.42)
            row['after']=read()
            row['disk']=files()
        a,b=files()
        assert [a,b]==row['disk']
        return ('wrong' if b!='two\n' else 'intended' if a==want[0] else
                'held' if row['reply'] is None else 'missing')
    cases=[(m,'stable',False) for m in ('tab','selection','focus','index','previous')]+[('tab','stable',True),('index','stable',True),('index','late',True)]
    rows=[]
    for v in (['alpha'] if mode.endswith('pilot') else ['alpha','cafe\u0301','Δ 漢字 👩🏾‍🔬']):
        for m,ch,gate in cases:
            row=dict(id=len(rows),select=m,change=ch,guard=gate,draft=v)
            try:row['result']=trial(row)
            except Exception as e:
                traceback.print_exc()
                row.update(result='error',reason=type(e).__name__)
            rows.append(row)
            print(m,ch,gate,row['result'],row.get('checked'),flush=True)
            if mode.endswith('pilot') and row['result']=='error':break
    return dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))

def agree(r):
    return (r['index']==0 and all('same.txt - one' in r[k] for k in ('tab','title','x11'))
            and 'focused' in r['flags'][0] and 'focused' not in r['flags'][1])
