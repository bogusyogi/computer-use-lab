"""Concrete host log tests. No browser, application, clock patch or stand-in provider."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import time
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'journey'))
import service
import effect_release
from archive_receipt import identifier
from dispatch import digest

ITEM=dict(id='r18',name='Northwind report',by='Finance',ref='NW-2042')
GOAL=dict(site='https://catalogue.invalid/',document='agenda',report='Northwind')


class Permit(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(t.cleanup)
        self.db=str(Path(t.name)/'host')
        c=self.c=service.record(self.db)
        self.addCleanup(c.close)
        c.execute("""insert into jobs(id,request,goal,state,choices,pick,base)
                  values('j','task',?,'ready',?,0,'original')""",(json.dumps(GOAL),json.dumps([ITEM])))
        self.row=dict(c.execute('select * from jobs').fetchone())
        self.key=digest(self.row,ITEM,'agenda')
        c.execute("insert into yes values('j',1,?,?,'used')",(self.key,time.time()+60))
        c.execute("insert into steps values('j','archive','sent','',?)",(time.time(),))
        with service.Tx(c):
            effect_release.prepare(c,self.row,'archive',self.key)

    def permit(self,name='archive',consume=True,c=None):
        c=c or self.c
        with service.Tx(c):
            return effect_release.check(c,self.row,name,self.key,consume)

    def final_stage(self,renew=False):
        self.assertTrue(self.permit())
        c=self.c
        c.execute("update steps set state='proven'")
        c.execute("insert into archive_proof values('j',?)",(identifier(self.key),))
        c.execute("insert into steps values('j','save','sent','',?)",(time.time(),))
        if renew:
            c.execute("update yes set until=0")
            c.execute("insert into note_review values('j',1,?,'original','fresh','used',?)",
                      (self.key,time.time()+60))
        with service.Tx(c):
            effect_release.prepare(c,self.row,'save',self.key)

    def test_concurrent_permit(self):
        fence=Barrier(8,timeout=10)
        def attempt(_):
            with closing(service.record(self.db)) as c:
                fence.wait()
                return self.permit(c=c)
        self.assertTrue(self.permit(consume=False))
        with ThreadPoolExecutor(8) as pool:
            self.assertEqual(list(pool.map(attempt,range(8))).count(True),1)
        self.assertFalse(self.permit(consume=False))

    def test_transaction(self):
        with self.assertRaises(RuntimeError):effect_release.check(self.c,self.row,'archive',self.key,True)
        with self.assertRaisesRegex(ValueError,'rollback'):
            with service.Tx(self.c):
                self.assertTrue(effect_release.check(self.c,self.row,'archive',self.key,True))
                raise ValueError('rollback')
        self.assertTrue(self.permit())

    def test_expired(self):
        self.c.execute("update yes set until=0")
        self.assertFalse(self.permit())

    def test_owner(self):
        self.c.execute("update jobs set epoch=epoch+1")
        self.assertFalse(self.permit())

    def test_identity_at_issue(self):
        for sql in ("update jobs set generation=2","update jobs set state='cancelled'",
                    "update jobs set pick=1","update jobs set choices='[]'",
                    "update jobs set base='replaced'","update jobs set goal='{}'",
                    "update yes set state='taken back'","update yes set content='changed'",
                    "update steps set state='unknown'","update yes set until=until+100"):
            with self.subTest(sql=sql):
                self.c.execute('begin immediate')
                try:
                    self.c.execute(sql)
                    self.assertFalse(self.permit())
                finally:self.c.rollback()
        self.assertTrue(self.permit())

    def test_without_receipt(self):
        self.final_stage()
        self.c.execute("delete from archive_proof")
        self.assertFalse(self.permit('save'))

    def test_note_renewal(self):
        self.final_stage(renew=True)
        self.assertTrue(self.permit('save'))
        self.assertFalse(self.permit('save'))

    def test_note_deadline(self):
        self.final_stage(renew=True)
        self.c.execute("update note_review set until=0")
        self.assertFalse(self.permit('save'))

    def test_changed_review(self):
        self.final_stage(renew=True)
        self.c.execute("update note_review set challenge='other'")
        self.assertFalse(self.permit('save'))

    def test_late_withdrawal(self):
        self.final_stage()
        q=service.Service(self.db)
        result=q.call(dict(call='take_back',job='j',request='undo'))
        self.assertTrue(result['ok'])
        self.assertFalse(self.permit('save'))
        self.assertEqual(q.call(dict(call='status',job='j'))['goal']['satisfied'],['archive'])

    def test_after_both_releases(self):
        self.final_stage()
        self.assertTrue(self.permit('save'))
        result=service.Service(self.db).call(dict(call='take_back',job='j',request='late'))
        self.assertFalse(result['ok'])


if __name__=='__main__':unittest.main()
