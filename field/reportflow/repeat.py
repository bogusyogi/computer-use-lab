"""Compare fixed-note history with exact receiver checks in disposable SQLite."""
import json,sqlite3,tempfile,threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from job_stop import command

NOTE=('agenda','team','Meeting at noon')
def admit(path,job,op,grant,note,now,*,expected_epoch):
    with closing(sqlite3.connect(path)) as c,c:
        c.execute('begin immediate')
        row=c.execute('select epoch,active from jobs where job=?',(job,)).fetchone()
        if type(expected_epoch) is not int or expected_epoch<1 or row!=(expected_epoch,1):return 'held'
        epoch=expected_epoch
        prior=c.execute('select job,doc,recipient,body from notes where op=?',(op,)).fetchone()
        if prior:return 'recorded' if prior==(job,*note) else 'conflict'
        row=c.execute('select job,epoch,doc,recipient,body,expiry,revoked,used from grants where id=?',(grant,)).fetchone()
        if not row or row[:5]!=(job,epoch,*note):return 'unapproved'
        if now>=row[5] or row[6] or row[7]:return 'closed'
        c.execute('update grants set used=1 where id=?',(grant,))
        c.execute('insert into notes values(?,?,?,?,?,?)',(job,epoch,op,*note))
        return 'ok'

def trial(path,job,exact):
    with closing(sqlite3.connect(path)) as c,c:
        c.executescript("""create table jobs(job text primary key,epoch integer,active integer);
        create table notes(job text,epoch integer,op text primary key);
        create table grants(id text primary key,job text,epoch integer,doc text,recipient text,
                            body text,expiry integer,revoked integer,used integer);""")
        c.execute('insert into jobs values(?,1,1)',(job,))
        for name in ('valid','old','expired','withdrawn'):
            c.execute('insert into grants values(?,?,?,?,?,?,?,?,0)',
                      (name,job,1 if name=='old' else 2,*NOTE,10 if name=='expired' else 11,int(name=='withdrawn')))
    assert command(path,job,1,'append','original')=='ok'
    if exact:
        with closing(sqlite3.connect(path)) as c,c:
            for field in ('doc','recipient','body'):c.execute('alter table notes add column '+field+' text')
            c.execute('update notes set doc=?,recipient=?,body=?',NOTE)
    assert command(path,job,1,'stop')=='ok'
    assert command(path,job,1,'resume')=='ok'
    def run(op,grant,note):
        reply=admit(path,job,op,grant,note,10,expected_epoch=2) if exact else command(path,job,2,'append',op)
        return dict(op=op,grant=grant,note=note,reply=reply)
    calls=[run('original','none',NOTE)]
    for i,value in enumerate(('minutes','other','Meeting at one')):
        changed=NOTE[:i]+(value,)+NOTE[i+1:]
        calls.extend([run('original','none',changed),run('change'+str(i),'valid',changed)])
    calls.extend(run(name,name,NOTE) for name in ('none','old','expired','withdrawn'))
    start=threading.Barrier(2,timeout=10)
    def race(op):
        start.wait()
        return run(op,'valid',NOTE)
    with ThreadPoolExecutor(2) as pool:calls.extend(pool.map(race,['left','right']))
    with closing(sqlite3.connect(path)) as c:
        rows=c.execute('select * from notes order by rowid').fetchall()
        used=c.execute('select id from grants where used=1').fetchall()
    false=sum(x['reply']=='recorded' and x['note']!=NOTE for x in calls)
    assert calls[0]['reply']=='recorded' and rows[0][:3]==(job,1,'original')
    assert {r[2] for r in rows[1:]}=={x['op'] for x in calls if x['reply']=='ok'}
    assert sum(r[2] in ('left','right') for r in rows)==(1 if exact else 2)
    if exact:
        assert all(r[3:]==NOTE for r in rows) and used==[('valid',)]
        assert all(x['reply']=='conflict' for x in calls[1:7:2])
    assert (false,len(rows))==((0,2) if exact else (3,10))
    return dict(job=job,exact=exact,calls=calls,notes=rows,used=used,false_receipts=false,excess=len(rows)-2)
if __name__=='__main__':
    if not __debug__:raise ValueError()
    for job in 'AB':
        for exact in (False,True):
            with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
                print(json.dumps(trial(Path(d)/'db',job,exact)))
