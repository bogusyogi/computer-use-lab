"""No real action. Reopen the actual service ledger and keep adapter evidence in memory."""
import contextlib
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from pathlib import Path
from cancel import ROOT,Scenario,Manual,service,adapters,Planner,offline
import sys


class Interrupted(Exception):
    pass


class ResumeFixture(Scenario):
    def __init__(self,db):
        super().__init__(db,'none','Cancel the job.')
        self.failed_at=None
        self.after_add=0
        self.replaced=False

    def hook(self,stage):
        if self.failed_at==stage:
            self.failed_at=None
            raise Interrupted()
        if self.when=='switch' and stage=='before_archive' and not self.replaced:
            self.replaced=True
            switch=Manual(self.svc.db)
            job=self.caller.job
            pick=switch.call(dict(call='choose',request='replace',job=job,which='other',generation=3))
            assert pick['ok'] and pick['item']['id']=='r17'
            allow=switch.call(dict(call='allow',request='fresh',job=job,generation=4,item='r17'))
            assert allow['ok']

    def confirm_saved(self,ref):
        return self.notes.count(ref)==1

    def add(self,ref):
        self.after_add+=1
        self.hook('during_add')
        return super().add(ref)


class TestRecovery(unittest.TestCase):
    def setUp(self):
        stack=contextlib.ExitStack()
        self.addCleanup(stack.close)
        tmp=stack.enter_context(tempfile.TemporaryDirectory(dir=ROOT/'field/outcome'))
        self.f=f=ResumeFixture(str(Path(tmp)/'ledger'))
        stack.enter_context(patch.object(adapters,'Site',lambda url:f))
        stack.enter_context(patch.object(adapters,'document',lambda path,base:f))
        stack.enter_context(patch.object(service,'seen',lambda p:'fixture'))
        stack.enter_context(patch.object(service,'alive',lambda pid:pid>0))
        stack.enter_context(patch.object(Planner,'final',side_effect=AssertionError('model')))
        self.job=f.call('begin',goal=dict(site='demo',document='notes',report='report'))['job']
        f.caller.job=self.job
        f.worker()
        self.assertTrue(f.caller.make('choose',dict(which='first'))['ok'])
        self.assertTrue(f.caller.final('No, the other one.')['ok'])
        self.assertTrue(f.caller.final('Yes, archive the finance one.')['ok'])

    def state(self):
        return self.f.call('status',job=self.job)

    def reopen(self):
        self.f.svc=Manual(self.f.svc.db)
        self.f.call('resume',job=self.job)
        self.f.worker()

    def test_new_owner_finishes_only_new_selection(self):
        self.f.when='switch'
        self.f.worker()
        self.assertEqual(self.state()['state'],'ready')
        self.reopen()
        self.assertEqual((self.f.archives,self.f.notes),(['r17'],['A']))
        self.assertEqual(self.state()['state'],'done')

    def test_save_not_yet_effective(self):
        self.f.failed_at='during_add'
        with self.assertRaises(Interrupted):
            self.f.worker()
        self.assertEqual(self.state()['steps']['save']['state'],'sent')
        self.assertFalse(self.f.notes)
        self.reopen()
        # Failure before the mock writes is indistinguishable to the caller
        # from a successful write followed by removal. Neither authorizes retry.
        self.assertEqual(self.f.after_add,1)
        self.assertEqual((self.f.archives,self.f.notes),(['r18'],[]))
        self.assertEqual(self.state()['state'],'stopped')
        self.assertEqual(self.state()['steps']['save']['state'],'unknown')

    def test_save_already_effective(self):
        self.f.failed_at='after_save'
        with self.assertRaises(Interrupted):
            self.f.worker()
        self.assertEqual(self.f.notes,['B'])
        self.reopen()
        self.assertEqual(self.f.after_add,1)  # a read-only check, no second write
        self.assertEqual((self.f.archives,self.f.notes),(['r18'],['B']))
        self.assertEqual(self.state()['state'],'done')

    def test_cancel_between_failure_and_resume(self):
        self.f.failed_at='during_add'
        with self.assertRaises(Interrupted):
            self.f.worker()
        ack=self.f.caller.final('Forget the whole thing.')
        self.assertTrue(ack['ok'])
        self.assertEqual(ack['steps']['save']['state'],'sent')
        self.reopen()
        self.assertEqual(self.f.after_add,1)
        self.assertFalse(self.f.notes)
        self.assertEqual(self.state()['state'],'cancelled')

    def test_cancel_receipt_replayed_across_controllers(self):
        request=dict(request='cancel-once',job=self.job,call='cancel',generation=3)
        barrier=Barrier(6,timeout=5)
        def invoke(i):
            client=Manual(self.f.svc.db)
            barrier.wait()
            return client.call(request)
        with ThreadPoolExecutor(6) as pool:
            got=list(pool.map(invoke,range(6)))
        self.assertTrue(all(g==got[0] for g in got))
        self.assertEqual(got[0]['generation'],4)
        self.assertEqual(self.state()['state'],'cancelled')
        self.reopen()
        self.assertFalse(self.f.archives or self.f.notes)

    def test_late_cancellation_cannot_replace_established_completion(self):
        self.f.worker()
        self.assertFalse(self.f.caller.final('Cancel it.')['ok'])
        self.assertEqual(self.state()['state'],'done')
        self.assertEqual(self.state()['speech'][-1]['text'],'Done.')


if __name__=='__main__':
    sys.addaudithook(offline)
    unittest.main()
