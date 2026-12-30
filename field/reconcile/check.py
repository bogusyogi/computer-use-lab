"""Verify stored effects and exercise read-only providers on disposable lab data only."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from retry import HERE, CASES, adapters, offline
from desk import seen


class Evidence(unittest.TestCase):
    def test_admission(self):
        old,new = (json.loads((HERE / (x + ".json")).read_bytes()) for x in ("before", "after"))
        self.assertEqual(set(old),set(CASES))
        self.assertEqual(set(new),set(CASES))
        for case in CASES:
            for r in new[case]["resumes"]:
                self.assertEqual(r["archive"], "proven")
                self.assertEqual(r["calls"],1)
                self.assertEqual(r["inserts"],new[case]["before"]["inserts"])
                self.assertNotIn("Working on it.",r["narrating"])
            prior=old[case]["before"]
            expected=dict(prior,queries=prior["queries"]+int(case=="durable_proof"))
            self.assertEqual(expected,new[case]["before"])
        for case in ("plain_append","removed","durable_proof"):
            self.assertEqual(old[case]["resumes"][0]["inserts"],2)
            self.assertEqual(new[case]["resumes"][0]["inserts"],1)
        self.assertEqual(new["plain_append"]["resumes"][0]["visible"],1)
        self.assertEqual(new["durable_proof"]["resumes"][0]["visible"],0)
        self.assertEqual(new["removed"]["resumes"][0]["visible"],0)

    def test_conclusions(self):
        data=json.loads((HERE/"after.json").read_bytes())
        for case in CASES:
            for i,r in enumerate(data[case]["resumes"]):
                if case.startswith("cancel"):
                    self.assertEqual(r["state"],"cancelled")
                    self.assertTrue(r["narrating"][0].startswith("Cancelled"))
                elif case in ("plain_append","retained","durable_proof") or (case=="late_proof" and i):
                    self.assertEqual((r["state"],r["save"]), ("done","proven"))
                else:
                    self.assertEqual((r["state"],r["save"]), ("stopped","unknown"))
        self.assertEqual(data["late_proof"]["resumes"][-1]["queries"],2)
        durable=data["durable_proof"]
        self.assertEqual(durable["before"]["queries"],1)
        for state in durable["resumes"]:
            self.assertEqual(state["queries"],durable["before"]["queries"])


class Reply:
    def __init__(self,answer):
        self.answer=answer
        self.sent=[]
    def write(self,line):
        self.sent.append(json.loads(line))
    def flush(self):
        pass
    def readline(self,limit):
        return self.answer[:limit]


@unittest.skipUnless(sys.platform=="linux","cooperating Linux file only")
class InertNote(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"notes"
        self.path.write_text("Draft\nB\n")
        self.file=adapters.LockedDocument(self.path,seen(self.path))

    def test_bound_read(self):
        self.assertTrue(self.file.confirm_saved("B"))
        self.assertFalse(self.file.confirm_saved("A"))
        self.assertFalse(self.file.confirm_saved("B\n"))
        self.path.write_text("Draft\nB\nB\n")
        self.assertFalse(self.file.confirm_saved("B"))
        self.path.rename(self.path.with_name("retired"))
        self.path.write_text("Draft\nB\n")
        self.assertFalse(self.file.confirm_saved("B"))

    def test_live_needs_both(self):
        live=adapters.FixtureDocument(self.path,seen(self.path))
        for reply,expected in ((b"ready\n",False),(b"hold\n",False),(b"present\n",True),(b"",False)):
            stream=Reply(reply)
            self.assertEqual(live.confirm_live(stream,"B"),expected)
            self.assertEqual(stream.sent,[["check","B"]])
        self.path.write_text("Draft\n")
        self.assertFalse(live.confirm_live(Reply(b"present\n"),"B"))

    def test_busy_or_malformed(self):
        import fcntl
        with self.path.open('rb') as f:
            fcntl.flock(f.fileno(),fcntl.LOCK_EX)
            self.assertFalse(self.file.confirm_saved("B"))
        self.path.write_bytes(b"\xff\xfe")
        self.assertFalse(self.file.confirm_saved("B"))


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
