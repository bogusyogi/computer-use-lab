"""A resumed service must continue requiring the original provider."""
import sys
import unittest
from legacy import Case, run, service, offline


class Changed(Case):
    save_profile="cooperating-editor-v1"
    def add(self,ref):
        self.count+=1
        self.notes.append(ref)
        raise TimeoutError()

    def status(self):
        r=super().status()
        if self.when=="changed":
            self.save_profile="closed-document-v1"
        elif self.when=="missing" and self.count==1:
            db=service.record(self.svc.db)
            try:
                db.execute("delete from save_contract where job=?",(self.caller.job,))
            finally:
                db.close()
        return r


class Profiles(unittest.TestCase):
    def test_changed_or_missing_contract(self):
        for condition in ("changed","missing","same"):
            with self.subTest(condition=condition):
                result=run(Changed,condition)
                self.assertEqual(result["initial"]["step"],"unknown")
                r=result["after"]
                self.assertEqual((r["calls"],r["lines"]),(1,1))
                if condition=="same":
                    self.assertEqual((r["step"],r["evidence"]),("proven",1))
                else:
                    self.assertEqual((r["step"],r["evidence"]),("unknown",0))


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
