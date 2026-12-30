"""Linux per-child file length ceilings on an isolated receiver."""
import json,resource,signal,sqlite3,subprocess,sys,tempfile
from pathlib import Path
from contextlib import closing
from repeat import admit,NOTE

def send(path,note):
    return admit(path,'A','second','grant',note,10,expected_epoch=2)

def observe(path):
    with closing(sqlite3.connect(path)) as c:
        assert c.execute('pragma integrity_check').fetchone()==('ok',)
        return dict(used=c.execute('select used from grants').fetchone()[0],
                    effects=c.execute('select op,length(body) from notes order by rowid').fetchall())

def case(folder,mode,cap):
    path=folder/'notes.db'
    note=(*NOTE[:2],'a'*32768)
    with closing(sqlite3.connect(path)) as c,c:
        assert c.execute('pragma journal_mode='+mode).fetchone()[0]==mode
        c.executescript("""create table jobs(job,epoch,active);
        insert into jobs values('A',2,1);
        create table notes(job,epoch,op primary key,doc,recipient,body);
        create table grants(id primary key,job,epoch,doc,recipient,body,expiry,revoked,used);""")
        c.execute('insert into notes values("A",1,"original",?,?,?)',NOTE)
        c.execute('insert into grants values("grant","A",2,?,?,?,11,0,0)',note)
    before=observe(path)
    run=subprocess.run([sys.executable,'-B',__file__,str(path),str(cap)],capture_output=True,text=True,timeout=20,check=True)
    result=run.stdout.strip()
    after=observe(path)
    expected=dict(used=1,effects=[('original',len(NOTE[2])),('second',32768)])
    assert after==before or after==expected
    assert (result=='ok')==(after==expected)
    assert cap!=262144 or result=='ok'
    if after==before:assert result.startswith('SQLITE_')
    reply=send(path,note)
    assert reply==('recorded' if after==expected else 'ok') and observe(path)==expected
    return dict(mode=mode,cap=cap,initial=before,outcome=result,reopened=after,reconcile=reply,final=expected)

if __name__=='__main__':
    if not __debug__:raise ValueError()
    if len(sys.argv)>1:
        cap=int(sys.argv[2])
        signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE,(cap,cap))
        try:print(send(Path(sys.argv[1]),(*NOTE[:2],'a'*32768)))
        except sqlite3.Error as err:print(err.sqlite_errorname)
    else:
        for mode in ('delete','wal'):
            for cap in (4096,16384,32768,49152,262144):
                with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
                    print(json.dumps(case(Path(folder),mode,cap)),flush=True)
