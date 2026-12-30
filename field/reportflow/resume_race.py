"""Compare an active flag and a generation on disposable note append queues."""
import json,sqlite3,threading,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from job_stop import command

def run(path,policy,job):
    peer='AB'.replace(job,'')
    with closing(sqlite3.connect(path)) as c:
        c.executescript("""pragma journal_mode=WAL;
        create table jobs(job text primary key,epoch integer,active integer);
        insert into jobs values('A',1,1),('B',1,1);
        create table notes(job text,epoch integer,op text primary key);""")
    assert command(path,job,1,'stop')=='ok'
    assert command(path,job,1,'resume')=='ok'
    queue=[(job,1,'late'),(job,2,'new'),(job,2,'new'),(peer,1,'peer')]
    start=threading.Barrier(len(queue),timeout=20)
    def append(args):
        who,epoch,op=args
        start.wait()
        if policy=='generation':return command(path,who,epoch,'append',op)
        with closing(sqlite3.connect(path)) as c,c:
            c.execute('begin immediate')
            if not c.execute('select active from jobs where job=?',(who,)).fetchone()[0]:return 'held'
            return 'ok' if c.execute('insert or ignore into notes values(?,?,?)',args).rowcount else 'recorded'
    with ThreadPoolExecutor(len(queue)) as pool:results=list(pool.map(append,queue))
    with closing(sqlite3.connect(path)) as c:
        notes=c.execute('select * from notes order by op').fetchall()
    wrong=[n for n in notes if n not in queue[1:]]
    assert sorted(results[1:3])==['ok','recorded'] and results[3]=='ok'
    assert notes==sorted(queue[1::2]+queue[:int(policy=='flag')],key=lambda n:n[2])
    assert results[0]==('stale' if policy=='generation' else 'ok')
    return dict(policy=policy,job=job,queue=queue,results=results,notes=notes,wrong=wrong)

if __name__=='__main__':
    if not __debug__:raise ValueError()
    for job in 'AB':
        for mode in ('flag','generation'):
            with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
                print(json.dumps(run(Path(d)/'db',mode,job)))
