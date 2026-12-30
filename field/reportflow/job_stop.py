"""Two simulated notebooks. Each command opens its own receiver connection."""
import json, os, sqlite3, subprocess, sys, tempfile
from contextlib import closing
from pathlib import Path

def command(path,job,epoch,action,op='',cut=''):
    with closing(sqlite3.connect(path,timeout=10)) as c:
        c.execute('pragma synchronous=FULL')
        c.execute('begin immediate')
        current=c.execute('select epoch,active from jobs where job=?',(job,)).fetchone()
        if not current or current[0]!=epoch:return 'stale'
        if action=='stop':
            if not current[1]:return 'already stopped'
            c.execute('update jobs set active=0 where job=?',(job,))
        elif action=='resume':
            if current[1]:return 'still running'
            c.execute('update jobs set active=1,epoch=epoch+1 where job=?',(job,))
        elif action=='append':
            if not current[1]:return 'held'
            prior=c.execute('select job from notes where op=?',(op,)).fetchone()
            if prior:return 'recorded' if prior==(job,) else 'conflict'
            c.execute('insert into notes values(?,?,?)',(job,epoch,op))
        else:raise ValueError(action)
        if cut=='before':os._exit(27)
        c.commit()
        if cut=='after':os._exit(27)
        return 'ok'

def trial(path,job,cut):
    other='B' if job=='A' else 'A'
    with closing(sqlite3.connect(path)) as c:
        c.executescript("""pragma journal_mode=WAL;
        create table jobs(job text primary key,epoch integer,active integer);
        insert into jobs values('A',1,1),('B',1,1);
        create table notes(job text,epoch integer,op text primary key);""")
    calls=[]
    def check(who,epoch,action,op,want,fault=''):
        p=subprocess.run([sys.executable,'-B',__file__,str(path),who,str(epoch),action,op,fault],
                         text=True,stdout=subprocess.PIPE,timeout=20)
        assert p.returncode==(27 if fault else 0)
        result='lost' if fault else p.stdout.strip()
        assert result==want,(result,want)
        calls.append([who,epoch,action,op,result])
    check(job,1,'append','first','ok')
    check(job,1,'stop','','lost' if cut else 'ok',cut)
    with closing(sqlite3.connect(path)) as c:
        active=c.execute('select active from jobs where job=?',(job,)).fetchone()[0]
        assert active==int(cut=='before')
    check(other,1,'append','peer','ok')
    check(job,1,'stop','','ok' if active else 'already stopped')
    check(job,1,'append','delayed','held')
    check(job,1,'resume','','ok')
    check(job,1,'resume','','stale')
    check(job,1,'stop','','stale')
    check(job,1,'append','delayed','stale')
    check(job,2,'append','first','recorded')
    check(other,1,'append','first','conflict')
    check(job,2,'append','repeat','ok')
    check(other,1,'append','peer2','ok')
    with closing(sqlite3.connect(path)) as c:
        notes=c.execute('select * from notes order by rowid').fetchall()
        assert notes==[(job,1,'first'),(other,1,'peer'),(job,2,'repeat'),(other,1,'peer2')]
        assert sorted(c.execute('select * from jobs'))==sorted([(job,2,1),(other,1,1)])
    return dict(job=job,cut=cut or 'ordinary',active_after_exit=active,calls=calls,notes=notes)

if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    if len(sys.argv)>1:
        path,job,epoch,*args=sys.argv[1:]
        print(command(path,job,int(epoch),*args))
    else:
        for job in 'AB':
            for cut in ('','before','after'):
                with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
                    print(json.dumps(trial(Path(root)/'two.db',job,cut)),flush=True)
