"""Concurrency checks at the inert interpretation boundary, with no action code."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from turn import Origin,Turns


class Temporal(unittest.TestCase):
    def setUp(self):
        self.bus=Turns()
        self.source=[Origin('voice','report','Window','A',1,2)]
        self.old=self.bus.begin(self.source,0,5)

    def test_reordered_finals(self):
        fresh=self.bus.begin(self.source,1,5)
        self.assertEqual(self.bus.finish(self.old,self.source,2),'stale')
        self.bus.cancel(self.old)
        self.assertEqual(self.bus.finish(fresh,self.source,2),'report')

    def test_competitors(self):
        gate=Barrier(8)
        def ready(_):
            gate.wait(timeout=5)
            return self.bus.finish(self.old,self.source,2)
        with ThreadPoolExecutor(8) as pool:
            received=list(pool.map(ready,range(8)))
        self.assertCountEqual(received,['report']+['stale']*7)

    def test_clarification_needs_new_turn(self):
        self.assertEqual(self.bus.finish(self.old,[],2),'ask_scope')
        self.assertEqual(self.bus.finish(self.old,self.source,3),'stale')

    def test_ambiguous_start_remains_ambiguous(self):
        other=Origin('voice','screen','Window','B',1,2)
        ticket=self.bus.begin([other,*self.source],2,5)
        self.assertEqual(self.bus.finish(ticket,self.source,4),'ask_scope')


if __name__=='__main__':
    unittest.main()
