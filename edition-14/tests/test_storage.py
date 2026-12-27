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
        for case in self.S.CASES:
            if case=='lying_disk_delivered':continue
            r=self.run_case(case,n=3 if case.startswith('torn') else None)
            self.assertEqual(r['faults'],[],(case,r))
    def test_a_lying_disk_is_a_limit_not_a_guarantee(self):
        self.assertEqual(self.run_case('lying_disk_delivered')['faults'],['duplicate'])
    def test_controls_fail(self):
        for variant,cases in self.S.CONTROLS.items():
            for case in cases:self.assertTrue(self.run_case(case,variant)['faults'],(variant,case))
if __name__=='__main__':unittest.main()
