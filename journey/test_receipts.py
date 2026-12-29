"""Exercise crash/replay through two real Service callers sharing one database."""
import os, sys, threading, tempfile, unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from service import Service, record

class Receipts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=str(Path(tmp.name)/'ledger')
        self.db=record(self.path)
        self.addCleanup(self.db.close)
        self.db.execute("""insert into jobs(id,state,goal,choices,pick)
          values('j','choose','{"document":"note"}',
          '[{"name":"A","by":"X"},{"name":"B","by":"Y"}]',0)""")
        self.msg=dict(request='one',job='j',call='choose',which='other')

    def test_parallel_correction(self):
        barrier=threading.Barrier(8,timeout=10)
        def call(_):
            svc=Service(self.path)
            barrier.wait()
            return svc.call(self.msg)
        with ThreadPoolExecutor(8) as pool:
            replies=list(pool.map(call,range(8)))
        self.assertEqual(tuple(self.db.execute('select pick,generation from jobs').fetchone()),(1,2))
        self.assertTrue(all(r==replies[0] and r['ok'] for r in replies))

    def test_changed_request(self):
        service=Service(self.path)
        first=service.call(self.msg)
        self.assertFalse(service.call(dict(self.msg,which=0))['ok'])
        self.assertEqual(Service(self.path).call(self.msg),first)

    def test_receipt_failure_rolls_back_choice(self):
        self.db.execute("""create trigger disk_full before insert on calls
          begin select raise(abort,'write failed'); end""")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            Service(self.path).call(self.msg)
        self.db.execute('drop trigger disk_full')
        self.assertEqual(Service(self.path).call(self.msg)['item']['name'],'B')
        self.assertEqual(self.db.execute('select count(*) from speech').fetchone()[0],1)

if __name__=='__main__':unittest.main(verbosity=2)
