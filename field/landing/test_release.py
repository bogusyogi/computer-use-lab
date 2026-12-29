"""Service, queue and binding checks on temporary SQLite. No external browser or live account."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'journey'),str(ROOT/'field/spoken')]
from replay import Queue,pair
import navigation
from listener import PageCorrection,Listener
import page_release
import service


class Release(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now=10_000
        self.q=Queue(str(Path(folder.name)/'page.db'))
        self.q.turn_time=lambda:self.now
        self.ref=pair(self.q,'init','swatch')
        self.ch=PageCorrection(self.q,self.ref)

    def submit(self,words='the other one',lifetime=30_000_000_000):
        return self.ch.final(self.ch.onset(lifetime),words)

    def take(self):
        with closing(service.record(self.q.db)) as c,service.Tx(c):
            return navigation.take(c,self.q.runtime,service.stop_epoch(c),self.now)

    def issue(self,taken):
        with closing(service.record(self.q.db)) as c,service.Tx(c):
            page_release.issue(c,*taken,self.q.runtime,self.now)

    def cut(self):
        return self.q.call(dict(call='halt',request='stop',final=False))

    def settle(self,taken):
        with closing(service.record(self.q.db)) as c,service.Tx(c):
            c.execute("update doing set state='done' where id=?",(taken[0]['id'],))

    def test_fragment(self):
        for text in ('the other','other','no the other','I mean the other please'):
            with self.subTest(text=text):
                self.assertTrue(self.submit(text).get('ask'))
        self.assertIsNone(self.take())

    def test_full_correction(self):
        answer=self.submit('no, the other one')
        self.assertTrue(answer['ok'])
        for i in answer['ids']:
            work=self.take()
            self.assertEqual(work[0]['id'],i)
            self.issue(work)
            self.assertRaises(navigation.Hold,self.issue,work)
            self.settle(work)
        self.assertIsNone(self.take())

    def test_concurrent(self):
        self.submit()
        step=self.take()
        barrier=Barrier(8)
        def thread(_):
            barrier.wait(10)
            try:self.issue(step)
            except navigation.Hold:return 0
            return 1
        with ThreadPoolExecutor(8) as pool:self.assertEqual(sum(pool.map(thread,range(8))),1)

    def test_unreleased_stop(self):
        self.submit()
        step=self.take()
        result=self.cut()
        self.assertEqual(result['stopped'],1)
        self.assertEqual(result['running'],{'revocable':1})
        self.assertRaises(navigation.Hold,self.issue,step)

    def test_released_stop(self):
        self.submit()
        step=self.take()
        self.issue(step)
        self.assertEqual(self.cut()['running'],{'in_flight':1})
        self.assertIsNone(self.take())

    def test_original_deadline(self):
        self.now+=navigation.WINDOW_NS-100
        self.assertTrue(self.submit()['ok'])
        work=self.take()
        self.now+=100
        self.assertRaises(navigation.Hold,self.issue,work)

    def test_short_turn(self):
        self.assertTrue(self.submit(lifetime=20)['ok'])
        work=self.take()
        self.now+=20
        self.assertRaises(navigation.Hold,self.issue,work)

    def test_new_owner(self):
        self.submit()
        work=self.take()
        # A report takes over the single listener while the earlier browser step is pending.
        with closing(service.record(self.q.db)) as c,service.Tx(c):
            job=self.q.do_begin(c,dict(request='more',goal=dict(site='fixture',report='swatch',
                document=str(Path(self.q.db).parent/'absent.txt'))))
        Listener(self.q,job['job'])
        self.assertRaises(navigation.Hold,self.issue,work)

    def test_typed_pair(self):
        self.assertTrue(self.q.call(dict(call='other',selection=self.ref,request='typed'))['ok'])
        work=self.take()
        self.issue(work)
        self.assertEqual(self.cut()['running'],dict(in_flight=1))

    def test_worker_before_release(self):
        self.recovery(False,'not done')

    def test_worker_after_release(self):
        self.recovery(True,'unknown')

    def recovery(self,send,expect):
        self.submit()
        work=self.take()
        if send:self.issue(work)
        with closing(service.record(self.q.db)) as c,service.Tx(c):page_release.recover(c)
        self.assertIsNone(self.take())
        self.assertRaises(navigation.Hold,self.issue,work)
        states=[s['state'] for s in self.q.call(dict(call='doing'))['steps']]
        self.assertEqual(states,['done',expect,'dropped'])


if __name__=='__main__':unittest.main()
