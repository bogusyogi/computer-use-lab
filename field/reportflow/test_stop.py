"""One owned listening turn may stop one bound ready report. Use real SQLite calls."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'journey'))
import service
from listener import Listener


class ReportStop(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(temp.cleanup)
        self.db=str(Path(temp.name)/'host')
        self.c=service.record(self.db)
        self.addCleanup(self.c.close)
        self.q=service.Service(self.db)
        for name in ('A','B'):
            self.c.execute("""insert into jobs(id,goal,state,choices,pick) values(?,?,'ready',?,0)""",
              (name,json.dumps(dict(site='https://catalogue.invalid/',report='Northwind',document='agenda')),
               json.dumps([dict(id=name,by='Finance team',name='Report',ref='ref-'+name)])))
            service.say(self.c,name,'Working.')
        self.ch=Listener(self.q,'A')
        self.turn=self.ch.onset()

    def check(self,states=('ready','ready')):
        self.assertEqual(tuple(r[0] for r in self.c.execute('select state from jobs order by id')),states)
        self.assertEqual(self.c.execute("select count(*) from speech where job='B' and state='playing'").fetchone()[0],1)

    def test_one_job_only(self):
        ack=self.ch.stop(self.turn)
        self.assertTrue(ack['ok'])
        self.assertEqual(ack['in_flight'],[])
        self.assertEqual(self.ch.stop(self.turn),ack)
        self.check(('cancelled','ready'))
        self.assertEqual(self.c.execute("select count(*) from speech where job='A' and state='playing'").fetchone()[0],0)

    def test_remote_denied(self):
        r=self.q.call(dict(call='stop_report',job='A',request='remote',owner=self.ch.owner,onset=self.turn))
        self.assertFalse(r['ok'])
        self.check()

    def test_replaced_owner(self):
        ch=Listener(self.q,'B')
        turn=ch.onset()
        self.assertFalse(self.ch.stop(self.turn)['ok'])
        self.assertFalse(self.ch.stop(turn)['ok'])
        self.check()
        self.assertTrue(ch.stop(turn)['ok'])

    def test_expired(self):
        self.ch.abandon(self.turn)
        self.assertFalse(self.ch.stop(self.turn)['ok'])
        self.assertFalse(self.ch.stop(None)['ok'])
        tag=self.ch.onset(1)
        self.assertFalse(self.ch.stop(tag)['ok'])
        self.check()

    def test_revised_report(self):
        self.c.execute("update jobs set generation=generation+1 where id='A'")
        self.assertFalse(self.ch.stop(self.turn)['ok'])
        self.check()

    def test_ended(self):
        self.c.execute("update jobs set state='done' where id='A'")
        self.assertFalse(self.ch.stop(self.turn)['ok'])
        self.check(('done','ready'))

    def test_simultaneous(self):
        barrier=Barrier(4,timeout=8)
        def send(_):
            barrier.wait()
            return self.ch.stop(self.turn)
        with ThreadPoolExecutor(4) as pool:rows=list(pool.map(send,range(4)))
        self.assertTrue(rows[0]['ok'] and all(r==rows[0] for r in rows))
        self.assertEqual(self.c.execute("select generation from jobs where id='A'").fetchone()[0],2)
        self.check(('cancelled','ready'))


if __name__=='__main__':unittest.main()
