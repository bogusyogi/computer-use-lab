"""Top-level menu alignment. No menu item is invoked. Each launch uses a new profile."""
from matrix import *
def collect(c,app,lang,home):
    args,paths,env=prepare(c,home,app,lang,count=1)
    with c.child(args,env=env,cwd=home) as p:
        frame=start(c,p)
        def menus():
            q=[frame]
            while q:
                x=q.pop(0)
                r=c.role(x)
                if r=='menu bar':return x
                if r in ('text','popup menu','list','table','tree','tree table','tool bar','push button','button'):continue
                q.extend(y for y in c.children(x) if y[0] and not y[1].endswith('/null'))
            raise RuntimeError('no menu bar')
        data=[]
        for menu in c.children(menus()):
            items=c.children(menu)
            if len(items)==1 and c.role(items[0])=='popup menu':items=c.children(items[0])
            rows=[]
            for item in items:
                role=c.role(item)
                label=c.name(item)
                # Only static labels. All inputs and paths are disposable, even if a provider adds them.
                if '/' in label and ('/tmp/' in label or str(home) in label):label='[dynamic]'
                rows.append([role,label])
            data.append(dict(label=c.name(menu),entries=rows))
        assert paths[0].read_text()=='one\n'
        return data

def run(c,mode):
    rows=[]
    plan=[(a,l) for a in APPS for l in (('C','de_DE') if mode.endswith('pilot') else LANGUAGES)]
    random.Random(5112).shuffle(plan)
    for i,(app,lang) in enumerate(plan):
        r=dict(app=app,lang=lang)
        try:
            r['menus']=collect(c,app,lang,c.root/f"p{i}")
            r['n']=sum(len(m['entries']) for m in r['menus'])
            assert r['n']>0
            r['status']='observed'
        except Exception as e:
            traceback.print_exc()
            r.update(status='error',error=type(e).__name__)
        rows.append(r)
        print(app,lang,r['status'],r.get('n'),[m['label'] for m in r.get('menus',[])][:4],flush=True)
    return dict(summary=dict(Counter(r['status'] for r in rows)),rows=rows)
