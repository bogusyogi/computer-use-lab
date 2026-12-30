"""Local receiver Stop ordering. Independent client connection, deterministic barriers."""
import sqlite3,tempfile,threading,json
from pathlib import Path
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from durable import Durable

def case(path,shared,stage):
    receiver=Durable(path)
    stop=path if shared else path.with_suffix('.host')
    with closing(sqlite3.connect(stop)) as c:
        c.execute('create table stopped(flag integer)')
        if shared:
            c.execute("""create trigger guard before insert on ledger
                      when exists(select 1 from stopped)
                      begin select raise(abort,'stopped'); end""")
    ready=threading.Event()
    release=threading.Event()
    def pause():
        ready.set()
        if not release.wait(10):raise TimeoutError
        return 0
    class Client(Durable):
        def open(self):
            c=super().open()
            if stage=='pending':
                c.create_function('pause',0,pause)
                c.execute('create temp trigger wait_commit after insert on ledger begin select pause(); end')
            return c
    client=Client(path)
    def send():
        if stage=='queued':pause()
        return client.submit('r18','d'*64)
    def cancel():
        with closing(sqlite3.connect(stop,timeout=0)) as c,c:
            try:c.execute('insert into stopped values(1)')
            except sqlite3.OperationalError as e:
                if e.sqlite_errorcode!=sqlite3.SQLITE_BUSY:raise
                return 'busy'
        return 'committed'
    with ThreadPoolExecutor(1) as pool:
        result=pool.submit(send)
        assert ready.wait(10)
        try:first=cancel()
        finally:release.set()
        sent=result.result()
    if first=='busy':assert cancel()=='committed'
    fresh=Durable(path)
    later=fresh.submit('r17','e'*64)
    assert sent==(stage=='pending' or not shared) and later!=shared
    assert (first=='busy')==(shared and stage=='pending')
    assert fresh.log==['r18']*sent+['r17']*later
    return dict(shared=shared,stage=stage,initial_stop=first,final_stop='committed',original=sent,
                stale_after_restart=later,log=fresh.log)

if __name__=='__main__':
    if not __debug__:raise ValueError()
    for shared in (False,True):
        for stage in ('queued','pending'):
            with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
                print(json.dumps(case(Path(d)/'ledger.db',shared,stage)))
