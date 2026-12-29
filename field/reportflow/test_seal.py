"""Only a fenced, positively identified prior reservation can be sealed."""
import unittest
import test_permit
from archive_receipt import Receiver
from service import Tx
import effect_release


class Seal(unittest.TestCase):
    setUp=test_permit.Permit.setUp
    permit=test_permit.Permit.permit
    final_stage=test_permit.Permit.final_stage

    def seal(self,name='archive',epoch=1):
        with Tx(self.c):
            return effect_release.seal(self.c,dict(self.row,epoch=epoch),name,self.key)

    def restart(self):
        self.c.execute("update jobs set epoch=epoch+1")

    def test_fence(self):
        self.assertFalse(self.seal(epoch=0))
        self.restart()
        self.assertTrue(self.seal())
        self.assertFalse(self.seal())
        self.assertFalse(self.permit())
        self.assertEqual(self.c.execute('select state from steps').fetchone()[0],'not sent')
        self.assertEqual(self.c.execute('select state from yes').fetchone()[0],'used')

    def test_note(self):
        self.final_stage()
        self.restart()
        self.assertTrue(self.seal('save'))
        self.assertFalse(self.permit('save'))
        self.assertEqual(dict(self.c.execute('select name,state from steps')),dict(archive='proven',save='not done'))

    def test_issued(self):
        self.assertTrue(self.permit())
        self.restart()
        self.assertFalse(self.seal())

    def test_missing(self):
        self.c.execute('delete from report_release')
        self.restart()
        self.assertFalse(self.seal())

    def test_revision(self):
        self.restart()
        for sql in ("update jobs set generation=2","update report_release set binding='other'",
                    "update jobs set base='other'","update steps set state='unknown'",
                    "update yes set until=until+1","update jobs set state='cancelled'"):
            with self.subTest(sql=sql):
                self.c.execute('begin immediate')
                try:
                    self.c.execute(sql)
                    self.assertFalse(self.seal())
                finally:self.c.rollback()

    def test_record_and_current_view(self):
        r=Receiver()
        self.assertFalse(r.history('r18',self.key)['recorded'])
        self.assertTrue(r.submit('r18',self.key))
        self.assertTrue(r.history('r18',self.key)['same_operation'])
        other='a'*64
        self.assertFalse(r.history('r18',other)['recorded'])
        r.restore_view()
        self.assertEqual(r.history('r18',self.key),dict(recorded=True,visible=False,same_operation=False))
        self.assertFalse(r.submit('r18',self.key))
        self.assertEqual(r.log,['r18'])


if __name__=='__main__':unittest.main()
