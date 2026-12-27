"""AT-SPI driver. Works only against the disposable GTK process it spawns."""
import json,sys,subprocess as sp,time,select,re
from pathlib import Path

def serve(c):
    with c.child(['/usr/bin/python3','-B',str(Path(__file__).with_name('counter.py'))],
                 stdin=sp.PIPE,stdout=sp.PIPE,bufsize=1,text=True) as p:
        def query(cmd,*args):
            p.stdin.write(json.dumps([cmd,*args])+'\n')
            p.stdin.flush()
            if not select.select([p.stdout],[],[],3)[0]:raise TimeoutError('observer')
            return json.loads(p.stdout.readline())
        def nodes():
            return [v for a in c.apps(p.pid) for v in c.walk(a)]
        def buttons():
            return [v for v in nodes() if c.role(v)=='button']
        c.wait(lambda:len(buttons())==2)
        def lookup(key):
            hits=[v for v in buttons() if c.name(v)==key]
            return hits[0] if len(hits)==1 else None
        def state():
            labels=[x for x in nodes() if c.role(x)=='label']
            assert len(labels)==2
            return list(map(lambda l:int(c.text(l)),labels))
        def emit(x):print('LAB_RPC '+json.dumps(x),flush=True)
        emit('ready')
        cursor=None
        for line in sys.stdin:
            op,*args=json.loads(line)
            if op=='reset':
                target,delay=args
                assert re.fullmatch('[a-z]+-[0-9]{4}',target) and type(delay)==bool
                obs=query('reset',target,delay)
                cursor=c.wait(lambda:lookup(target))
                assert state()==obs['values']==[0,0]
                emit(obs)
            elif op=='dispatch':
                key,=args
                if not cursor or key!=c.name(cursor) or cursor!=lookup(key):
                    emit('stale')
                    continue
                previous=len(query('trace')['clicks'])
                assert c.call(cursor,'Action','DoAction','(i)',0)
                # One accepted command is fully delivered before acknowledging the broker.
                # The policy cannot see these observer events.
                delivered=c.wait(lambda: (o if len((o:=query('trace'))['clicks'])>previous else None))
                assert delivered['key']==key
                emit('delivered')
            elif op=='read':emit(state())
            elif op in ('drain','trace'):
                obs=query(op)
                assert obs['values']==state()
                emit(obs)
            else:raise ValueError(op)
    print('LAB_DONE',flush=True)
