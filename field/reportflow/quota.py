"""Exhaust only a disposable SQLite page budget, never fill the host filesystem."""
import json,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from durable import Durable

class Bounded(Durable):
    cap=None
    def open(self):
        c=super().open()
        if self.cap is not None:
            assert c.execute(f'pragma max_page_count={self.cap}').fetchone()[0]==self.cap
        return c

def test(root,size,extra):
    path=root/'quota.db'
    with closing(sqlite3.connect(path)) as c:
        c.execute(f'pragma page_size={size}')
        c.execute('vacuum')
    r=Bounded(path)
    with closing(r.open()) as c:
        assert c.execute('pragma page_size').fetchone()[0]==size
        cap=c.execute('pragma page_count').fetchone()[0]+extra
        r.cap=cap
    with closing(r.open()) as c:
        for i in range(1,2000):
            try:
                with c:c.execute('insert into ledger values(?,?,1)',('s%02d'%i,('%064x'%i)))
            except sqlite3.OperationalError as err:
                assert err.sqlite_errorcode==sqlite3.SQLITE_FULL
                break
        else:raise RuntimeError('budget not reached')
    owner='d'*64
    before=r.log
    try:r.submit('r18',owner)
    except sqlite3.OperationalError as err:
        assert err.sqlite_errorcode==sqlite3.SQLITE_FULL
        status='full'
    else:status='fits'
    fresh=Durable(path)
    evidence=fresh.history('r18',owner)
    assert fresh.log==before+['r18']*(status=='fits')
    assert evidence['recorded']==(status=='fits')
    with closing(fresh.open()) as c:assert c.execute('pragma integrity_check').fetchone()==('ok',)
    # No retry under the uncertain grant. A distinct item exercises restored capacity.
    assert fresh.submit('r17','e'*64)
    assert fresh.history('r18',owner)==evidence
    return dict(page_size=size,extra=extra,baseline=len(before),limit=cap,status=status,readback=evidence,other='recorded')
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    for size in (512,1024,4096):
        for extra in (0,2,8,16):
            with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
                print(json.dumps(test(Path(root),size,extra)),flush=True)
