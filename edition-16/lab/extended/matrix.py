"""Control-only surveys of isolated editor instances. No shell input from the applications."""
from lens import *
from isolation_study import prop,xids
from hypothesis import predict
import random
LANGUAGES='C de_DE es_ES fr_FR it_IT pl_PL ru_RU ar_EG ja_JP ko_KR pt_BR zh_CN'.split()
APPS=['mousepad','geany','kate','featherpad','pluma']

def wins(pid):
    good=[]
    for w in xids(0,'_NET_CLIENT_LIST'):
        if not w:continue
        try:
            if prop(w,'_NET_WM_PID').endswith('= '+str(pid)):good.append(w)
        except sp.CalledProcessError:continue # a previously owned window vanished
    return good

def prepare(c,home,app,lang='C',count=2):
    home.mkdir()
    paths=[home/f for f in ('first.txt','second.txt')[:count]]
    for i,f in enumerate(paths):f.write_text(['one\n','two\n'][i])
    lib=Path('/tmp/gtk/usr' if app=='geany' else '/tmp/qt/usr')
    env=dict(os.environ,HOME=str(home),LC_ALL=lang+'.UTF-8',
             QT_ACCESSIBILITY='1',QT_LINUX_ACCESSIBILITY_ALWAYS_ON='1',
             QT_PLUGIN_PATH='/tmp/qt/usr/lib/x86_64-linux-gnu/qt6/plugins',
             LD_LIBRARY_PATH=str(lib/'lib/x86_64-linux-gnu'),XDG_DATA_DIRS=f'{lib}/share:/usr/share')
    if app=='pluma':
        env.update(GI_TYPELIB_PATH='/tmp/qt/usr/lib/x86_64-linux-gnu/girepository-1.0',GSETTINGS_SCHEMA_DIR='/tmp/qt/usr/share/glib-2.0/schemas')
    args=dict(mousepad=['mousepad','--disable-server'],geany=[lib/'bin/geany','-i','-n','-p','-t','-s'],
              kate=[lib/'bin/kate','--startanon','-b'],featherpad=[lib/'bin/featherpad'],pluma=[lib/'bin/pluma'])[app]
    return [*args,*paths],paths,env

def walk(c,x,skip=('text','table','list','tree','tree table','tool bar'),d=0):
    if not x[0] or x[1].endswith('/null'):return
    yield x
    if d<16 and c.role(x) not in skip:
        for y in c.children(x):yield from walk(c,y,skip,d+1)

def start(c,p):
    def owner():
        if p.poll()!=None:raise RuntimeError('process exited')
        return wins(p.pid)
    c.wait(owner,8)
    c.pump(.55)
    a,=c.wait(lambda:list(c.apps(p.pid)))
    f,=[x for x in c.children(a) if c.role(x)=='frame']
    return f

def examine(c):
    data={}
    for app in ('featherpad','pluma'):
        home=c.root/app
        args,paths,env=prepare(c,home,app)
        with c.child(args,env=env,cwd=home) as p:
            try:
                f=start(c,p)
                ns=list(walk(c,f))
                print(app,len(ns),flush=True)
                items=[]
                for x in ns:
                    r=c.role(x)
                    if r not in ('text','page tab','page tab list','frame','menu bar') and 'Save' not in c.name(x):continue
                    i=dict(role=r,label=c.name(x).replace(str(home),'[scratch]'),
                           interfaces=[s.split('.')[-1] for s in c.call(x,'Accessible','GetInterfaces')])
                    if r=='text' and 'Text' in i['interfaces']:i['value']=c.text(x)[:30]
                    if r=='page tab list' and 'Selection' in i['interfaces']:
                        selected=c.selected(x)
                        i['selected']=c.name(selected) if selected in c.children(x) else None
                    items.append(i)
                data[app]=items
                print(items,flush=True)
            except Exception as e:
                traceback.print_exc()
                data[app]=type(e).__name__
    return dict(summary={k:len(v) for k,v in data.items()},observed=data)

def main(c,mode):
    if mode=='editors':return examine(c)
    if mode.startswith("holdouts"):
        import holdouts
        return holdouts.run(c,mode)
    if mode.startswith("locales"):
        import locales
        return locales.run(c,mode)
    if mode.startswith("wordcheck"):
        import localized_save
        return localized_save.run(c,mode)
    raise ValueError(mode)
