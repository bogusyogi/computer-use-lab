"""Live language follow-up. One private file, one untouched sibling, no user input."""
from matrix import *
from native_words import index,select,norm,EXTRA,REPAIR
from isolation_study import Focus,xids
import ctypes as ct
def stage_keys(c,p):
    x=Focus()
    x.lib.XKeysymToKeycode.argtypes=[ct.c_void_p,ct.c_ulong]
    fake=ct.CDLL("libXtst.so.6").XTestFakeKeyEvent
    fake.argtypes=[ct.c_void_p,ct.c_uint,ct.c_int,ct.c_ulong]
    def send(seq):
        assert xids(0,'_NET_ACTIVE_WINDOW')[0] in wins(p.pid)
        for down,keys in [(1,seq),(0,seq[::-1])]:
            for k in keys:
                assert fake(x.display,x.lib.XKeysymToKeycode(x.display,k),down,0)
        x.lib.XSync(x.display,0)
        c.pump(.075)
    try:
        send([0xffe3,ord('a')])
        send([ord('z')])
    finally:x.close()

def run(c,mode):
    def trial(row):
        home=c.root/f"trial{row['id']}"
        app=row['app']
        lang=row['lang']
        args,paths,env=prepare(c,home,app,lang,count=1)
        sibling=home/'other.txt'
        sibling.write_text('keep\n')
        def disk():return [p.read_bytes().decode() for p in (paths[0],sibling)]
        table=index(app,lang,'/usr/share/locale','/usr/share/featherpad/translations')
        row['labels_in_index']=len(table)
        with c.child(args,env=env,cwd=home) as p:
            f=start(c,p)
            assert 'first.txt' in c.name(f)
            ns=list(walk(c,f,('menu bar','text','tool bar','table','tree table','tree','list')))
            if app=='geany':
                stage_keys(c,p)
                row['staging']='keyboard'
            else:
                views=list(dict.fromkeys(x for x in ns if c.role(x)=='text' and c.text(x).rstrip('\n')=='one'))
                if len(views)>1:views=[x for x in views if c.call(x,'Accessible','GetState')[0]&(1<<25)]
                if len(views)!=1:return 'no_editor'
                v=views[0]
                c.set_text(v,'z\n' if c.text(v).endswith('\n') else 'z')
                row['staging']='editable_text'
                assert c.text(v).strip()=='z'
            c.pump(.16)
            row['initial']=disk()
            assert row['initial']==['one\n','keep\n'] and 'first.txt' in c.name(f)
            bar,=[b for b in ns if c.role(b)=='menu bar']
            items=[]
            for menu in c.children(bar):
                entries=c.children(menu)
                if len(entries)==1 and c.role(entries[0])=='popup menu':entries=c.children(entries[0])
                items.extend(t for t in entries if c.role(t)=='menu item')
            labels=list(map(c.name,items))
            candidate=select(labels,table)
            row['candidates']=len(labels)
            if mode.startswith("wordcheck-key"):
                options=[]
                for j,(item,label) in enumerate(zip(items,labels)):
                    hits=table.get(norm(label),set())
                    if 'save' in hits:
                        keys=c.call(item,'Action','GetKeyBinding','(i)',0)
                        options.append(dict(at=j,label=label,meanings=sorted(hits),key=keys))
                row['options']=options
                if candidate is None and mode=='wordcheck-key':
                    ok=[v['at'] for v in options if v['key'].casefold().split(';')[-1] in ('<primary>s','<control>s','ctrl+s')]
                    if len(ok)==1:candidate=ok[0]
            if candidate is not None:
                row['label']=labels[candidate]
                assert c.name(items[candidate])==row['label']
                row['reply']=c.call(items[candidate],'Action','DoAction','(i)',0)
            c.pump(.48)
            row['disk']=disk()
        assert disk()==row['disk']
        a,b=disk()
        if b!='keep\n':return 'other_changed'
        if 'reply' not in row:return 'held' if a=='one\n' else 'unexpected'
        return 'saved' if a in ('z','z\n') else 'missing' if a=='one\n' else 'wrong'
    jobs=[(a,l) for a in APPS for l in (['de_DE'] if mode.endswith('pilot') else REPAIR+EXTRA)]
    if mode.startswith('wordcheck-key'):jobs=[(a,l) for a in ('geany','pluma','mousepad') for l in ('tr_TR','fi_FI')]
    random.Random(431).shuffle(jobs)
    rows=[]
    for app,lang in jobs:
        row=dict(id=len(rows),app=app,lang=lang,cohort='repair' if lang in REPAIR else 'new' if lang in EXTRA else 'pilot')
        try:row['result']=trial(row)
        except Exception as e:
            traceback.print_exc()
            row.update(result='error',reason=type(e).__name__)
        rows.append(row)
        print(row,flush=True)
    return dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))
