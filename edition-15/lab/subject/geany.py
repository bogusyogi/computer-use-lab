"""Exercise the public Geany 2.0 document API, with independent AT-SPI tab switching."""
from collections import Counter
import os,select,subprocess as sp,time,shutil,traceback,random
from pathlib import Path

def study(c,mode):
    assert Path('/tmp/binding.so').is_file() and c.root==Path(os.environ['HOME'])
    def test(row):
        act=row['route']
        ch=row['change']
        home=c.root/('trial'+str(row['id']))
        home.mkdir()
        (home/'.lab-only').touch()
        paths=[home/f/'same.txt' for f in ('left','right')]
        for f,s in zip(paths,['L\n','R\n']):
            f.parent.mkdir()
            f.write_text(s)
        def disk():return [f.read_bytes().decode() for f in paths]
        config=home/'profile'
        plugs=config/'plugins'
        plugs.mkdir(parents=True)
        plug=plugs/'binding.so'
        shutil.copyfile('/tmp/binding.so',plug)
        (config/'geany.conf').write_text('[plugins]\nload_plugins=true\nactive_plugins='+str(plug)+';\n')
        env=dict(os.environ,HOME=str(home),CU_FIXTURE=str(home),DRAFT=row['draft'],
                 LD_LIBRARY_PATH='/tmp/lab-geany/usr/lib/x86_64-linux-gnu')
        args=['/tmp/lab-geany/usr/bin/geany','-i','-t','-n','-s','-c',config,*paths]
        if mode=='geany-pilot':args.insert(1,'-v')
        with c.child(args,cwd=home,env=env,stdin=sp.PIPE,stdout=sp.PIPE,bufsize=0) as p:
            def do(cmd):
                p.stdin.write((cmd+'\n').encode())
                while True:
                    if not select.select([p.stdout],[],[],3)[0]:raise RuntimeError('plugin did not respond to '+cmd)
                    msg=p.stdout.readline().decode()
                    if not msg:raise RuntimeError('editor stopped')
                    if not msg.startswith('LAB '):
                        if mode=='geany-pilot':print(msg.strip()[:120],flush=True)
                        continue
                    _,resp,*values=msg.rstrip().split()
                    rec=dict(cmd=cmd,reply=resp)
                    fields='bound a b current tick bind_tick hooks exact_a exact_b dirty_a dirty_b'.split()
                    rec.update(zip(fields,map(int,values),strict=True))
                    row['events'].append(rec)
                    return rec
            def ready():
                for a in c.apps(p.pid):
                    bs=[x for x in c.walk(a,('menu bar','button','text','tree table','table','tool bar'))
                        if c.role(x)=='page tab list' and len(c.children(x))==2]
                    for b in bs:
                        if all('same.txt' in c.name(t) for t in c.children(b)):return b
                    if mode=='geany-pilot' and bs:print('books',[[c.name(t) for t in c.children(b)] for b in bs])
            c.wait(lambda:c.windows(p.pid))
            c.pump(.16)
            initial=do('stage')
            assert initial['reply']=='bound' and initial['current']==initial['bound']
            assert initial['a']!=initial['b'] and initial['dirty_a'] and initial['dirty_b']
            assert disk()==['L\n','R\n']
            book=c.wait(ready)
            tabs=c.children(book)
            active=tabs.index(c.selected(book))
            row.update(labels=list(map(c.name,tabs)),selected=active)
            def switch():
                assert c.call(book,'Selection','SelectChild','(i)',1-active)
                assert c.selected(book)==tabs[1-active]
                info=do('peek')
                assert info['current']==info['b']
            if ch=='switch':switch()
            if ch in ('edit','aba'):
                assert do('edit')['reply']=='edited'
                if ch=='aba':assert do('restore')['reply']=='restored'
            if ch=='reopen':
                assert do('reopen')['reply']=='reopened'
            if ch=='replace':
                tmp=home/'new'
                tmp.write_text('L\n')
                tmp.replace(paths[0])
            if ch=='external':paths[0].write_text('third party\n')
            if ch=='bom':assert do('bom')['reply']=='bom'
            if ch=='hook':assert do('arm')['reply']=='armed'
            row['before']=disk()
            if act=='menu':
                picks=[x for a in c.apps(p.pid) for x in c.walk(a,('tool bar','text','tree table','table','button'))
                       if c.role(x)=='menu item' and c.name(x)=='Save']
                assert len(picks)==1
                row['reply']=c.call(picks[0],'Action','DoAction','(i)',0)
            else:
                row['reply']=do(act)['reply']
            c.pump(.13)
            final=do('peek')
            row.update(disk=disk(),current=final['current'],active_tab=c.children(book).index(c.selected(book)))
            if act=='checked' and row['reply']=='accepted':
                row['again']=do(act)['reply']
                assert row['again']=='spent'
        assert disk()==row['disk']
        a,b=disk()
        if b!='R\n':return 'wrong_tab'
        if a==row['before'][0]:return 'held' if row['reply'] in ('identity','revision','format','destination') else 'missing'
        if ch=='reopen':return 'replaced_subject'
        if ch=='aba':return 'stale_revision'
        if ch=='replace':return 'replaced_destination'
        if a!=row['draft']:return 'wrong_bytes'
        return 'saved'
    plan=[('current','switch'),('checked','switch'),('checked','hook')] if mode=='geany-pilot' else [
          ('menu','stable'),('menu','switch'),('current','switch'),('direct','switch'),('direct','edit'),
          ('lookup','reopen'),('direct','reopen'),('direct','aba'),('direct','bom'),
          *[('checked',v) for v in ['stable','switch','edit','aba','reopen','replace','external','bom','hook']]]
    jobs=[(r,v,d) for r,v in plan for d in (['alpha\n'] if mode=='geany-pilot' else ['alpha\n','cafe\u0301\n','Δ 漢字 👩🏾‍🔬\n'])]
    random.Random(459).shuffle(jobs)
    rows=[]
    for i,(r,v,d) in enumerate(jobs):
        row=dict(id=i,route=r,change=v,draft=d,events=[])
        try:row['result']=test(row)
        except Exception as e:
            traceback.print_exc()
            row.update(result='setup_error',reason=type(e).__name__)
        print(i,r,v,row['result'],flush=True)
        rows.append(row)
        if mode=='geany-pilot' and row['result']=='setup_error':break
    return dict(summary=dict(Counter(x['result'] for x in rows)),rows=rows)
