import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"journey"))
from report_status import answer, project, requested


class Status(unittest.TestCase):
    def test_boundaries(self):
        for s in ("Where are we?", "Any updates?", "Status, please.", "Has the task been cancelled?"):
            self.assertTrue(requested(s),s)
        for s in (None,False,[], "Yes?", "Cancel?", "Yes, cancel it.", "What about the other one?", "   "):
            self.assertFalse(requested(s),s)

    def test_invalid(self):
        basic=dict(ok=True,job="a",generation=4,state="ready",steps={})
        for change in (dict(job="b"),dict(state="done"),dict(state=[]),dict(generation=True),
                       dict(steps={"save":{"state":"proven"}}),dict(steps={"archive":None}),
                       dict(steps={"archive":{"state":"yes"}}),dict(steps={"more":{}})):
            self.assertIsNone(project("a",dict(basic,**change)))

    def test_status_change(self):
        class Client:
            job="a"
            def c(self,op,job):
                assert op=="status"
                self.job="b"
                return dict(ok=True,job=job,generation=1,state="choose",steps={})
        self.assertFalse(answer(Client())["ok"])

    def test_no_running_claim_on_interruption(self):
        v=dict(ok=True,job="a",generation=3,state="ready",worker=False,
               steps=dict(archive=dict(state="proven"),save=dict(state="sent")))
        reply=project("a",v)
        self.assertIn("No active worker",reply["answer"])
        self.assertIn("note is unconfirmed",reply["answer"])
        self.assertIsNone(project("a",dict(v,worker="yes")))

    def test_no_untrusted_text(self):
        p=project("a",dict(ok=True,job="a",generation=3,state="cancelled",
                           steps=dict(archive=dict(state="proven",note="private"),
                                      save=dict(state="sent",note="private")),
                           choices=["private"],why="private",speech=["private"]))
        self.assertNotIn("private",str(p))
        self.assertIn("archive was verified",p["answer"])
        self.assertIn("note is unconfirmed",p["answer"])


if __name__=="__main__":
    unittest.main()
