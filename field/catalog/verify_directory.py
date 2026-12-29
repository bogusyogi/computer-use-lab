"""Two read-only observations on a cooperative synthetic desktop entry directory."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
import time
from cases import SIZES,active,apply,initial,timeline
from producer import write,init
from library import cache,lookup,statpath,read_entry
from run import ask,workspace,local
from memory import sample

HERE=Path(__file__).resolve().parent
METHODS=('full','root','stat','digest')


def series():
    for row in timeline():
        yield row['name'],row['op'],row['edits'],row['late'],'replace'
    yield 'in_place','paint',[(8,7,'paint',1)],[],'rewrite'
    yield 'new_type','paint',[(8,8,'print',1)],[],'rewrite'
    yield 'unrelated','print',[(16,2,'family16',1)],[],'rewrite'
    yield 'preserve_time','print',[(8,9,'print',1)],[],'restore_time'
    yield 'hide','print',[(8,10,'print',2)],[],'rewrite'
    yield 'show','print',[(8,11,'print',1)],[],'rewrite'
    yield 'second','print',[(609,1,'print',1)],[],'replace'
    yield 'late_offer','print',[(609,2,'share',1)],[(609,3,'print',1)],'replace'


def frozen(n):
    items=initial(n)
    rows=[]
    for name,op,first,second,kind in series():
        apply(items,first)
        before=active(items,op)
        apply(items,second)
        after=active(items,op)
        rows.append([name,op,before,after,name!='switch_focus'])
    assert len(rows)==44
    return rows


def install(base,events,kind):
    d=base/'applications'
    stamp=d.stat().st_mtime_ns
    same=None
    for event in events:
        if kind=='replace':write(d,event)
        else:
            p=d/f'app{event[0]:04}.desktop'
            s=p.stat()
            other=base/'staging'
            other.mkdir(exist_ok=True)
            write(other,event)
            p.write_bytes((other/p.name).read_bytes())
            if kind=='restore_time':
                os.utime(p,ns=(s.st_atime_ns,s.st_mtime_ns))
                r=p.stat()
                same=(s.st_ino,s.st_size,s.st_mtime_ns)==(r.st_ino,r.st_size,r.st_mtime_ns)
                if not same:raise ValueError('metadata restoration unavailable')
    return [len(events),stamp==d.stat().st_mtime_ns,same]


class Directory:
    def __init__(self,base,method):
        self.path=base/'check.sqlite'
        self.dir=base/'applications'
        self.mode=method
        self.cache=None if method=='full' else cache(self.path)
        self.keys={}
        self.stamp=None

    def read(self,op):
        m=Counter(opens=0,metadata=0,bytes=0,parses=0,changed=0)
        def parse(f):
            m['opens']+=1
            m['parses']+=1
            return read_entry(f)
        if self.mode=='full':
            rows=(parse(p) for p in sorted(self.dir.glob('app*.desktop')))
            return sorted([item[0],item[1]] for item in rows if item and item[2]==op),m
        if self.mode=='root':
            new=self.dir.stat().st_mtime_ns
            m['metadata']+=1
            if new!=self.stamp:
                m['changed']=1
                with self.cache:
                    self.cache.execute('delete from apps')
                    self.cache.executemany('insert into apps values(?,?,?)',
                           (row for f in sorted(self.dir.glob('app*.desktop')) if (row:=parse(f))))
                self.stamp=new
        else:
            now={}
            for f in self.dir.glob('app*.desktop'):
                if self.mode=='stat':
                    s=f.stat()
                    now[f]=(s.st_ino,s.st_size,s.st_mtime_ns)
                    m['metadata']+=1
                elif self.mode=='digest':
                    data=f.read_bytes()
                    now[f]=sha256(data).digest()
                    m['bytes']+=len(data)
                    m['opens']+=1
                else:raise ValueError('unknown reader')
            delta=sorted(f for f in now.keys()|self.keys.keys() if now.get(f)!=self.keys.get(f))
            if delta:
                m['changed']+=len(delta)
                with self.cache:
                    for f in delta:
                        self.cache.execute('delete from apps where id=?',(int(f.stem[3:]),))
                        if f in now:
                            item=parse(f)
                            if item:self.cache.execute('insert into apps values(?,?,?)',item)
                self.keys=now
        return lookup(self.cache,op),m


def reader(base,name,start):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    source=Directory(base,name)
    for j,line in enumerate(sys.stdin):
        op=json.loads(line)
        if op=='end':
            if source.cache:source.cache.close()
            print(json.dumps({'bytes':statpath(source.path)}),flush=True)
            break
        if not op.isalpha():raise ValueError('expected action')
        before=time.perf_counter_ns() if j else start
        cpu=time.process_time_ns() if j else 0
        value,cost=source.read(op)
        print(json.dumps(dict(value=value,cpu=time.process_time_ns()-cpu,
              wall=time.perf_counter_ns()-before,counts=cost),separators=(',',':')),flush=True)


def trial(n,arm):
    with workspace() as base:
        c,_=init(base,initial(n))
        c.close()
        # The common setup emits a publisher file, but this reader is given no such service.
        (base/'provider.sqlite').unlink()
        env=local(base)
        command=[sys.executable,'-B',str(HERE/'verify_directory.py'),'--child',str(base),arm]
        logs=[]
        start=time.perf_counter_ns()
        with subprocess.Popen(command+[str(start)],cwd=base,env=env,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
            try:
                for name,op,edit,late,kind in series():
                    a=install(base,edit,kind)
                    first=ask(p,op)
                    b=install(base,late,kind)
                    second=ask(p,op)
                    logs.append([name,first,second,a,b,sample(p.pid)])
                final=ask(p,'end')
                assert p.wait(timeout=10)==0
            finally:
                if p.poll() is None:p.terminate()
        return [n,arm,final,logs]


def run(path):
    path.mkdir()
    for i in range(6):
        for n in SIZES[::1 if i%2==0 else -1]:
            for j in (0,1,3,2):
                arm=METHODS[(j+i)%4]
                receipt=trial(n,arm)
                with (path/f'b{i}-{n}-{arm}.json').open('x') as stream:
                    print(json.dumps(receipt,sort_keys=True,separators=(',',':')),file=stream)
                print(i,n,arm,flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1]=='--child':reader(Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
    elif sys.argv[1]=='--freeze':
        assert frozen(SIZES[0])==frozen(SIZES[1])
        print(json.dumps(frozen(SIZES[0]),indent=1))
    else:run(Path(sys.argv[1]))
