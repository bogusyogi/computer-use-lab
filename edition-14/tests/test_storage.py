"""Storage faults against a real service process. Needs root (tmpfs), gcc and Linux. Skipped elsewhere, never simulated."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab/durable'))

def able():
    if sys.platform!='linux' or os.geteuid()!=0 or not shutil.which('gcc'):return False
    with tempfile.TemporaryDirectory() as d:
        if sp.run(['mount','-t','tmpfs','-o','size=64k','tmpfs',d],capture_output=True).returncode:return False
        sp.run(['umount',d],check=True)
    return True
@unittest.skipUnless(able(),'needs root, tmpfs and gcc on Linux')
class StorageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import storage_study
        cls.S=storage_study
        cls.tmp=tempfile.TemporaryDirectory()
        cls.shim=storage_study.compile_shim(cls.tmp.name)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def run_case(self,case,variant='guarded',n=None):
        r=self.S.run(case,variant,False,self.shim,n)
        self.assertNotEqual(r['result'],'error',r)
        return r
    def test_guarded_cases(self):
        seen=set()
        for case in self.S.CASES:
            if case=='lying_disk_delivered':continue
            r=self.run_case(case,n=3 if case.startswith(('torn','cut_')) else None)
            self.assertEqual(r['faults'],[],(case,r))
            self.assertIn(r['result'],('safe','nothing_lost','limit_unacknowledged_stop_lost'),(case,r))
            seen.add(r['result'])
            if case.endswith('stop_stored_death'):self.assertEqual((r['observed']['stored_before_death'],r['inputs']),(True,[]),r)
            if case.endswith('stop_unstored_death'):
                self.assertEqual(r['observed']['repeated_stop'],'acknowledged',r)
                # A full disk kept nothing. A failed sync may still leave the bytes in the file, and they can come back.
                if case.startswith('full'):self.assertEqual(r['result'],'limit_unacknowledged_stop_lost',r)
                else:self.assertIn(r['result'],('safe','limit_unacknowledged_stop_lost'),r)
        self.assertEqual(seen,{'safe','nothing_lost','limit_unacknowledged_stop_lost'})
    def test_a_row_without_its_fault_is_never_safe(self):
        r=self.run_case('torn_reserve',n=500)   # No commit makes that many writes.
        self.assertEqual((r['result'],r['injected'].get('torn',0)),('not_injected',0))
        J=self.S.judge
        for case in self.S.CASES:self.assertEqual(J(case,{},[],{})[0],'not_injected',case)
    def test_a_lying_disk_is_a_limit_not_a_guarantee(self):
        r=self.run_case('lying_disk_delivered')
        self.assertEqual((r['result'],r['injected']['skipped_sync']>0),('duplicate',True))
    def test_controls_fail(self):
        for variant,cases in self.S.CONTROLS.items():
            for case in cases:
                r=self.run_case(case,variant)
                self.assertTrue(r['faults'] and r['result']!='not_injected',(variant,case,r))
if __name__=='__main__':unittest.main()
