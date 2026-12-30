"""Repeat approvals across multiple resumes of a private notebook."""
from repeat import NOTE,admit
from job_stop import command
from contextlib import closing
from pathlib import Path
import tempfile,json,sqlite3

def test(path):
    with closing(sqlite3.connect(path)) as c:
        c.executescript("""create table jobs(job primary key,epoch,active);
        insert into jobs values('A',1,1);
        create table notes(job,epoch,op primary key,doc,recipient,body);
        create table grants(id primary key,job,epoch,doc,recipient,body,expiry,revoked,used);""")
    for n in range(1,6):
        with closing(sqlite3.connect(path)) as c,c:
            for name in ('valid','spare'):
                c.execute('insert into grants values(?,?,?,?,?,?,11,0,0)',(name+str(n),'A',n,*NOTE))
        def issue(epoch,grant='valid'+str(n),job='A'):
            return admit(path,job,'note'+str(n),grant,NOTE,10,expected_epoch=epoch)
        holds=[issue(e) for e in (n-1,n+1,None,True,str(n))]
        holds.append(issue(n,job='missing'))
        assert holds==['held']*6
        old=issue(n,'spare'+str(n-1))
        assert old=='unapproved'
        assert issue(n)=='ok' and issue(n)=='recorded'
        assert command(path,'A',n,'stop')=='ok'
        assert issue(n)=='held'
        with closing(sqlite3.connect(path)) as c:
            notes=c.execute('select epoch,op from notes order by epoch').fetchall()
            used=c.execute('select id from grants where used order by epoch').fetchall()
        assert notes==[(i,'note'+str(i)) for i in range(1,n+1)]
        assert used==[('valid'+str(i),) for i in range(1,n+1)]
        print(json.dumps(dict(epoch=n,holds=holds,old=old,notes=notes,used=used)))
        if n<5:assert command(path,'A',n,'resume')=='ok'
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:test(Path(d)/'notes.db')
