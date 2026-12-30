"""Persist local freeze separately and reconcile on restart before dispatch."""
import subprocess,sys,sqlite3,tempfile,json
from contextlib import closing
from pathlib import Path
from job_stop import command

def write(host,state):
    with closing(sqlite3.connect(host)) as c,c:
        c.execute('update supervisor set state=?',(state,))

def run(root,cut,delivered):
    dest=root/'notes.db'
    host=root/'host.db'
    with closing(sqlite3.connect(dest)) as c:
        c.executescript("""create table jobs(job text primary key,epoch integer,active integer);
        insert into jobs values('A',1,1);
        create table notes(job text,epoch integer,op text primary key);""")
    with closing(sqlite3.connect(host)) as c:
        c.executescript("create table supervisor(state text); insert into supervisor values('running');")
    write(host,'requested')
    if cut!='offline':
        p=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('job_stop.py')),str(dest),
                          'A','1','stop','',cut],timeout=20)
        assert p.returncode==27
    prior=command(dest,'A',1,'append','outstanding') if delivered else 'none'
    with closing(sqlite3.connect(host)) as c:
        assert c.execute('select state from supervisor').fetchone()==('requested',)
    reply=command(dest,'A',1,'stop')
    assert reply==('already stopped' if cut=='after' else 'ok')
    with closing(sqlite3.connect(dest)) as c:
        assert c.execute('select active from jobs').fetchone()==(0,)
        log=c.execute('select op from notes').fetchall()
    assert log==[('outstanding',)]*int(delivered and cut!='after')
    write(host,'stopped with effect' if log else 'stopped empty')
    assert command(dest,'A',1,'append','late')=='held'
    with closing(sqlite3.connect(host)) as c:
        state=c.execute('select state from supervisor').fetchone()[0]
    return dict(cut=cut,queued=delivered,outcome=prior,stop=reply,log=log,state=state)

if __name__=='__main__':
    if not __debug__:raise ValueError()
    for cut in ('offline','before','after'):
        for pending in (False,True):
            with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
                print(json.dumps(run(Path(d),cut,pending)))
