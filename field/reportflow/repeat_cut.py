"""Cut a disposable receiver after allowance update or note insertion."""
from repeat import admit,NOTE
from contextlib import closing
import json,sqlite3,tempfile
from pathlib import Path

def test(path,stage):
    with closing(sqlite3.connect(path)) as c,c:
        c.executescript("""create table jobs(job,epoch,active);
        insert into jobs values('A',2,1);
        create table notes(job,epoch,op primary key,doc,recipient,body);
        create table grants(id primary key,job,epoch,doc,recipient,body,expiry,revoked,used);""")
        c.execute('insert into grants values("valid","A",2,?,?,?,11,0,0)',NOTE)
        c.execute('insert into notes values("A",1,"original",?,?,?)',NOTE)
        if stage!='reply':
            event={'grant':'after update on grants','note':'after insert on notes'}[stage]
            c.execute("create trigger fault "+event+" begin select raise(abort,'storage interruption'); end")
    try:admit(path,'A','second','valid',NOTE,10,expected_epoch=2)
    except sqlite3.IntegrityError as e:assert stage!='reply' and str(e)=='storage interruption'
    else:assert stage=='reply'
    with closing(sqlite3.connect(path)) as c,c:
        before=c.execute('select used,(select count(*) from notes) from grants').fetchone()
        assert before==((1,2) if stage=='reply' else (0,1))
        c.execute('drop trigger if exists fault')
    result=admit(path,'A','second','valid',NOTE,10,expected_epoch=2)
    assert result==('recorded' if stage=='reply' else 'ok')
    with closing(sqlite3.connect(path)) as c:
        after=c.execute('select used,(select count(*) from notes) from grants').fetchone()
        assert after==(1,2)
        assert c.execute('select * from notes where op="second"').fetchone()==('A',2,'second',*NOTE)
    return dict(stage=stage,before=before,result=result,after=after)
if __name__=='__main__':
    if not __debug__:raise ValueError()
    for stage in ('grant','note','reply'):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            print(json.dumps(test(Path(d)/'notes.db',stage)))
